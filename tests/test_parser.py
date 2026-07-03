import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import fitz

from parser.pdf_loader import extract_metadata, extract_raw_text, load_pdf
from parser.section_parser import parse_sections

SAMPLE_TEXT = (
    "Abstract\n"
    "This paper studies X.\n"
    "Introduction\n"
    "We introduce Y.\n"
    "Methodology\n"
    "We use Z.\n"
    "Results\n"
    "We improve accuracy by 12%.\n"
    "Conclusion\n"
    "We conclude W.\n"
)


def _make_pdf_bytes(text: str, title: str = "Test Paper") -> bytes:
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), text, fontsize=11)
    doc.set_metadata({"title": title})
    data = doc.tobytes()
    doc.close()
    return data


# --- pdf_loader ---


def test_load_pdf_from_bytes():
    doc = load_pdf(_make_pdf_bytes(SAMPLE_TEXT))
    try:
        assert doc.page_count == 1
    finally:
        doc.close()


def test_extract_raw_text_from_bytes():
    text = extract_raw_text(_make_pdf_bytes(SAMPLE_TEXT))
    assert "Abstract" in text
    assert "Methodology" in text


def test_extract_raw_text_from_path(tmp_path):
    pdf_path = tmp_path / "sample.pdf"
    pdf_path.write_bytes(_make_pdf_bytes(SAMPLE_TEXT))
    text = extract_raw_text(pdf_path)
    assert "Introduction" in text


def test_extract_metadata_from_bytes():
    metadata = extract_metadata(_make_pdf_bytes(SAMPLE_TEXT))
    assert metadata["title"] == "Test Paper"
    assert metadata["page_count"] == 1


# --- section_parser ---


def test_parse_sections_basic():
    sections = parse_sections(SAMPLE_TEXT)
    assert sections["abstract"] == "This paper studies X."
    assert sections["introduction"] == "We introduce Y."
    assert sections["methodology"] == "We use Z."
    assert sections["results"] == "We improve accuracy by 12%."
    assert sections["conclusion"] == "We conclude W."


def test_parse_sections_aliases():
    text = "Method\nDetails here.\nExperiments\nEval details.\n"
    sections = parse_sections(text)
    assert sections["methodology"] == "Details here."
    assert sections["results"] == "Eval details."


def test_parse_sections_numbered_headings():
    text = "1. Introduction\nBody text here.\n2. Conclusion\nFinal thoughts.\n"
    sections = parse_sections(text)
    assert sections["introduction"] == "Body text here."
    assert sections["conclusion"] == "Final thoughts."


def test_parse_sections_no_headings_returns_empty():
    assert parse_sections("Just some plain text with no headers.") == {}


def test_parse_sections_repeated_heading_concatenates():
    text = "Results\nFirst chunk.\nDiscussion\nSome talk.\nResults\nSecond chunk.\n"
    sections = parse_sections(text)
    assert sections["results"] == "First chunk.\nSecond chunk."


def test_parse_sections_limitations_is_its_own_section():
    text = "Results\nWe improve accuracy by 12%.\nLimitations\nOnly one dataset was evaluated.\nConclusion\nWe conclude W.\n"
    sections = parse_sections(text)
    assert sections["results"] == "We improve accuracy by 12%."
    assert sections["limitations"] == "Only one dataset was evaluated."
    assert sections["conclusion"] == "We conclude W."


def test_parse_sections_limitations_and_future_work_alias():
    text = "Limitations and Future Work\nSmall sample size.\n"
    sections = parse_sections(text)
    assert sections["limitations"] == "Small sample size."
