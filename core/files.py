"""
Document & Syllabus Target Brief Extractor.

Replaces deprecated PyPDF2 with PyMuPDF (fitz) for accurate page-numbered
extraction, upgrades PPTX parsing to include speaker notes & tables, and uses
the thread-safe GeminiClient for image transcription.
"""

from __future__ import annotations

from dataclasses import dataclass
from io import BytesIO
from typing import Optional

import pymupdf
from pptx import Presentation

from core.llm import GeminiClient


@dataclass
class ParsedDocument:
    filename: str
    text: str = ""
    page_count: int = 0
    error: Optional[str] = None

    @property
    def ok(self) -> bool:
        return self.error is None and bool(self.text.strip())


def parse_uploaded_file(uploaded_file, api_key: str = "") -> ParsedDocument:
    """
    Parse a Streamlit UploadedFile (PDF, PPTX, TXT/MD, PNG/JPG) into a
    structured ParsedDocument with page/slide markers.
    """
    filename = getattr(uploaded_file, "name", "document")
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""

    try:
        raw_bytes = uploaded_file.getvalue()

        if ext == "pdf":
            pages_out = []
            with pymupdf.open(stream=raw_bytes, filetype="pdf") as doc:
                page_count = len(doc)
                for idx, page in enumerate(doc, start=1):
                    page_text = (page.get_text("text") or "").strip()
                    if page_text:
                        pages_out.append(f"[Page {idx}]\n{page_text}")
            combined = "\n\n".join(pages_out).strip()
            if not combined:
                return ParsedDocument(
                    filename=filename,
                    page_count=page_count,
                    error="No selectable text found in PDF (it may be a scanned image). Upload screenshots/images or a text-based PDF.",
                )
            return ParsedDocument(filename=filename, text=combined, page_count=page_count)

        if ext == "pptx":
            prs = Presentation(BytesIO(raw_bytes))
            slides_out = []
            for idx, slide in enumerate(prs.slides, start=1):
                chunks = []
                for shape in slide.shapes:
                    if shape.has_text_frame and shape.text_frame.text.strip():
                        chunks.append(shape.text_frame.text.strip())
                    elif shape.has_table:
                        rows = [
                            " | ".join(cell.text.strip() for cell in row.cells)
                            for row in shape.table.rows
                        ]
                        chunks.append("\n".join(rows))
                if slide.has_notes_slide and slide.notes_slide.notes_text_frame:
                    notes = slide.notes_slide.notes_text_frame.text.strip()
                    if notes:
                        chunks.append(f"Notes: {notes}")
                if chunks:
                    slides_out.append(f"[Slide {idx}]\n" + "\n".join(chunks))
            return ParsedDocument(
                filename=filename,
                text="\n\n".join(slides_out).strip(),
                page_count=len(prs.slides),
            )

        if ext in ("txt", "md"):
            decoded = raw_bytes.decode("utf-8", errors="ignore").strip()
            return ParsedDocument(filename=filename, text=decoded, page_count=1)

        if ext in ("png", "jpg", "jpeg", "webp"):
            if not api_key or not api_key.strip():
                return ParsedDocument(
                    filename=filename,
                    error="Enter your Gemini API key in the sidebar to transcribe image notes.",
                )
            mime = "image/jpeg" if ext in ("jpg", "jpeg") else f"image/{ext}"
            client = GeminiClient(api_key=api_key)
            extracted = client.extract_image_notes(raw_bytes, mime_type=mime)
            return ParsedDocument(filename=filename, text=extracted, page_count=1)

        return ParsedDocument(filename=filename, error=f"Unsupported file format: .{ext}")

    except Exception as exc:
        return ParsedDocument(filename=filename, error=f"Failed to parse {filename}: {exc}")
