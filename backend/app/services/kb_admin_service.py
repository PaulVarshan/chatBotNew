"""Admin service for viewing/editing the curated knowledge base and Q&As,
rebuilding the ChromaDB index live, and optionally committing changes to GitHub.
"""
import base64
from datetime import datetime, timezone
import hashlib
import json
import logging
from pathlib import Path
import re
import threading
import urllib.error
import urllib.parse
import urllib.request

from app.ai.indexer import rebuild_index
from app.ai.vector_store import VectorStore
from app.config import settings

logger = logging.getLogger(__name__)

FAQ_FILENAME = "faqs.md"
FAQ_DOC_TITLE = "# Frequently Asked Questions"
SAFE_FILENAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,119}\.md$")
CATEGORY_LINE_RE = re.compile(r"^\*\*Category:\*\*\s*(.+?)\s*$")


class InvalidFilenameError(ValueError):
    pass


class DocumentNotFoundError(FileNotFoundError):
    pass


def normalize_filename(filename: str) -> str:
    """Validate and normalize a markdown filename (prevents path traversal)."""
    name = filename.strip()
    if not name.lower().endswith(".md"):
        name += ".md"
    if not SAFE_FILENAME_RE.match(name) or ".." in name:
        raise InvalidFilenameError(
            "Filename must use letters, numbers, dots, hyphens, or underscores and end with .md"
        )
    return name


def _faq_id(question: str, index: int) -> str:
    raw = f"{index}:{question.strip().lower()}".encode("utf-8")
    return hashlib.sha1(raw).hexdigest()[:10]


def parse_faqs_markdown(content: str) -> list[dict]:
    """Parse faqs.md into structured [{id, question, answer, category}] entries."""
    lines = content.splitlines()
    entries: list[tuple[str, list[str]]] = []
    current_q: str | None = None
    current_body: list[str] = []
    skipped_title = False

    for line in lines:
        if line.startswith("# ") and not line.startswith("## "):
            heading = line[2:].strip()
            if not skipped_title and not entries and current_q is None and heading.lower() == "frequently asked questions":
                skipped_title = True
                continue
            if current_q is not None:
                entries.append((current_q, current_body))
            current_q = heading
            current_body = []
        elif current_q is not None:
            current_body.append(line)

    if current_q is not None:
        entries.append((current_q, current_body))

    faqs = []
    for idx, (question, body_lines) in enumerate(entries):
        # Trim leading/trailing blank lines and trailing horizontal rules
        while body_lines and not body_lines[0].strip():
            body_lines.pop(0)
        while body_lines and (not body_lines[-1].strip() or re.match(r"^-{3,}$", body_lines[-1].strip())):
            body_lines.pop()

        category = "General"
        if body_lines:
            match = CATEGORY_LINE_RE.match(body_lines[0].strip())
            if match:
                category = match.group(1).strip() or "General"
                body_lines = body_lines[1:]
                while body_lines and not body_lines[0].strip():
                    body_lines.pop(0)

        answer = "\n".join(body_lines).strip()
        faqs.append({
            "id": _faq_id(question, idx),
            "question": question,
            "answer": answer,
            "category": category,
        })

    return faqs


def render_faqs_markdown(faqs: list[dict]) -> str:
    """Serialize FAQ entries into clean markdown that chunks one Q&A per section."""
    if not faqs:
        return ""

    blocks = [FAQ_DOC_TITLE]
    for item in faqs:
        question = item["question"].strip().replace("\n", " ")
        category = (item.get("category") or "General").strip().replace("\n", " ") or "General"
        # Prevent single-# lines inside answers from splitting into separate Q&As
        safe_answer = re.sub(r"(?m)^#\s+", "## ", item["answer"].strip())
        blocks.append(f"# {question}\n\n**Category:** {category}\n\n{safe_answer}")

    return "\n\n---\n\n".join(blocks) + "\n"


def _extract_title(content: str, fallback: str) -> str:
    for line in content.splitlines():
        if line.startswith("# "):
            return line[2:].strip()
    return fallback


class SupabaseStorageClient:
    """Persists curated markdown files in Supabase's public.kb_documents table."""

    def __init__(
        self,
        url: str | None = None,
        service_key: str | None = None,
        table: str = "kb_documents",
    ):
        self.url = (url if url is not None else settings.SUPABASE_URL).rstrip("/")
        self.service_key = service_key if service_key is not None else settings.SUPABASE_SERVICE_ROLE_KEY
        self.table = table

    @property
    def configured(self) -> bool:
        return bool(self.url and self.service_key)

    def _request(self, method: str, path: str, body: dict | list | None = None, extra_headers: dict | None = None):
        headers = {
            "apikey": self.service_key,
            "Authorization": f"Bearer {self.service_key}",
            "Accept": "application/json",
            "User-Agent": "EPBot-Admin",
            **(extra_headers or {}),
        }
        data = None
        if body is not None:
            data = json.dumps(body).encode("utf-8")
            headers["Content-Type"] = "application/json"

        req = urllib.request.Request(f"{self.url}/rest/v1/{path}", data=data, headers=headers, method=method)
        with urllib.request.urlopen(req, timeout=15) as resp:
            raw = resp.read().decode("utf-8")
            return json.loads(raw) if raw else None

    def list_files(self) -> list[dict]:
        rows = self._request("GET", f"{self.table}?select=filename,content&order=filename.asc")
        return rows or []

    def put_file(self, filename: str, content: str, _message: str = "") -> tuple[bool, str]:
        if not self.configured:
            return False, "Saved locally (Supabase not configured)"
        try:
            payload = {
                "filename": filename,
                "content": content,
                "updated_at": datetime.now(timezone.utc).isoformat(),
            }
            self._request(
                "POST",
                f"{self.table}?on_conflict=filename",
                payload,
                extra_headers={"Prefer": "resolution=merge-duplicates,return=minimal"},
            )
            return True, "Saved to Supabase"
        except Exception as e:
            logger.warning("Supabase save failed for %s: %s", filename, e)
            return False, f"Saved locally, but Supabase sync failed: {e}"

    def delete_file(self, filename: str, _message: str = "") -> tuple[bool, str]:
        if not self.configured:
            return False, "Deleted locally (Supabase not configured)"
        try:
            encoded = urllib.parse.quote(filename, safe="")
            self._request("DELETE", f"{self.table}?filename=eq.{encoded}")
            return True, "Deleted from Supabase"
        except Exception as e:
            logger.warning("Supabase delete failed for %s: %s", filename, e)
            return False, f"Deleted locally, but Supabase sync failed: {e}"


class GitHubSyncClient:
    """Commits/deletes curated markdown files via GitHub's Contents API."""

    def __init__(
        self,
        token: str | None = None,
        repo: str | None = None,
        branch: str | None = None,
        kb_prefix: str | None = None,
    ):
        self.token = token if token is not None else settings.GITHUB_TOKEN
        self.repo = (repo if repo is not None else settings.GITHUB_REPO).strip("/")
        self.branch = branch if branch is not None else settings.GITHUB_BRANCH
        self.kb_prefix = (kb_prefix if kb_prefix is not None else settings.GITHUB_KB_PREFIX).strip("/")

    @property
    def configured(self) -> bool:
        return bool(self.token and self.repo)

    def _file_url(self, filename: str) -> str:
        rel_path = f"{self.kb_prefix}/{filename}" if self.kb_prefix else filename
        encoded_path = urllib.parse.quote(rel_path, safe="/")
        return f"https://api.github.com/repos/{self.repo}/contents/{encoded_path}"

    def _request(self, method: str, url: str, body: dict | None = None) -> dict:
        headers = {
            "Authorization": f"Bearer {self.token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "EPBot-Admin",
        }
        data = None
        if body is not None:
            data = json.dumps(body).encode("utf-8")
            headers["Content-Type"] = "application/json"

        req = urllib.request.Request(url, data=data, headers=headers, method=method)
        with urllib.request.urlopen(req, timeout=15) as resp:
            raw = resp.read().decode("utf-8")
            return json.loads(raw) if raw else {}

    def _get_sha(self, filename: str) -> str | None:
        url = f"{self._file_url(filename)}?ref={urllib.parse.quote(self.branch)}"
        try:
            data = self._request("GET", url)
            return data.get("sha")
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            raise

    def put_file(self, filename: str, content: str, message: str) -> tuple[bool, str]:
        if not self.configured:
            return False, "Saved locally (set GITHUB_TOKEN and GITHUB_REPO to sync to GitHub)"
        try:
            sha = self._get_sha(filename)
            payload = {
                "message": message,
                "content": base64.b64encode(content.encode("utf-8")).decode("ascii"),
                "branch": self.branch,
            }
            if sha:
                payload["sha"] = sha
            self._request("PUT", self._file_url(filename), payload)
            return True, f"Synced to GitHub ({self.repo}@{self.branch})"
        except Exception as e:
            logger.warning("GitHub sync failed for %s: %s", filename, e)
            return False, f"Saved locally, but GitHub sync failed: {e}"

    def delete_file(self, filename: str, message: str) -> tuple[bool, str]:
        if not self.configured:
            return False, "Deleted locally (set GITHUB_TOKEN and GITHUB_REPO to sync to GitHub)"
        try:
            sha = self._get_sha(filename)
            if not sha:
                return True, f"Already absent on GitHub ({self.repo}@{self.branch})"
            payload = {
                "message": message,
                "sha": sha,
                "branch": self.branch,
            }
            self._request("DELETE", self._file_url(filename), payload)
            return True, f"Deleted from GitHub ({self.repo}@{self.branch})"
        except Exception as e:
            logger.warning("GitHub delete failed for %s: %s", filename, e)
            return False, f"Deleted locally, but GitHub sync failed: {e}"


class KBAdminService:
    """Thread-safe CRUD manager for curated markdown documents and Q&As."""

    def __init__(
        self,
        kb_dir: Path | None = None,
        github: GitHubSyncClient | None = None,
        supabase: SupabaseStorageClient | None = None,
        reindexer=None,
    ):
        self.kb_dir = Path(kb_dir) if kb_dir is not None else settings.KNOWLEDGE_BASE_DIR
        self.supabase = supabase if supabase is not None else SupabaseStorageClient()
        self.github = github if github is not None else GitHubSyncClient()
        self._reindexer = reindexer if reindexer is not None else rebuild_index
        self._lock = threading.Lock()

    @property
    def _cloud_client(self):
        if self.supabase.configured:
            return self.supabase
        return self.github

    def _resolve(self, filename: str) -> tuple[str, Path]:
        safe_name = normalize_filename(filename)
        path = (self.kb_dir / safe_name).resolve()
        if path.parent != self.kb_dir.resolve():
            raise InvalidFilenameError("Invalid filename path")
        return safe_name, path

    def _indexed_chunk_count(self) -> int:
        try:
            return VectorStore().collection.count()
        except Exception:
            return 0

    def sync_from_cloud(self) -> dict:
        """On startup, pull docs from Supabase (or seed Supabase if empty)."""
        if not self.supabase.configured:
            return {"synced": False, "reason": "supabase not configured"}

        with self._lock:
            self.kb_dir.mkdir(parents=True, exist_ok=True)
            rows = self.supabase.list_files()
            if not rows:
                seeded = 0
                for path in sorted(self.kb_dir.glob("*.md")):
                    ok, _ = self.supabase.put_file(path.name, path.read_text(encoding="utf-8"))
                    if ok:
                        seeded += 1
                logger.info("Seeded Supabase kb_documents with %d local files.", seeded)
                return {"synced": True, "seeded": seeded}

            remote_names = set()
            changed = False
            for row in rows:
                try:
                    safe_name, path = self._resolve(row["filename"])
                except InvalidFilenameError:
                    continue
                remote_names.add(safe_name)
                remote_content = row["content"]
                if not path.exists() or path.read_text(encoding="utf-8") != remote_content:
                    path.write_text(remote_content, encoding="utf-8")
                    changed = True

            for local_path in self.kb_dir.glob("*.md"):
                if local_path.name not in remote_names:
                    local_path.unlink()
                    changed = True

            if not changed and self._indexed_chunk_count() > 0:
                logger.info("Supabase matches local knowledge base (%d docs); skipping re-index.", len(remote_names))
                return {"synced": True, "documents": len(remote_names), "chunks_indexed": self._indexed_chunk_count(), "skipped_reindex": True}

            chunks = self._reindexer()
            logger.info("Synced %d docs from Supabase (%d chunks indexed).", len(remote_names), chunks)
            return {"synced": True, "documents": len(remote_names), "chunks_indexed": chunks}

    def get_status(self) -> dict:
        docs = self.list_documents()
        faqs = self.list_faqs()
        storage_backend = (
            "supabase" if self.supabase.configured
            else "github" if self.github.configured
            else "local"
        )
        return {
            "documents_count": len(docs),
            "faqs_count": len(faqs),
            "chunks_count": self._indexed_chunk_count(),
            "storage_backend": storage_backend,
            "supabase_configured": self.supabase.configured,
            "github_configured": self.github.configured,
            "github_repo": self.github.repo,
            "github_branch": self.github.branch,
        }

    # --- Markdown Documents -------------------------------------------------

    def list_documents(self) -> list[dict]:
        self.kb_dir.mkdir(parents=True, exist_ok=True)
        items = []
        for path in sorted(self.kb_dir.glob("*.md")):
            content = path.read_text(encoding="utf-8")
            stat = path.stat()
            items.append({
                "filename": path.name,
                "title": _extract_title(content, path.stem.replace("_", " ").title()),
                "size_bytes": stat.st_size,
                "modified_at": datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc).isoformat(),
                "is_faq_file": path.name == FAQ_FILENAME,
            })
        return items

    def get_document(self, filename: str) -> dict:
        safe_name, path = self._resolve(filename)
        if not path.exists():
            raise DocumentNotFoundError(f"Document '{safe_name}' not found")
        content = path.read_text(encoding="utf-8")
        stat = path.stat()
        return {
            "filename": safe_name,
            "title": _extract_title(content, path.stem.replace("_", " ").title()),
            "content": content,
            "size_bytes": stat.st_size,
            "modified_at": datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc).isoformat(),
            "is_faq_file": safe_name == FAQ_FILENAME,
        }

    def save_document(self, filename: str, content: str) -> dict:
        safe_name, path = self._resolve(filename)
        with self._lock:
            self.kb_dir.mkdir(parents=True, exist_ok=True)
            existed = path.exists()
            path.write_text(content, encoding="utf-8")
            chunks_indexed = self._reindexer()
            action = "update" if existed else "add"
            synced, gh_msg = self._cloud_client.put_file(
                safe_name,
                content,
                f"chore(kb): {action} {safe_name} via EPBot Admin",
            )
            return {
                "filename": safe_name,
                "chunks_indexed": chunks_indexed,
                "github_synced": synced,
                "github_message": gh_msg,
            }

    def delete_document(self, filename: str) -> dict:
        safe_name, path = self._resolve(filename)
        with self._lock:
            if not path.exists():
                raise DocumentNotFoundError(f"Document '{safe_name}' not found")
            path.unlink()
            chunks_indexed = self._reindexer()
            synced, gh_msg = self._cloud_client.delete_file(
                safe_name,
                f"chore(kb): delete {safe_name} via EPBot Admin",
            )
            return {
                "filename": safe_name,
                "chunks_indexed": chunks_indexed,
                "github_synced": synced,
                "github_message": gh_msg,
            }

    def reindex(self) -> dict:
        with self._lock:
            chunks_indexed = self._reindexer()
            return {"chunks_indexed": chunks_indexed}

    # --- Q&A (FAQ) Management -----------------------------------------------

    def _read_faqs_unlocked(self) -> list[dict]:
        path = self.kb_dir / FAQ_FILENAME
        if not path.exists():
            return []
        return parse_faqs_markdown(path.read_text(encoding="utf-8"))

    def _write_faqs_unlocked(self, faqs: list[dict], commit_msg: str) -> dict:
        self.kb_dir.mkdir(parents=True, exist_ok=True)
        path = self.kb_dir / FAQ_FILENAME
        if faqs:
            rendered = render_faqs_markdown(faqs)
            path.write_text(rendered, encoding="utf-8")
            chunks_indexed = self._reindexer()
            synced, gh_msg = self._cloud_client.put_file(FAQ_FILENAME, rendered, commit_msg)
        else:
            if path.exists():
                path.unlink()
            chunks_indexed = self._reindexer()
            synced, gh_msg = self._cloud_client.delete_file(FAQ_FILENAME, commit_msg)

        # Re-read so returned IDs match the persisted file
        saved_faqs = self._read_faqs_unlocked()
        return {
            "faqs": saved_faqs,
            "chunks_indexed": chunks_indexed,
            "github_synced": synced,
            "github_message": gh_msg,
        }

    def list_faqs(self) -> list[dict]:
        return self._read_faqs_unlocked()

    def add_faq(self, question: str, answer: str, category: str = "General") -> dict:
        with self._lock:
            faqs = self._read_faqs_unlocked()
            faqs.append({
                "question": question.strip(),
                "answer": answer.strip(),
                "category": (category or "General").strip() or "General",
            })
            return self._write_faqs_unlocked(faqs, "chore(kb): add FAQ via EPBot Admin")

    def update_faq(self, faq_id: str, question: str, answer: str, category: str = "General") -> dict:
        with self._lock:
            faqs = self._read_faqs_unlocked()
            for item in faqs:
                if item["id"] == faq_id:
                    item["question"] = question.strip()
                    item["answer"] = answer.strip()
                    item["category"] = (category or "General").strip() or "General"
                    return self._write_faqs_unlocked(faqs, "chore(kb): update FAQ via EPBot Admin")
            raise DocumentNotFoundError(f"FAQ '{faq_id}' not found")

    def delete_faq(self, faq_id: str) -> dict:
        with self._lock:
            faqs = self._read_faqs_unlocked()
            remaining = [item for item in faqs if item["id"] != faq_id]
            if len(remaining) == len(faqs):
                raise DocumentNotFoundError(f"FAQ '{faq_id}' not found")
            return self._write_faqs_unlocked(remaining, "chore(kb): delete FAQ via EPBot Admin")
