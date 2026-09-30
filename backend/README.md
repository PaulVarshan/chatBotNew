# AIESEC IGV Chatbot Backend — Quickstart Guide

> Hosting it for others? See [DEPLOYMENT.md](../DEPLOYMENT.md) (Render + Vercel).

## 1. Start the Application

Open PowerShell and run:

```powershell
cd d:\aiesec\chatBotNew\backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

> **Alternative (with venv activated):**
> ```powershell
> cd d:\aiesec\chatBotNew\backend
> .\.venv\Scripts\Activate.ps1
> uvicorn app.main:app --reload
> ```

---

## 2. Test in Browser (Swagger UI)

Once running, visit:
- **Interactive Swagger Docs:** [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)
- **API Health Check:** [http://127.0.0.1:8000/health](http://127.0.0.1:8000/health)

### How to Test `/api/chat`:
1. Expand **`POST /api/chat`**.
2. Click **Try it out**.
3. In the Request body, enter:
   ```json
   {
     "message": "How can I extend my visa?"
   }
   ```
4. Click **Execute**.

### Endpoints
- `POST /api/chat` — full reply as JSON: `{"response": "...", "sources": [...]}`
- `POST /api/chat/stream` — the reply streamed as newline-delimited JSON events
  (`sources`, then `token` pieces, optionally `error`, then `done`). The frontend uses this one.

Both accept `{"message": "...", "history": [{"role": "user" | "assistant", "content": "..."}]}`.
`history` is optional; the last 10 messages are used so follow-up questions work.

---

## 3. Tests and Re-indexing

From the `backend/` directory:

| Task | Command |
| :--- | :--- |
| **Install test tools** (once) | `.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt` |
| **Run the tests** (no API calls) | `.\.venv\Scripts\python.exe -m pytest` |
| **Run live tests** (call Gemini/OpenRouter, use quota) | `$env:RUN_LIVE_TESTS=1; .\.venv\Scripts\python.exe -m pytest -m live` |
| **Re-index the knowledge base** | `.\.venv\Scripts\python.exe -m app.ai.indexer` |

Re-index after editing anything in `knowledge_base/curated/`. It rebuilds the
ChromaDB collection from scratch, so removed text doesn't linger.

### How retrieval works
1. Each markdown file is split along its headings: one chunk per top-level (`#`) section,
   split further by subsection/paragraph if longer than 1500 characters. Each chunk
   starts with its heading path (e.g. `Visa Extension > Deadline`).
2. The question (plus the previous question, for follow-ups) is embedded with
   `all-MiniLM-L6-v2` (run with ONNX Runtime, no PyTorch) and the 6 closest chunks are fetched (cosine distance).
3. Chunks farther than `RAG_MAX_DISTANCE` (0.78) are dropped. If nothing is left, the bot
   says it doesn't have that information without calling the LLM.
4. The remaining chunks' section titles are returned as `sources` and shown under the answer.

---

## 4. Dual Provider Configuration (`.env`)

Located in `backend/.env` (not committed — copy `backend/.env.example` to `backend/.env` and add your own keys):
```env
# Primary LLM: Google Gemini (Fast, ~1s responses, 1500 free requests/day)
GEMINI_API_KEY=AIzaSy...
# Tried in order; a model out of quota (429) is skipped. ":effort" sets its reasoning level
GEMINI_MODEL=gemini-3.5-flash-lite,gemini-3.1-flash-lite,gemini-3.6-flash,gemini-3.8-flash:low

# Fallback LLM: OpenRouter (Takes over automatically if Gemini quota runs out)
OPENROUTER_API_KEY=sk-or-v1-...
OPENROUTER_MODEL=nvidia/nemotron-3-super-120b-a12b:free
```

### How Automatic Failover Works:
1. **Gemini First:** The server routes all questions to Google Gemini for ultra-fast, high-quality responses.
2. **Seamless Fallback:** If Gemini hits a rate limit (HTTP 429), runs out of quota, or encounters an error, `LLMService` catches it and immediately routes the request to OpenRouter without failing the user's question.


### Other settings (optional, in `.env`)
| Variable | Default | Purpose |
| :--- | :--- | :--- |
| `GEMINI_REASONING_EFFORT` | `minimal` | Gemini thinking level; `minimal` gives ~2s first words vs ~5s+ |
| `CORS_ORIGINS` | `http://localhost:5173,http://127.0.0.1:5173` | Frontend origins allowed to call the API |
| `RAG_TOP_K` / `RAG_MAX_DISTANCE` | `6` / `0.78` | Retrieval size and relevance cut-off |
| `LLM_TIMEOUT_SECONDS` / `LLM_MAX_RETRIES` | `20` / `1` | How quickly a stuck provider fails over |
| `MAX_MESSAGE_LENGTH` / `MAX_HISTORY_MESSAGES` | `2000` / `10` | Request limits |
