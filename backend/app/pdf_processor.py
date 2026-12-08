from __future__ import annotations

import logging
import re
import tempfile
from functools import lru_cache
from pathlib import Path
from typing import Any

from docling.datamodel.base_models import InputFormat
from docling.datamodel.pipeline_options import PdfPipelineOptions, RapidOcrOptions
from docling.document_converter import DocumentConverter, PdfFormatOption
from pypdf import PdfReader

from .config import settings

logger = logging.getLogger(__name__)

IMAGE_PLACEHOLDER_RE = re.compile(r"<!--\s*image\s*-->", re.IGNORECASE)


def _clean_markdown(text: str) -> str:
    """Remove Docling image placeholder comments and normalize whitespace."""
    cleaned = IMAGE_PLACEHOLDER_RE.sub("", text or "")
    return cleaned.strip()


def _has_meaningful_text(pages: list[tuple[int, str]], min_chars: int = 30) -> bool:
    """Check whether extracted pages contain real readable text beyond placeholders."""
    total_chars = sum(len(_clean_markdown(content)) for _, content in pages)
    return total_chars >= min_chars


@lru_cache(maxsize=1)
def get_docling_converter() -> DocumentConverter:
    """Create and cache a fast digital-PDF Docling DocumentConverter."""
    pipeline_options = PdfPipelineOptions(
        do_ocr=False,
        do_table_structure=True,
    )
    return DocumentConverter(
        format_options={
            InputFormat.PDF: PdfFormatOption(pipeline_options=pipeline_options)
        }
    )


@lru_cache(maxsize=1)
def get_docling_ocr_converter() -> DocumentConverter:
    """Create and cache a RapidOCR-enabled Docling converter for scanned/image PDFs."""
    pipeline_options = PdfPipelineOptions(
        do_ocr=True,
        do_table_structure=True,
        ocr_options=RapidOcrOptions(),
    )
    return DocumentConverter(
        format_options={
            InputFormat.PDF: PdfFormatOption(pipeline_options=pipeline_options)
        }
    )


def _convert_with_docling(converter: DocumentConverter, pdf_path: Path) -> tuple[int, list[tuple[int, str]]]:
    """Run a Docling DocumentConverter and extract cleaned per-page markdown."""
    result = converter.convert(str(pdf_path))
    doc = result.document

    page_numbers = sorted(doc.pages.keys()) if doc.pages else []
    page_count = len(page_numbers)
    pages: list[tuple[int, str]] = []

    for page_no in page_numbers:
        md = _clean_markdown(doc.export_to_markdown(page_no=page_no) or "")
        if md:
            pages.append((int(page_no), md))

    if not pages:
        full_md = _clean_markdown(doc.export_to_markdown() or "")
        if full_md:
            pages.append((1, full_md))
            page_count = max(page_count, 1)

    return page_count, pages


def extract_pages_with_pypdf(pdf_path: Path) -> tuple[int, list[tuple[int, str]]]:
    """Fallback page-by-page text extraction using pypdf."""
    reader = PdfReader(str(pdf_path))
    pages: list[tuple[int, str]] = []
    for idx, page in enumerate(reader.pages, start=1):
        text = (page.extract_text() or "").strip()
        if text:
            pages.append((idx, text))
    return len(reader.pages), pages


def extract_pages_from_pdf(pdf_bytes: bytes, filename: str) -> tuple[int, list[tuple[int, str]]]:
    """Extract (page_count, [(page_number, markdown_text), ...]) using Docling with OCR fallback."""
    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
        tmp.write(pdf_bytes)
        tmp_path = Path(tmp.name)

    try:
        page_count = 0
        pages: list[tuple[int, str]] = []
        try:
            page_count, pages = _convert_with_docling(get_docling_converter(), tmp_path)
            if _has_meaningful_text(pages):
                return page_count, pages
        except Exception as exc:
            logger.warning("Fast Docling pass failed for %s (%s)", filename, exc)

        # Check pypdf in case text is embedded directly without Docling text items
        pypdf_count, pypdf_pages = extract_pages_with_pypdf(tmp_path)
        if _has_meaningful_text(pypdf_pages):
            return pypdf_count, pypdf_pages

        # Scanned or image-based PDF (e.g. infographic): run Docling RapidOCR pass
        logger.info("Running Docling RapidOCR pass for image-based PDF: %s", filename)
        ocr_count, ocr_pages = _convert_with_docling(get_docling_ocr_converter(), tmp_path)
        if ocr_pages:
            return max(ocr_count, pypdf_count), ocr_pages

        return max(page_count, pypdf_count), pages or pypdf_pages
    finally:
        tmp_path.unlink(missing_ok=True)


def split_text_with_overlap(text: str, chunk_size: int, chunk_overlap: int) -> list[str]:
    """Split text into overlapping chunks preferring paragraph or sentence boundaries."""
    cleaned = "\n".join(line.rstrip() for line in text.splitlines()).strip()
    if not cleaned:
        return []
    if len(cleaned) <= chunk_size:
        return [cleaned]

    chunks: list[str] = []
    start = 0
    text_len = len(cleaned)
    overlap = min(chunk_overlap, max(chunk_size // 3, 0))

    while start < text_len:
        end = min(start + chunk_size, text_len)
        if end < text_len:
            window = cleaned[start:end]
            split_at = max(
                window.rfind("\n\n"),
                window.rfind(". "),
                window.rfind("\n"),
                window.rfind(" "),
            )
            if split_at > chunk_size // 3:
                end = start + split_at + 1

        piece = cleaned[start:end].strip()
        if piece:
            chunks.append(piece)

        if end >= text_len:
            break
        start = max(end - overlap, start + 1)

    return chunks


def parse_and_chunk_pdf(
    pdf_bytes: bytes,
    filename: str,
    chunk_size: int | None = None,
    chunk_overlap: int | None = None,
) -> tuple[int, list[dict[str, Any]]]:
    """Parse a PDF with Docling and return (page_count, page-tagged chunks)."""
    size = chunk_size or settings.chunk_size
    overlap = chunk_overlap if chunk_overlap is not None else settings.chunk_overlap

    page_count, pages = extract_pages_from_pdf(pdf_bytes, filename)
    chunks: list[dict[str, Any]] = []
    chunk_idx = 0

    for page_number, page_text in pages:
        for piece in split_text_with_overlap(page_text, size, overlap):
            chunks.append(
                {
                    "page_number": page_number,
                    "chunk_index": chunk_idx,
                    "content": piece,
                }
            )
            chunk_idx += 1

    return page_count, chunks
