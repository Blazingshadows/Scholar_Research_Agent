# Phase 3: PDF loading using PyMuPDF
from pathlib import Path
from typing import Union

import fitz

PdfSource = Union[str, Path, bytes, bytearray]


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


def extract_metadata(source: PdfSource) -> dict:
    """Extract PDF document metadata (title, author, page count, ...)."""
    doc = load_pdf(source)
    try:
        metadata = dict(doc.metadata)
        metadata["page_count"] = doc.page_count
        return metadata
    finally:
        doc.close()
