# Phase 3: PDF loading using PyMuPDF
from pathlib import Path
from typing import List, TypedDict, Union

import fitz

PdfSource = Union[str, Path, bytes, bytearray]


class StyledLine(TypedDict):
    text: str
    font_size: float
    bold: bool


_BOLD_FLAG = 1 << 4  # PyMuPDF span flags bit for bold


def _is_bold_span(span: dict) -> bool:
    return bool(span.get("flags", 0) & _BOLD_FLAG) or "bold" in span.get("font", "").lower()


def load_pdf(source: PdfSource) -> fitz.Document:
    """Open a PDF from a file path or in-memory bytes."""
    if isinstance(source, (bytes, bytearray)):
        return fitz.open(stream=bytes(source), filetype="pdf")
    return fitz.open(str(source))


def extract_raw_text(source: PdfSource) -> str:
    """Extract and concatenate plain text from every page of a PDF."""
    doc = load_pdf(source)
    try:
        return "\n".join(page.get_text("text") for page in doc)
    finally:
        doc.close()


def extract_lines_with_style(source: PdfSource) -> List[StyledLine]:
    """Extract text lines with font size / bold info, in reading order across all pages.

    Used for heading detection based on visual formatting rather than
    guessing from wording alone - a line's own font size/boldness is a much
    more reliable, vocabulary-free signal that it's a heading.
    """
    doc = load_pdf(source)
    lines: List[StyledLine] = []
    try:
        for page in doc:
            for block in page.get_text("dict").get("blocks", []):
                for line in block.get("lines", []):
                    spans = line.get("spans", [])
                    text = "".join(span["text"] for span in spans).strip()
                    if not text:
                        continue
                    total_chars = sum(len(span["text"]) for span in spans)
                    bold_chars = sum(len(span["text"]) for span in spans if _is_bold_span(span))
                    lines.append(
                        {
                            "text": text,
                            "font_size": max(span["size"] for span in spans),
                            "bold": total_chars > 0 and (bold_chars / total_chars) > 0.5,
                        }
                    )
        return lines
    finally:
        doc.close()


def extract_metadata(source: PdfSource) -> dict:
    """Extract PDF document metadata (title, author, page count, ...)."""
    doc = load_pdf(source)
    try:
        metadata = dict(doc.metadata)
        metadata["page_count"] = doc.page_count
        return metadata
    finally:
        doc.close()
