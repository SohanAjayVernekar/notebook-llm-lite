from __future__ import annotations

import json
import logging
import re
import time
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Iterator

from fastapi import FastAPI, File, Header, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from .config import settings
from .database import (
    delete_uploaded_file,
    ensure_schema,
    get_db_stats,
    hybrid_search,
    list_uploaded_files,
    upsert_document_chunks,
)
from .embeddings import embed_query, embed_texts
from .llm import stream_rag_answer
from .pdf_processor import parse_and_chunk_pdf

logger = logging.getLogger(__name__)

BROAD_QUERY_RE = re.compile(
    r"\b(all\s+doc|all\s+file|all\s+pdf|compare|comparison|across|every\s+file|every\s+doc|"
    r"summarize|summary|overview|list\s+all|how\s+many\s+(file|doc|pdf)|which\s+(file|doc|pdf)|"
    r"differences|similarities|themes|topics\s+covered)\b",
    re.IGNORECASE,
)


@asynccontextmanager
async def lifespan(_: FastAPI):
    """Ensure PostgreSQL pgvector + full-text schema exists on startup."""
    try:
        ensure_schema()
    except Exception as exc:
        logger.warning("Could not initialize DB schema on startup: %s", exc)
    yield


app = FastAPI(
    title="Notebook LLM Lite API",
    description="Multi-Document Research AI with Docling, Hybrid pgvector+FTS (384-dim), and Groq streaming for 100+ PDFs.",
    version="2.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173", "*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class HistoryTurn(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=4000)
    allDocs: bool = True
    filenames: list[str] | None = None
    topK: int | None = Field(default=None, ge=1, le=30)
    deepMode: bool = False
    history: list[HistoryTurn] | None = None


def _detect_mentioned_filenames(question: str, all_files: list[dict]) -> list[str]:
    """Identify uploaded PDFs whose filename tokens appear in the user's question."""
    q_lower = question.lower()
    matched: list[str] = []
    for f in all_files:
        fname = f["filename"]
        stem = Path(fname).stem.lower()
        if stem in q_lower or fname.lower() in q_lower:
            matched.append(fname)
            continue
        # Match significant filename words (>= 4 chars)
        tokens = [t for t in re.split(r"[^a-z0-9]+", stem) if len(t) >= 4]
        if tokens and sum(1 for t in tokens if t in q_lower) >= min(2, len(tokens)):
            matched.append(fname)
    return matched


def _build_retrieval_query(question: str, history: list[HistoryTurn] | None) -> str:
    """Contextualize short follow-up questions with the previous user turn for better retrieval."""
    if not history or len(question.split()) >= 10:
        return question
    last_user_turns = [t.content.strip() for t in history if t.role == "user" and t.content.strip()]
    if not last_user_turns:
        return question
    prev_q = last_user_turns[-1][:240]
    return f"{prev_q} {question}"


@app.get("/api/health")
def health_check() -> dict:
    """Report backend, PostgreSQL pgvector, and Groq configuration status."""
    db_ok = True
    db_error = None
    stats = {"file_count": 0, "chunk_count": 0}
    try:
        stats = get_db_stats()
    except Exception as exc:
        db_ok = False
        db_error = str(exc)

    groq_configured = bool(
        settings.groq_api_key and settings.groq_api_key != "your_groq_api_key_here"
    )
    return {
        "status": "ok" if db_ok else "degraded",
        "database_connected": db_ok,
        "database_error": db_error,
        "groq_configured": groq_configured,
        "groq_model": settings.groq_model,
        "embedding_model": settings.embedding_model,
        "embedding_dimensions": 384,
        **stats,
    }


@app.get("/api/documents")
def get_documents() -> dict:
    """List all uploaded PDF documents stored in PostgreSQL."""
    files = list_uploaded_files()
    return {"documents": files}


@app.post("/api/documents/upload")
async def upload_documents(
    file: UploadFile | None = File(default=None),
    files: list[UploadFile] | None = File(default=None),
) -> dict:
    """Upload one or more PDF files, parse with Docling, embed, and store in pgvector."""
    incoming: list[UploadFile] = []
    if file is not None:
        incoming.append(file)
    if files:
        incoming.extend(files)

    if not incoming:
        raise HTTPException(status_code=400, detail="No PDF file provided.")

    ensure_schema()
    uploaded: list[dict] = []

    for upload in incoming:
        raw_name = upload.filename or "document.pdf"
        safe_name = Path(raw_name).name
        if not safe_name.lower().endswith(".pdf"):
            raise HTTPException(
                status_code=400,
                detail=f"Unsupported file '{safe_name}'. Only PDF files are supported.",
            )

        pdf_bytes = await upload.read()
        if not pdf_bytes:
            raise HTTPException(status_code=400, detail=f"Uploaded file '{safe_name}' is empty.")

        started = time.perf_counter()
        page_count, chunks = parse_and_chunk_pdf(pdf_bytes, safe_name)
        if not chunks:
            raise HTTPException(
                status_code=422,
                detail=f"Could not extract any readable text from '{safe_name}'.",
            )

        embeddings = embed_texts([chunk["content"] for chunk in chunks])
        record = upsert_document_chunks(
            filename=safe_name,
            page_count=page_count,
            file_size_bytes=len(pdf_bytes),
            chunks=chunks,
            embeddings=embeddings,
        )
        record["processing_ms"] = round((time.perf_counter() - started) * 1000, 1)
        uploaded.append(record)

    return {
        "uploaded": uploaded,
        "document": uploaded[0] if len(uploaded) == 1 else None,
        "documents": list_uploaded_files(),
    }


@app.delete("/api/documents/{file_id}")
def remove_document(file_id: int) -> dict:
    """Delete an uploaded document and all its vector chunks."""
    deleted = delete_uploaded_file(file_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Document not found.")
    return {"deleted": deleted, "documents": list_uploaded_files()}


@app.post("/api/chat")
def chat_across_documents(
    payload: ChatRequest,
    x_groq_api_key: str | None = Header(default=None),
) -> StreamingResponse:
    """Hybrid pgvector+FTS retrieval with cross-document diversity for 100+ PDFs + Groq streaming."""
    question = payload.question.strip()
    if not question:
        raise HTTPException(status_code=400, detail="Question cannot be empty.")

    all_files = list_uploaded_files()
    target_files = None if payload.allDocs else (payload.filenames or None)
    scoped_files = (
        all_files
        if target_files is None
        else [f for f in all_files if f["filename"] in set(target_files)]
    )

    is_broad = bool(BROAD_QUERY_RE.search(question))
    base_k = payload.topK or settings.top_k
    if payload.deepMode:
        effective_k = max(base_k, 20)
        candidate_k = 100
        max_per_file = 2 if (is_broad or len(scoped_files) >= 8) else 3
    elif is_broad:
        effective_k = max(base_k, 16)
        candidate_k = 80
        max_per_file = 2
    else:
        effective_k = base_k
        candidate_k = 60
        max_per_file = 3 if len(scoped_files) >= 3 else effective_k

    boosted_files = _detect_mentioned_filenames(question, scoped_files)
    retrieval_query = _build_retrieval_query(question, payload.history)

    req_start = time.perf_counter()
    query_vec = embed_query(retrieval_query)
    matches = hybrid_search(
        query_text=retrieval_query,
        query_embedding=query_vec,
        top_k=effective_k,
        filenames=target_files,
        max_per_file=max_per_file,
        candidate_k=candidate_k,
        boosted_filenames=boosted_files,
    )
    retrieval_ms = round((time.perf_counter() - req_start) * 1000, 1)

    matched_files_count = len({m["filename"] for m in matches})

    sources = [
        {
            "id": m["id"],
            "filename": m["filename"],
            "page_number": m["page_number"],
            "chunk_index": m["chunk_index"],
            "similarity": round(float(m["similarity"]), 4),
            "snippet": m["content"][:280].strip(),
            "content": m["content"],
        }
        for m in matches
    ]

    history_dicts = [
        {"role": turn.role, "content": turn.content}
        for turn in (payload.history or [])
    ]

    def event_stream() -> Iterator[str]:
        yield json.dumps(
            {
                "type": "sources",
                "sources": sources,
                "retrieval_ms": retrieval_ms,
                "searched_files": len(scoped_files),
                "matched_files": matched_files_count,
                "strategy": "deep-hybrid" if payload.deepMode else ("broad-hybrid" if is_broad else "smart-hybrid"),
            }
        ) + "\n"

        mode, token_iter = stream_rag_answer(
            question=question,
            chunks=matches,
            api_key_override=x_groq_api_key,
            history=history_dicts,
            library_files=scoped_files,
        )
        first_token_ms: float | None = None
        try:
            for token in token_iter:
                if first_token_ms is None:
                    first_token_ms = round((time.perf_counter() - req_start) * 1000, 1)
                yield json.dumps({"type": "token", "content": token}) + "\n"
        except Exception as exc:
            logger.exception("Error while streaming LLM response")
            yield json.dumps({"type": "error", "detail": str(exc)}) + "\n"

        total_ms = round((time.perf_counter() - req_start) * 1000, 1)
        yield json.dumps(
            {
                "type": "done",
                "mode": mode,
                "first_token_ms": first_token_ms or total_ms,
                "total_ms": total_ms,
            }
        ) + "\n"

    return StreamingResponse(event_stream(), media_type="application/x-ndjson")
