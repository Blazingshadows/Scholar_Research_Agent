import sys
from pathlib import Path

import fitz

sys.path.insert(0, str(Path(__file__).parent.parent))

from app.frontend.report_pdf import markdown_to_pdf_bytes


def _extract_all_text(pdf_bytes: bytes) -> str:
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    try:
        return "\n".join(page.get_text("text") for page in doc)
    finally:
        doc.close()


def test_produces_valid_pdf_bytes():
    pdf_bytes = markdown_to_pdf_bytes("## Executive Summary\n\nSome text.", title="Test Report")

    assert pdf_bytes.startswith(b"%PDF")


def test_title_and_content_are_rendered():
    pdf_bytes = markdown_to_pdf_bytes(
        "## Executive Summary\n\nOur model improves accuracy by 12%.", title="My Paper Report"
    )

    text = _extract_all_text(pdf_bytes)
    assert "My Paper Report" in text
    assert "Executive Summary" in text
    assert "Our model improves accuracy by 12%." in text


def test_table_content_is_rendered():
    markdown_text = "## Main Claims\n\n| ID | Claim |\n|---|---|\n| claim_1 | Our model is fast |\n"
    pdf_bytes = markdown_to_pdf_bytes(markdown_text, title="Test Report")

    text = _extract_all_text(pdf_bytes)
    assert "claim_1" in text
    assert "Our model is fast" in text


def test_short_report_fits_on_one_page():
    pdf_bytes = markdown_to_pdf_bytes("## Executive Summary\n\nShort text.", title="Test Report")

    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    try:
        assert doc.page_count == 1
    finally:
        doc.close()


def test_long_report_spans_multiple_pages():
    long_paragraph = "Lorem ipsum dolor sit amet consectetur adipiscing elit. " * 400
    markdown_text = f"## Executive Summary\n\n{long_paragraph}\n\n## Overall Assessment\n\n{long_paragraph}"
    pdf_bytes = markdown_to_pdf_bytes(markdown_text, title="Test Report")

    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    try:
        assert doc.page_count > 1
    finally:
        doc.close()
