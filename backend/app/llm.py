from __future__ import annotations

import logging
from typing import Any, Iterator

from groq import Groq, NotFoundError

from .config import settings

logger = logging.getLogger(__name__)

PREFERRED_CHAT_MODELS = (
    "openai/gpt-oss-20b",
    "openai/gpt-oss-120b",
    "qwen/qwen3.8-27b",
    "llama-3.3-70b-versatile",
    "llama-3.1-8b-instant",
)

NON_CHAT_PREFIXES = (
    "whisper",
    "canopylabs/",
    "meta-llama/llama-prompt-guard",
)

SYSTEM_PROMPT = """You are Vector-Brain, an expert multi-document research AI capable of synthesizing knowledge across 100+ uploaded PDF files.
Answer the user's question using ONLY the Library Catalog and Retrieved Document Excerpts provided below.

Rules:
1. Cross-Document Synthesis: Connect, compare, and synthesize facts across ALL relevant documents — do not focus on just one file when multiple files contribute.
2. Strict Grounding & Citations: Cite every key fact inline using the exact format [Source: <filename>, p. <page>]. Never fabricate facts or page numbers.
3. Library Awareness: When asked how many files exist or what files are in the library, use the Library Catalog accurately.
4. ChatGPT-Quality Markdown: Format answers in clean GitHub-Flavored Markdown — clear headings, structured bullet lists, **bold** key terms, and clean Markdown comparison tables when comparing multiple files. Never output raw HTML tags like <br>.
5. Honest Gaps: If the retrieved excerpts do not contain enough information to fully answer, state clearly what was found and what is missing."""


def format_library_manifest(files: list[dict[str, Any]], max_entries: int = 150) -> str:
    """Build a compact catalog of all uploaded PDFs (scales cleanly to 100+ files)."""
    if not files:
        return "Library Catalog: 0 PDF files uploaded."

    total = len(files)
    shown = files[:max_entries]
    lines = [f"Library Catalog ({total} uploaded PDF files):"]
    for idx, f in enumerate(shown, start=1):
        lines.append(
            f"{idx}. {f['filename']} ({f.get('page_count', 0)} pages, {f.get('chunk_count', 0)} chunks)"
        )
    if total > max_entries:
        lines.append(f"... and {total - max_entries} additional PDF files.")
    return "\n".join(lines)


def format_context(chunks: list[dict[str, Any]]) -> str:
    """Format retrieved chunks grouped clearly with filename, page number, and cosine similarity."""
    sections = []
    for idx, chunk in enumerate(chunks, start=1):
        sim = float(chunk.get("similarity", 0.0))
        sections.append(
            f"[Excerpt {idx} | Source: {chunk['filename']}, p. {chunk['page_number']} | "
            f"cosine_similarity={sim:.3f}]\n{chunk['content']}"
        )
    return "\n\n---\n\n".join(sections)


def _select_fallback_model(client: Groq, failed_model: str) -> str:
    """Query Groq models API and pick the best active chat model."""
    available = [
        m.id
        for m in client.models.list().data
        if m.id != failed_model and not m.id.startswith(NON_CHAT_PREFIXES)
    ]
    for candidate in PREFERRED_CHAT_MODELS:
        if candidate in available:
            return candidate
    if available:
        return available[0]
    raise RuntimeError("No active chat models available for this Groq API key.")


def _create_chat_stream(client: Groq, model: str, messages: list[dict[str, str]]):
    """Create a streaming Groq chat completion with optimal latency and synthesis depth."""
    kwargs: dict[str, Any] = {
        "model": model,
        "messages": messages,
        "temperature": 0.2,
        "max_tokens": 2048,
        "stream": True,
    }
    if model.startswith("openai/gpt-oss"):
        kwargs["reasoning_effort"] = "low"
    return client.chat.completions.create(**kwargs)


def stream_rag_answer(
    question: str,
    chunks: list[dict[str, Any]],
    api_key_override: str | None = None,
    history: list[dict[str, str]] | None = None,
    library_files: list[dict[str, Any]] | None = None,
) -> tuple[str, Iterator[str]]:
    """Return (mode, token_iterator) using Groq streaming or extractive fallback."""
    if not chunks and not library_files:
        def empty_iter() -> Iterator[str]:
            yield (
                "No uploaded document chunks matched your query yet. "
                "Upload one or more PDF files in the left panel first."
            )
        return ("empty", empty_iter())

    api_key = (api_key_override or settings.groq_api_key or "").strip()
    if not api_key or api_key == "your_groq_api_key_here":
        def fallback_iter() -> Iterator[str]:
            if not chunks:
                yield "No matching excerpts were found in your uploaded PDFs."
                return
            top = chunks[0]
            yield (
                "Groq API key is not configured, so hybrid pgvector retrieval ran in "
                "**extractive preview mode**.\n\n"
                f"Most relevant excerpt from **{top['filename']}** (p. {top['page_number']}, "
                f"similarity {float(top.get('similarity', 0.0)):.2f}):\n\n"
                f"> {top['content'][:500].strip()}\n\n"
                "Add `GROQ_API_KEY` to `.env` (or paste it in the UI settings button) "
                "for full streaming AI synthesis across all sources."
            )
        return ("extractive", fallback_iter())

    client = Groq(api_key=api_key)
    manifest = format_library_manifest(library_files or [])
    context = format_context(chunks) if chunks else "No specific document excerpts matched."

    messages: list[dict[str, str]] = [{"role": "system", "content": SYSTEM_PROMPT}]

    # Include up to last 6 turns of conversation memory (trimmed for token efficiency)
    if history:
        for turn in history[-6:]:
            role = turn.get("role")
            content = (turn.get("content") or "").strip()
            if role in ("user", "assistant") and content:
                messages.append({"role": role, "content": content[:1200]})

    user_message = (
        f"{manifest}\n\n"
        f"Retrieved Document Excerpts:\n\n{context}\n\n"
        f"User Question: {question}"
    )
    messages.append({"role": "user", "content": user_message})

    def groq_iter() -> Iterator[str]:
        model = settings.groq_model
        try:
            stream = _create_chat_stream(client, model, messages)
        except NotFoundError:
            fallback_model = _select_fallback_model(client, model)
            logger.warning("Groq model %s unavailable; falling back to %s", model, fallback_model)
            stream = _create_chat_stream(client, fallback_model, messages)

        for event in stream:
            delta = event.choices[0].delta.content if event.choices else None
            if delta:
                yield delta

    return ("groq", groq_iter())
