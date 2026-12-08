# Notebook LLM Lite — Multi-Document Research AI

A "Second Brain" study notebook built from the **Notebook LLM Lite** implementation guide. Upload multiple PDFs, parse and chunk them with **Docling**, store **384-dimensional** embeddings in **PostgreSQL + pgvector**, and stream cited answers across all documents using **FastAPI**, **Groq**, and **Vue.js 3**.

## Architecture

- **Frontend (`frontend/`)**: Vue 3 + Vite
  - `src/App.vue` — Parent component managing the global `documents` state and layout (`Vector-Brain Notebook (Vue.js 3)`).
  - `src/components/DocumentManager.vue` — Multi-PDF drag-and-drop & file picker upload, per-document metadata (`pages`, `MB`, `chunks`), document scope filtering, and delete.
  - `src/components/ChatInterface.vue` — Multi-document semantic Q&A via streaming NDJSON (`POST /api/chat`), clickable source citation chips (`Source: <filename>, p. <page>`), cosine similarity scores, and latency metrics.
- **Backend (`backend/`)**: FastAPI + Docling + SentenceTransformers + Groq
  - `app/pdf_processor.py` — Docling PDF-to-Markdown extraction preserving page numbers, with `pypdf` fallback and overlapping chunking.
  - `app/embeddings.py` — `sentence-transformers/all-MiniLM-L6-v2` (normalized 384-dim vectors).
  - `app/database.py` — PostgreSQL + `pgvector` HNSW cosine similarity search (`embedding <=> query_vector`).
  - `app/llm.py` — Groq streaming chat completions (`llama-3.1-8b-instant`) with an extractive preview fallback when `GROQ_API_KEY` is unset.
- **Database (`docker-compose.yml`)**: `pgvector/pgvector:pg16` exposed on port `5433` (to avoid colliding with any local PostgreSQL on `5432`).

## Quick Start

### 1. Start PostgreSQL with pgvector

```bash
docker compose up -d --wait
```

### 2. Configure Environment

Copy `.env.example` to `.env` (already created with local defaults) and add your Groq API key:

```env
GROQ_API_KEY=gsk_your_key_here
```

*(You can also paste your Groq key directly in the UI header under **Set Groq Key** without restarting the server.)*

### 3. Run the FastAPI Backend

```powershell
cd backend
.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

### 4. Run the Vue.js 3 Frontend

```powershell
cd frontend
npm.cmd run dev
```

Open `http://localhost:5173` in your browser.

## Running Tests

```powershell
cd backend
.venv\Scripts\python.exe -m pytest -v
```
