# Deploying EPBot

- **Backend** (FastAPI + RAG) → **Hugging Face Spaces** (free, Docker)
- **Frontend** (React/Vite) → **Vercel** (free)

Total time the first time: about 30 minutes, most of it waiting for the first build.

---

## Before you start

- [ ] **Rotate your API keys** if they were ever committed. Create new ones in
      [Google AI Studio](https://aistudio.google.com/apikey) and
      [OpenRouter](https://openrouter.ai/keys), delete the old ones, and update your local `backend/.env`.
- [ ] Your latest code is pushed to GitHub (Vercel deploys from there).

---

## Part 1 — Backend on Hugging Face Spaces

### 1. Create an account and a token
1. Sign up at [huggingface.co](https://huggingface.co/join).
2. Go to **Settings → Access Tokens → Create new token**, type **Write**, name it `epbot-deploy`. Copy it.
3. Log in from the `backend/` folder in PowerShell and paste the token when asked:
   ```powershell
   cd d:\aiesec\chatBotNew\backend
   .\.venv\Scripts\hf.exe auth login
   ```

### 2. Deploy
```powershell
.\.venv\Scripts\python.exe deploy\deploy_hf_space.py YOUR_HF_USERNAME/epbot
```
This creates the Space (Docker, free CPU) if needed and uploads only what the
image needs — never `.env`. Add `--dry-run` first if you want to see the file list.

The script prints three links: the commit, the **build logs**, and your **API URL**
(`https://YOUR_HF_USERNAME-epbot.hf.space`).

### 3. Add the secrets
On the Space page → **Settings → Variables and secrets**:

| Type | Name | Value |
|---|---|---|
| Secret | `GEMINI_API_KEY` | your new Gemini key |
| Secret | `OPENROUTER_API_KEY` | your new OpenRouter key |
| Variable | `GEMINI_MODEL` | `gemini-3.6-flash` |
| Variable | `CORS_ORIGINS` | leave for now — set in Part 3 |

Saving secrets restarts the Space automatically.

### 4. Wait for the build and check it
- The first build takes ~5–10 minutes (watch the **Logs** tab). Later builds are faster.
- When the status turns **Running**, open `https://YOUR_HF_USERNAME-epbot.hf.space/health`
  → should show `{"status":"healthy"}`.
- `https://YOUR_HF_USERNAME-epbot.hf.space/docs` lets you try `/api/chat` directly.

---

## Part 2 — Frontend on Vercel

1. Sign up at [vercel.com](https://vercel.com/signup) with your GitHub account.
2. **Add New → Project** → import the `chatBotNew` repository.
3. Configure:
   - **Root Directory:** `frontend`
   - **Framework Preset:** Vite (detected automatically)
   - **Environment Variables:** `VITE_API_URL` = `https://YOUR_HF_USERNAME-epbot.hf.space`
     (no trailing slash)
4. Click **Deploy**. You get a URL like `https://epbot-xyz.vercel.app`.

`VITE_API_URL` is baked in at build time — if you change it later, redeploy
(**Deployments → ⋯ → Redeploy**).

---

## Part 3 — Connect them (CORS)

The backend only answers browsers coming from allowed origins.

1. In the Space → **Settings → Variables and secrets**, set the variable
   `CORS_ORIGINS` = your Vercel URL, e.g. `https://epbot-xyz.vercel.app`
   (several allowed: separate with commas, no trailing slashes).
2. Optional — to also allow Vercel preview deployments, add
   `CORS_ORIGIN_REGEX` = `https://epbot-.*\.vercel\.app` (adjust the project name).
3. The Space restarts. Open your Vercel URL and ask a question. 🎉

---

## Updating later

| Changed | Do this |
|---|---|
| Backend code or knowledge base (`backend/`) | Run the deploy command from Part 1 step 2 again |
| Frontend (`frontend/`) | `git push` — Vercel redeploys automatically |
| Secrets / settings | Edit in the Space settings (restarts automatically) |

---

## Limits and behaviour

- **Sleeping:** a free Space sleeps after ~48 h with no visitors. The next visitor waits
  1–2 minutes while it wakes up and loads the model.
- **Rate limits** (change via Space variables; `0` disables):
  | Variable | Default | Meaning |
  |---|---|---|
  | `RATE_LIMIT_PER_MINUTE` | 10 | messages per minute per visitor |
  | `RATE_LIMIT_PER_DAY` | 100 | messages per day per visitor |
  | `RATE_LIMIT_TOTAL_PER_DAY` | 1000 | messages per day for everyone combined — protects your API quota |

  Counts reset when the Space restarts.
- **The Space's code is public** (needed so the frontend can reach it). That's fine —
  no secrets are in the code.

---

## Troubleshooting

| Symptom | Likely cause / fix |
|---|---|
| Frontend says "Unable to connect to backend server" | Space is sleeping or building — open the `/health` URL and wait. Check `VITE_API_URL` has no typo and no trailing slash. |
| Browser console shows a **CORS** error | `CORS_ORIGINS` doesn't exactly match the Vercel URL (`https://`, no trailing `/`). |
| Every answer is "Sorry, I'm having trouble reaching my AI service" | Secrets missing or wrong — check Space **Logs** for `Neither GEMINI_API_KEY nor OPENROUTER_API_KEY` or 401 errors. |
| "You're sending messages too quickly" | Rate limit — raise `RATE_LIMIT_PER_MINUTE` if testers share one network. |
| Build fails in the Space | Open the **Logs → Build** tab; the last lines show the error. |

### Testing the image locally (optional, needs Docker Desktop)
```powershell
cd d:\aiesec\chatBotNew\backend
docker build -t epbot-backend .
docker run --rm -p 7860:7860 --env-file .env epbot-backend
# then open http://localhost:7860/health
```
