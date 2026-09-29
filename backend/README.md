# AIESEC IGV Chatbot Backend — Quickstart Guide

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

---

## 3. Useful Test Scripts

From the `backend/` directory:

| Script | Purpose | Command |
| :--- | :--- | :--- |
| **End-to-End RAG Test** | Test prompt + retrieval + LLM answer | `.\.venv\Scripts\python.exe test_rag.py` |
| **Retriever Test** | Test semantic search from ChromaDB | `.\.venv\Scripts\python.exe test_retriever.py` |
| **Re-index Knowledge Base** | Re-chunk and save new documents to ChromaDB | `.\.venv\Scripts\python.exe test_vector_store.py` |
| **Embedding Test** (`test_embeddings.py`) | Test loading, chunking, and generating vector embeddings | `.\.venv\Scripts\python.exe test_embeddings.py` |
| **Chunker Test** (`test_chunker.py`) | Test text splitting and chunk boundary logic | `.\.venv\Scripts\python.exe test_chunker.py` |
| **Loader Test** (`test_loader.py`) | Test loading raw files from knowledge base | `.\.venv\Scripts\python.exe test_loader.py` |

### Embedding Pipeline Test (`test_embeddings.py`):
Tests the core AI pipeline from raw documents to vector representations:
1. Loads documents via `KnowledgeBaseLoader`
2. Splits into chunks (`chunk_size=1000`, `chunk_overlap=200`) using `DocumentChunker`
3. Generates vector embeddings using `EmbeddingService`
4. Prints total counts and embedding dimension verification

```powershell
.\.venv\Scripts\python.exe test_embeddings.py
```

---

## 4. Dual Provider Configuration (`.env`)

Located in `backend/.env` (not committed — copy `backend/.env.example` to `backend/.env` and add your own keys):
```env
# Primary LLM: Google Gemini (Fast, ~1s responses, 1500 free requests/day)
GEMINI_API_KEY=AIzaSy...
GEMINI_MODEL=gemini-2.0-flash

# Fallback LLM: OpenRouter (Takes over automatically if Gemini quota runs out)
OPENROUTER_API_KEY=sk-or-v1-...
OPENROUTER_MODEL=nvidia/nemotron-3-super-120b-a12b:free
```

### How Automatic Failover Works:
1. **Gemini First:** The server routes all questions to Google Gemini for ultra-fast, high-quality responses.
2. **Seamless Fallback:** If Gemini hits a rate limit (HTTP 429), runs out of quota, or encounters an error, `LLMService` catches it and immediately routes the request to OpenRouter without failing the user's question.

