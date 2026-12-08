from __future__ import annotations

from contextlib import contextmanager
from typing import Any, Iterator

import psycopg
from pgvector.psycopg import register_vector
from psycopg.rows import dict_row

from .config import settings

SCHEMA_SQL = """
CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS uploaded_files (
    id SERIAL PRIMARY KEY,
    filename VARCHAR(255) NOT NULL UNIQUE,
    page_count INTEGER NOT NULL DEFAULT 0,
    file_size_bytes BIGINT NOT NULL DEFAULT 0,
    chunk_count INTEGER NOT NULL DEFAULT 0,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS documents (
    id SERIAL PRIMARY KEY,
    file_id INTEGER REFERENCES uploaded_files(id) ON DELETE CASCADE,
    filename VARCHAR(255) NOT NULL,
    page_number INTEGER NOT NULL DEFAULT 1,
    chunk_index INTEGER NOT NULL DEFAULT 0,
    content TEXT NOT NULL,
    embedding vector(384) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

ALTER TABLE documents
    ADD COLUMN IF NOT EXISTS content_tsv tsvector GENERATED ALWAYS AS (
        to_tsvector('english', coalesce(filename, '') || ' ' || coalesce(content, ''))
    ) STORED;

CREATE INDEX IF NOT EXISTS idx_documents_filename ON documents (filename);
CREATE INDEX IF NOT EXISTS idx_documents_embedding_hnsw
    ON documents USING hnsw (embedding vector_cosine_ops);
CREATE INDEX IF NOT EXISTS idx_documents_content_tsv
    ON documents USING gin (content_tsv);
"""


@contextmanager
def get_connection() -> Iterator[psycopg.Connection[Any]]:
    """Open a PostgreSQL connection with pgvector registered."""
    conn = psycopg.connect(settings.database_url, row_factory=dict_row)
    try:
        register_vector(conn)
        yield conn
    finally:
        conn.close()


def ensure_schema() -> None:
    """Create the pgvector extension, tables, full-text column, and indexes if needed."""
    with psycopg.connect(settings.database_url, autocommit=True) as conn:
        with conn.cursor() as cur:
            cur.execute(SCHEMA_SQL)


def upsert_document_chunks(
    filename: str,
    page_count: int,
    file_size_bytes: int,
    chunks: list[dict[str, Any]],
    embeddings: list[list[float]],
) -> dict[str, Any]:
    """Store file metadata and all embedded chunks in a single transaction."""
    if len(chunks) != len(embeddings):
        raise ValueError("chunks and embeddings must have the same length")

    with get_connection() as conn:
        with conn.transaction():
            with conn.cursor() as cur:
                cur.execute("DELETE FROM uploaded_files WHERE filename = %s", (filename,))
                cur.execute(
                    """
                    INSERT INTO uploaded_files (filename, page_count, file_size_bytes, chunk_count)
                    VALUES (%s, %s, %s, %s)
                    RETURNING id, filename, page_count, file_size_bytes, chunk_count, created_at
                    """,
                    (filename, page_count, file_size_bytes, len(chunks)),
                )
                file_row = cur.fetchone()
                file_id = file_row["id"]

                rows = [
                    (
                        file_id,
                        filename,
                        chunk["page_number"],
                        chunk["chunk_index"],
                        chunk["content"],
                        embedding,
                    )
                    for chunk, embedding in zip(chunks, embeddings)
                ]
                cur.executemany(
                    """
                    INSERT INTO documents (file_id, filename, page_number, chunk_index, content, embedding)
                    VALUES (%s, %s, %s, %s, %s, %s)
                    """,
                    rows,
                )
        return dict(file_row)


def list_uploaded_files() -> list[dict[str, Any]]:
    """Return all uploaded PDF metadata ordered newest first."""
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT id, filename, page_count, file_size_bytes, chunk_count, created_at
                FROM uploaded_files
                ORDER BY created_at DESC, id DESC
                """
            )
            return [dict(row) for row in cur.fetchall()]


def delete_uploaded_file(file_id: int) -> dict[str, Any] | None:
    """Delete an uploaded document and its cascaded vector chunks."""
    with get_connection() as conn:
        with conn.transaction():
            with conn.cursor() as cur:
                cur.execute(
                    """
                    DELETE FROM uploaded_files
                    WHERE id = %s
                    RETURNING id, filename
                    """,
                    (file_id,),
                )
                row = cur.fetchone()
                return dict(row) if row else None


def similarity_search(
    query_embedding: list[float],
    top_k: int = 5,
    filenames: list[str] | None = None,
) -> list[dict[str, Any]]:
    """Query PostgreSQL pgvector using cosine distance (<=>) across documents."""
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SET LOCAL hnsw.ef_search = 100")
            if filenames:
                cur.execute(
                    """
                    SELECT id, filename, page_number, chunk_index, content,
                           1 - (embedding <=> %s::vector) AS similarity
                    FROM documents
                    WHERE filename = ANY(%s)
                    ORDER BY embedding <=> %s::vector
                    LIMIT %s
                    """,
                    (query_embedding, filenames, query_embedding, top_k),
                )
            else:
                cur.execute(
                    """
                    SELECT id, filename, page_number, chunk_index, content,
                           1 - (embedding <=> %s::vector) AS similarity
                    FROM documents
                    ORDER BY embedding <=> %s::vector
                    LIMIT %s
                    """,
                    (query_embedding, query_embedding, top_k),
                )
            return [dict(row) for row in cur.fetchall()]


def hybrid_search(
    query_text: str,
    query_embedding: list[float],
    top_k: int = 12,
    filenames: list[str] | None = None,
    max_per_file: int = 3,
    candidate_k: int = 60,
    boosted_filenames: list[str] | None = None,
) -> list[dict[str, Any]]:
    """
    Hybrid retrieval designed for 100+ PDFs:
    1. High-recall pgvector HNSW semantic search (ef_search=100)
    2. PostgreSQL full-text search (tsvector GIN) for exact terms/names/codes
    3. Reciprocal Rank Fusion (RRF) + filename match boosting
    4. Cross-document diversity capping (max_per_file) so one PDF never crowds out 99+ others
    """
    rrf_k = 60.0
    boosted_set = set(boosted_filenames or [])

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SET LOCAL hnsw.ef_search = 100")

            # 1. Semantic candidates via pgvector HNSW
            if filenames:
                cur.execute(
                    """
                    SELECT id, filename, page_number, chunk_index, content,
                           1 - (embedding <=> %s::vector) AS similarity
                    FROM documents
                    WHERE filename = ANY(%s)
                    ORDER BY embedding <=> %s::vector
                    LIMIT %s
                    """,
                    (query_embedding, filenames, query_embedding, candidate_k),
                )
            else:
                cur.execute(
                    """
                    SELECT id, filename, page_number, chunk_index, content,
                           1 - (embedding <=> %s::vector) AS similarity
                    FROM documents
                    ORDER BY embedding <=> %s::vector
                    LIMIT %s
                    """,
                    (query_embedding, query_embedding, candidate_k),
                )
            vec_rows = [dict(r) for r in cur.fetchall()]

            # 2. Lexical candidates via PostgreSQL full-text search
            lex_rows: list[dict[str, Any]] = []
            if query_text.strip():
                if filenames:
                    cur.execute(
                        """
                        SELECT id, filename, page_number, chunk_index, content,
                               1 - (embedding <=> %s::vector) AS similarity,
                               ts_rank_cd(content_tsv, websearch_to_tsquery('english', %s)) AS lex_rank
                        FROM documents
                        WHERE filename = ANY(%s)
                          AND content_tsv @@ websearch_to_tsquery('english', %s)
                        ORDER BY lex_rank DESC
                        LIMIT %s
                        """,
                        (query_embedding, query_text, filenames, query_text, candidate_k),
                    )
                else:
                    cur.execute(
                        """
                        SELECT id, filename, page_number, chunk_index, content,
                               1 - (embedding <=> %s::vector) AS similarity,
                               ts_rank_cd(content_tsv, websearch_to_tsquery('english', %s)) AS lex_rank
                        FROM documents
                        WHERE content_tsv @@ websearch_to_tsquery('english', %s)
                        ORDER BY lex_rank DESC
                        LIMIT %s
                        """,
                        (query_embedding, query_text, query_text, candidate_k),
                    )
                lex_rows = [dict(r) for r in cur.fetchall()]

    # 3. Reciprocal Rank Fusion (RRF) combining semantic + lexical rankings
    fused: dict[int, dict[str, Any]] = {}

    for rank, row in enumerate(vec_rows, start=1):
        doc_id = row["id"]
        entry = fused.setdefault(doc_id, {**row, "rrf_score": 0.0})
        entry["rrf_score"] += 1.0 / (rrf_k + rank)

    for rank, row in enumerate(lex_rows, start=1):
        doc_id = row["id"]
        entry = fused.setdefault(doc_id, {**row, "rrf_score": 0.0})
        entry["rrf_score"] += 1.15 / (rrf_k + rank)

    # Boost chunks whose filename was explicitly referenced in the user's question
    for entry in fused.values():
        if entry["filename"] in boosted_set:
            entry["rrf_score"] *= 1.45

    ranked = sorted(
        fused.values(),
        key=lambda r: (r["rrf_score"], float(r.get("similarity", 0.0))),
        reverse=True,
    )

    # 4. Cross-document diversity selection (first pass respects max_per_file)
    selected: list[dict[str, Any]] = []
    overflow: list[dict[str, Any]] = []
    per_file_counts: dict[str, int] = {}

    for row in ranked:
        fname = row["filename"]
        count = per_file_counts.get(fname, 0)
        if count < max_per_file:
            selected.append(row)
            per_file_counts[fname] = count + 1
            if len(selected) >= top_k:
                break
        else:
            overflow.append(row)

    # Fill remaining slots if fewer unique files than needed to reach top_k
    if len(selected) < top_k and overflow:
        selected.extend(overflow[: top_k - len(selected)])

    return selected


def get_db_stats() -> dict[str, Any]:
    """Return PostgreSQL and pgvector health statistics."""
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) AS file_count FROM uploaded_files")
            file_count = cur.fetchone()["file_count"]
            cur.execute("SELECT COUNT(*) AS chunk_count FROM documents")
            chunk_count = cur.fetchone()["chunk_count"]
            return {"file_count": file_count, "chunk_count": chunk_count}
