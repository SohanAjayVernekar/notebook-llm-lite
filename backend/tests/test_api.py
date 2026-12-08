from __future__ import annotations

import json
import sys
from pathlib import Path

from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.main import app  # noqa: E402
from app.pdf_processor import split_text_with_overlap  # noqa: E402


def build_minimal_pdf(pages: list[str]) -> bytes:
    """Create a valid multi-page PDF containing the provided plain-text lines."""
    objects: list[bytes] = []

    # 1: Catalog, 2: Pages
    page_ids = []
    content_ids = []
    font_id = 3 + len(pages) * 2

    for i in range(len(pages)):
        page_ids.append(3 + i * 2)
        content_ids.append(4 + i * 2)

    objects.append(b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n")
    kids = " ".join(f"{pid} 0 R" for pid in page_ids)
    objects.append(
        f"2 0 obj\n<< /Type /Pages /Kids [{kids}] /Count {len(pages)} >>\nendobj\n".encode("latin-1")
    )

    for idx, text in enumerate(pages):
        pid = page_ids[idx]
        cid = content_ids[idx]
        escaped = text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
        stream = f"BT /F1 12 Tf 72 720 Td ({escaped}) Tj ET".encode("latin-1")
        objects.append(
            (
                f"{pid} 0 obj\n<< /Type /Page /Parent 2 0 R "
                f"/MediaBox [0 0 612 792] /Resources << /Font << /F1 {font_id} 0 R >> >> "
                f"/Contents {cid} 0 R >>\nendobj\n"
            ).encode("latin-1")
        )
        objects.append(
            f"{cid} 0 obj\n<< /Length {len(stream)} >>\nstream\n".encode("latin-1")
            + stream
            + b"\nendstream\nendobj\n"
        )

    objects.append(
        f"{font_id} 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj\n".encode("latin-1")
    )

    pdf = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for obj in objects:
        offsets.append(len(pdf))
        pdf.extend(obj)

    xref_pos = len(pdf)
    pdf.extend(f"xref\n0 {len(offsets)}\n".encode("latin-1"))
    pdf.extend(b"0000000000 65535 f \n")
    for off in offsets[1:]:
        pdf.extend(f"{off:010d} 00000 n \n".encode("latin-1"))

    pdf.extend(
        f"trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode("latin-1")
    )
    return bytes(pdf)


def test_split_text_with_overlap() -> None:
    text = "First sentence here. " * 30
    chunks = split_text_with_overlap(text, chunk_size=150, chunk_overlap=30)
    assert len(chunks) > 1
    assert all(len(c) <= 160 for c in chunks)


def test_end_to_end_multi_pdf_rag_flow() -> None:
    physics_pdf = build_minimal_pdf([
        "Newton third law states that every action has an equal and opposite reaction.",
        "Rockets generate thrust by expelling high-speed exhaust gases backward.",
    ])
    chemistry_pdf = build_minimal_pdf([
        "Liquid hydrogen combined with liquid oxygen forms a high-efficiency cryogenic rocket propellant.",
    ])

    uploaded_ids: list[int] = []

    with TestClient(app) as client:
        health = client.get("/api/health")
        assert health.status_code == 200
        health_data = health.json()
        assert health_data["database_connected"] is True
        assert health_data["embedding_dimensions"] == 384

        try:
            res1 = client.post(
                "/api/documents/upload",
                files={"file": ("Physics_Test.pdf", physics_pdf, "application/pdf")},
            )
            assert res1.status_code == 200, res1.text
            doc1 = res1.json()["document"]
            assert doc1["filename"] == "Physics_Test.pdf"
            assert doc1["page_count"] == 2
            assert doc1["chunk_count"] >= 2
            uploaded_ids.append(doc1["id"])

            res2 = client.post(
                "/api/documents/upload",
                files={"file": ("Chemistry_Test.pdf", chemistry_pdf, "application/pdf")},
            )
            assert res2.status_code == 200, res2.text
            doc2 = res2.json()["document"]
            assert doc2["filename"] == "Chemistry_Test.pdf"
            assert doc2["page_count"] == 1
            uploaded_ids.append(doc2["id"])

            docs_resp = client.get("/api/documents")
            assert docs_resp.status_code == 200
            names = {d["filename"] for d in docs_resp.json()["documents"]}
            assert {"Physics_Test.pdf", "Chemistry_Test.pdf"}.issubset(names)

            chat_resp = client.post(
                "/api/chat",
                json={"question": "What cryogenic propellant uses liquid hydrogen and liquid oxygen?", "allDocs": True},
            )
            assert chat_resp.status_code == 200
            events = [json.loads(line) for line in chat_resp.text.splitlines() if line.strip()]
            sources_event = next(e for e in events if e["type"] == "sources")
            done_event = next(e for e in events if e["type"] == "done")

            assert len(sources_event["sources"]) >= 1
            assert sources_event["sources"][0]["filename"] == "Chemistry_Test.pdf"
            assert sources_event["sources"][0]["page_number"] == 1
            assert done_event["total_ms"] > 0
        finally:
            for fid in uploaded_ids:
                client.delete(f"/api/documents/{fid}")
