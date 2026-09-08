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

---

## 4. Configuration (`.env`)

Located in `backend/.env`:
```env
OPENROUTER_API_KEY=your_key_here
OPENROUTER_MODEL=nvidia/nemotron-3.5-lightning:free
```
