"""Deploy the backend to a Hugging Face Space (Docker SDK).

Uploads a clean snapshot of only the files the Docker image needs — never
.env, .venv or the local ChromaDB — and replaces whatever the Space had.
The Space is created if it doesn't exist yet.

One-time setup (from backend/):
    .\\.venv\\Scripts\\hf.exe auth login        # paste a token with "write" access

Deploy (from backend/):
    .\\.venv\\Scripts\\python.exe deploy\\deploy_hf_space.py YOUR_HF_USERNAME/epbot
    .\\.venv\\Scripts\\python.exe deploy\\deploy_hf_space.py YOUR_HF_USERNAME/epbot --dry-run
"""
import argparse
import shutil
import sys
import tempfile
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]

# Everything the Dockerfile copies, relative to backend/
INCLUDE = [
    "Dockerfile",
    ".dockerignore",
    "requirements.txt",
    "app",
    "knowledge_base/curated",
]

SKIP_NAMES = {"__pycache__", ".env", ".DS_Store"}

SPACE_README = """---
title: EPBot API
emoji: 🤖
colorFrom: blue
colorTo: indigo
sdk: docker
app_port: 7860
pinned: false
short_description: AIESEC EP chatbot backend (FastAPI + RAG)
---

# EPBot API

Backend for the AIESEC EP chatbot. Deployed from the `backend/` folder of the
main repository with `deploy/deploy_hf_space.py` — edit the code there, not here.

- Health check: `/health`
- API docs: `/docs`
- Chat: `POST /api/chat` and `POST /api/chat/stream`

Required secrets (Settings → Variables and secrets): `GEMINI_API_KEY` and/or
`OPENROUTER_API_KEY`. Set `CORS_ORIGINS` to the frontend URL.
"""


def build_staging(staging: Path) -> list[str]:
    files = []
    for entry in INCLUDE:
        source = BACKEND_DIR / entry
        if not source.exists():
            sys.exit(f"Missing {source} — run this from the chatbot repository.")
        paths = [source] if source.is_file() else sorted(p for p in source.rglob("*") if p.is_file())
        for path in paths:
            relative = path.relative_to(BACKEND_DIR)
            if any(part in SKIP_NAMES for part in relative.parts) or path.suffix == ".pyc":
                continue
            target = staging / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, target)
            files.append(relative.as_posix())

    (staging / "README.md").write_text(SPACE_README, encoding="utf-8")
    files.append("README.md")
    return files


def main():
    parser = argparse.ArgumentParser(description="Deploy the EPBot backend to a Hugging Face Space.")
    parser.add_argument("space", help="Space id, e.g. your-username/epbot")
    parser.add_argument("--dry-run", action="store_true", help="List the files that would be uploaded and stop")
    parser.add_argument("--private", action="store_true",
                        help="Create the Space as private (the frontend can't reach a private Space)")
    args = parser.parse_args()

    with tempfile.TemporaryDirectory() as tmp:
        staging = Path(tmp)
        files = build_staging(staging)

        # Last line of defence against uploading secrets
        leaked = [f for f in files if Path(f).name.startswith(".env")]
        if leaked:
            sys.exit(f"Refusing to upload secret files: {leaked}")

        print(f"{len(files)} files to upload:")
        for f in files:
            print(f"  {f}")
        if args.dry_run:
            return

        from huggingface_hub import HfApi

        api = HfApi()
        try:
            user = api.whoami()["name"]
        except Exception:
            sys.exit("Not logged in to Hugging Face. Run: .\\.venv\\Scripts\\hf.exe auth login")
        print(f"\nLogged in as {user}")

        api.create_repo(
            args.space, repo_type="space", space_sdk="docker", private=args.private, exist_ok=True
        )
        commit = api.upload_folder(
            repo_id=args.space,
            repo_type="space",
            folder_path=staging,
            # Replace the whole Space so deleted local files disappear there too
            delete_patterns="*",
            commit_message="Deploy EPBot backend",
        )

    subdomain = args.space.replace("/", "-").replace("_", "-").replace(".", "-").lower()
    print(f"\nUploaded: {commit.commit_url}")
    print(f"Build logs: https://huggingface.co/spaces/{args.space}?logs=build")
    print(f"API URL (once built): https://{subdomain}.hf.space")


if __name__ == "__main__":
    main()
