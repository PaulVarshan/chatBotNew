from fastapi.testclient import TestClient
import pytest

from app.api import admin as admin_api
from app.config import settings
from app.main import app
from app.services.kb_admin_service import (
    FAQ_FILENAME,
    GitHubSyncClient,
    InvalidFilenameError,
    KBAdminService,
    SupabaseStorageClient,
    normalize_filename,
    parse_faqs_markdown,
    render_faqs_markdown,
)


class FakeGitHub:
    def __init__(self, configured=True):
        self.configured = configured
        self.repo = "aiesec/chatBotNew"
        self.branch = "main"
        self.puts = []
        self.deletes = []

    def put_file(self, filename, content, message):
        self.puts.append((filename, content, message))
        if not self.configured:
            return False, "Saved locally"
        return True, f"Synced to GitHub ({self.repo}@{self.branch})"

    def delete_file(self, filename, message):
        self.deletes.append((filename, message))
        if not self.configured:
            return False, "Deleted locally"
        return True, f"Deleted from GitHub ({self.repo}@{self.branch})"


@pytest.fixture
def admin_client(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "ADMIN_PASSWORD", "secret-pass")
    gh = FakeGitHub(configured=True)
    reindexed = []
    service = KBAdminService(
        kb_dir=tmp_path,
        github=gh,
        supabase=SupabaseStorageClient(url="", service_key=""),
        reindexer=lambda: (reindexed.append(1) or 42),
    )
    monkeypatch.setattr(admin_api, "admin_service", service)
    with TestClient(app) as client:
        yield client, tmp_path, gh, reindexed


def test_normalize_filename_blocks_path_traversal():
    assert normalize_filename("project_support") == "project_support.md"
    assert normalize_filename("guide-1.md") == "guide-1.md"
    for bad in ["../.env", "sub/file.md", "..\\secret.md", ".hidden.md", "bad name.md"]:
        with pytest.raises(InvalidFilenameError):
            normalize_filename(bad)


def test_faq_markdown_round_trip():
    items = [
        {"question": "Where is orientation?", "answer": "At University of Kelaniya.\n# Extra heading", "category": "Project Support"},
        {"question": "Who do I contact?", "answer": "Email your EP manager.", "category": "AIESEC Contacts"},
    ]
    md = render_faqs_markdown(items)
    parsed = parse_faqs_markdown(md)
    assert len(parsed) == 2
    assert parsed[0]["question"] == "Where is orientation?"
    assert parsed[0]["category"] == "Project Support"
    assert "## Extra heading" in parsed[0]["answer"]
    assert parsed[1]["question"] == "Who do I contact?"


def test_admin_auth_guards(admin_client, monkeypatch):
    client, _, _, _ = admin_client

    assert client.post("/api/admin/verify").status_code == 401
    assert client.post("/api/admin/verify", headers={"X-Admin-Password": "wrong"}).status_code == 401
    ok = client.post("/api/admin/verify", headers={"X-Admin-Password": "secret-pass"})
    assert ok.status_code == 200
    assert ok.json()["ok"] is True

    monkeypatch.setattr(settings, "ADMIN_PASSWORD", "")
    assert client.post("/api/admin/verify", headers={"X-Admin-Password": "secret-pass"}).status_code == 503


def test_document_crud_reindexes_and_syncs_github(admin_client):
    client, tmp_path, gh, reindexed = admin_client
    headers = {"X-Admin-Password": "secret-pass"}

    # Create
    res = client.put(
        "/api/admin/documents/project_support.md",
        headers=headers,
        json={"content": "# Project Support\n\nDetails about projects."},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["filename"] == "project_support.md"
    assert body["chunks_indexed"] == 42
    assert body["github_synced"] is True
    assert (tmp_path / "project_support.md").exists()
    assert len(reindexed) == 1
    assert gh.puts[-1][0] == "project_support.md"

    # List & Read
    docs = client.get("/api/admin/documents", headers=headers).json()["documents"]
    assert len(docs) == 1
    assert docs[0]["title"] == "Project Support"

    fetched = client.get("/api/admin/documents/project_support.md", headers=headers).json()
    assert "Details about projects." in fetched["content"]

    # Delete
    deleted = client.delete("/api/admin/documents/project_support.md", headers=headers)
    assert deleted.status_code == 200
    assert not (tmp_path / "project_support.md").exists()
    assert gh.deletes[-1][0] == "project_support.md"


def test_faq_crud_manages_faqs_md_and_syncs_github(admin_client):
    client, tmp_path, gh, reindexed = admin_client
    headers = {"X-Admin-Password": "secret-pass"}

    # Add
    created = client.post(
        "/api/admin/faqs",
        headers=headers,
        json={
            "question": "What do I bring on day 1?",
            "answer": "Bring your passport copy and water bottle.",
            "category": "Project Support",
        },
    )
    assert created.status_code == 200
    faqs = created.json()["faqs"]
    assert len(faqs) == 1
    faq_id = faqs[0]["id"]
    assert (tmp_path / FAQ_FILENAME).exists()
    assert gh.puts[-1][0] == FAQ_FILENAME

    # Update
    updated = client.put(
        f"/api/admin/faqs/{faq_id}",
        headers=headers,
        json={
            "question": "What should I bring on day 1?",
            "answer": "Passport copy, water bottle, and sunscreen.",
            "category": "Project Support",
        },
    )
    assert updated.status_code == 200
    faqs = updated.json()["faqs"]
    assert faqs[0]["question"] == "What should I bring on day 1?"
    new_id = faqs[0]["id"]

    # Delete last FAQ removes faqs.md cleanly
    deleted = client.delete(f"/api/admin/faqs/{new_id}", headers=headers)
    assert deleted.status_code == 200
    assert deleted.json()["faqs"] == []
    assert not (tmp_path / FAQ_FILENAME).exists()
    assert gh.deletes[-1][0] == FAQ_FILENAME
    assert len(reindexed) == 3


def test_github_client_unconfigured_is_graceful():
    gh = GitHubSyncClient(token="", repo="")
    assert gh.configured is False
    synced, msg = gh.put_file("test.md", "# Test", "msg")
    assert synced is False
    assert "GITHUB_TOKEN" in msg


def test_supabase_sync_from_cloud_seeds_and_pulls(tmp_path):
    class FakeSupabase:
        def __init__(self, rows):
            self.configured = True
            self.rows = dict(rows)

        def list_files(self):
            return [{"filename": k, "content": v} for k, v in self.rows.items()]

        def put_file(self, filename, content, _msg=""):
            self.rows[filename] = content
            return True, "Saved to Supabase"

        def delete_file(self, filename, _msg=""):
            self.rows.pop(filename, None)
            return True, "Deleted from Supabase"

    # 1. Empty Supabase gets seeded from local disk
    (tmp_path / "local.md").write_text("# Local", encoding="utf-8")
    sb = FakeSupabase({})
    reindexed = []
    svc = KBAdminService(kb_dir=tmp_path, supabase=sb, reindexer=lambda: (reindexed.append(1) or 5))
    assert svc.sync_from_cloud()["seeded"] == 1
    assert sb.rows["local.md"] == "# Local"

    # 2. Populated Supabase overwrites local disk and removes stale local files
    (tmp_path / "stale.md").write_text("# Stale", encoding="utf-8")
    sb.rows["remote.md"] = "# Remote"
    res = svc.sync_from_cloud()
    assert res["documents"] == 2
    assert (tmp_path / "remote.md").exists()
    assert not (tmp_path / "stale.md").exists()
    assert svc.get_status()["storage_backend"] == "supabase"
    assert SupabaseStorageClient(url="", service_key="").configured is False
