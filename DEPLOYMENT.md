# Deploying EPBot

- **Backend** (FastAPI + RAG) → **Render** (free web service, Docker)
- **Frontend** (React/Vite) → **Vercel** (free)

The first time takes about 20–30 minutes. Free-tier terms change, so check
Render's and Vercel's pricing pages if anything below looks different.

---

## Before you start

- [ ] **Rotate your API keys** if they were ever committed or shared. Create new ones in
      [Google AI Studio](https://aistudio.google.com/apikey) and
      [OpenRouter](https://openrouter.ai/keys), delete the old ones, and update your local `backend/.env`.
- [ ] Your latest code is pushed to GitHub (both Render and Vercel deploy from there).

---

## Part 1 — Backend on Render

### 1. Create the service
1. Sign up at [render.com](https://dashboard.render.com/register) **with your GitHub account**.
2. Click **New → Blueprint**.
3. Connect GitHub if asked and pick the **`chatBotNew`** repository.
   Render finds [`render.yaml`](render.yaml) and shows one service, **`epbot-api`** (free).
4. Render asks for three values:

   | Name | Value |
   |---|---|
   | `GEMINI_API_KEY` | your **new** Gemini key |
   | `OPENROUTER_API_KEY` | your **new** OpenRouter key |
   | `CORS_ORIGINS` | `http://localhost:5173` for now — you'll change it in Part 3 |

5. Click **Apply** (or **Deploy Blueprint**).

### 2. Wait for the build and check it
- Open the service → **Logs**. The first build takes ~3–6 minutes.
- When it says **Live**, copy the URL at the top, e.g. `https://epbot-api.onrender.com`.
- Open `https://epbot-api.onrender.com/health` → should show `{"status":"healthy"}`.
- `https://epbot-api.onrender.com/docs` lets you try `/api/chat` directly.

---

## Part 2 — Frontend on Vercel

1. Sign up at [vercel.com](https://vercel.com/signup) with your GitHub account.
2. **Add New → Project** → import the `chatBotNew` repository.
3. Configure:
   - **Root Directory:** `frontend`
   - **Framework Preset:** Vite (detected automatically)
   - **Environment Variables:** `VITE_API_URL` = your Render URL, e.g. `https://epbot-api.onrender.com`
     (no trailing slash)
4. Click **Deploy**. You get a URL like `https://epbot-xyz.vercel.app`.

`VITE_API_URL` is baked in at build time — if you change it later, redeploy
(**Deployments → ⋯ → Redeploy**).

---

## Part 3 — Connect them (CORS)

The backend only answers browsers coming from allowed origins.

1. In Render → `epbot-api` → **Environment**, edit `CORS_ORIGINS` = your Vercel URL,
   e.g. `https://epbot-xyz.vercel.app` (several allowed: separate with commas, no trailing slashes).
2. Optional — to also allow Vercel preview deployments, add
   `CORS_ORIGIN_REGEX` = `https://epbot-.*\.vercel\.app` (adjust to your project name).
3. **Save Changes** — Render redeploys automatically (~1–2 min).
4. Open your Vercel URL and ask a question. 🎉

---

## Updating later

| Changed | Do this |
|---|---|
| Backend code or knowledge base (`backend/`) | `git push` — Render rebuilds automatically |
| Frontend (`frontend/`) | `git push` — Vercel redeploys automatically |
| Secrets / settings | Render → Environment (redeploys automatically) |

---

## Limits and behaviour

- **Sleeping:** a free Render service sleeps after ~15 minutes without requests. The next
  visitor waits roughly 30–60 seconds while it wakes up. Before a demo or test session,
  open the `/health` URL once to wake it.
- **Memory:** the backend uses ~130 MB idle and ~265 MB while answering — well inside
  the free 512 MB.
- **Rate limits** (change in Render → Environment; `0` disables):
  | Variable | Default | Meaning |
  |---|---|---|
  | `RATE_LIMIT_PER_MINUTE` | 10 | messages per minute per visitor |
  | `RATE_LIMIT_PER_DAY` | 100 | messages per day per visitor |
  | `RATE_LIMIT_TOTAL_PER_DAY` | 1000 | messages per day for everyone combined — protects your API quota |

  Counts reset when the service restarts or sleeps. If testers share one Wi-Fi network they
  may look like one visitor — raise the per-visitor limits for the session.

---

## Troubleshooting

| Symptom | Likely cause / fix |
|---|---|
| Frontend says "Unable to connect to backend server" | Render service is asleep or deploying — open the `/health` URL and wait. Check `VITE_API_URL` has no typo and no trailing slash. |
| Browser console shows a **CORS** error | `CORS_ORIGINS` doesn't exactly match the Vercel URL (`https://`, no trailing `/`). |
| Every answer is "Sorry, I'm having trouble reaching my AI service" | Keys missing or wrong — check Render **Logs** for `Neither GEMINI_API_KEY nor OPENROUTER_API_KEY` or 401 errors. |
| "You're sending messages too quickly" | Rate limit — raise `RATE_LIMIT_PER_MINUTE`. |
| Answers take 5–15 s and arrive all at once | Every Gemini model is out of free quota, so the slower OpenRouter fallback answers. Search the logs for `Gemini` — `429 ... PerDay` means the daily free quota is used up. Add models to `GEMINI_MODEL` (see [ai.dev/rate-limit](https://ai.dev/rate-limit) for yours), add `GEMINI_API_KEY_2` from a different Google project, or enable billing on the Gemini key. |
| Build fails on Render | Open **Logs** (or **Events → the failed deploy**); the last lines show the error. |

### Testing the image locally (optional, needs Docker Desktop)
```powershell
cd d:\aiesec\chatBotNew\backend
docker build -t epbot-backend .
docker run --rm -p 7860:7860 --env-file .env epbot-backend
# then open http://localhost:7860/health
```
