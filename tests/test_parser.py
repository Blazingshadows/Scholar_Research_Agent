import sys
from pathlib import Path
from typing import List

sys.path.insert(0, str(Path(__file__).parent.parent))

import fitz

from parser.pdf_loader import StyledLine, extract_lines_with_style, extract_metadata, extract_raw_text, load_pdf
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


def _plain_lines(text: str, font_size: float = 10.0, bold: bool = False) -> List[StyledLine]:
    """Build a uniform-font StyledLine list from plain text - for testing the
    numbering/alias-matching paths without any font variance, matching how
    the old raw-string-based parse_sections behaved."""
    return [{"text": line, "font_size": font_size, "bold": bold} for line in text.splitlines() if line.strip()]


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


def test_extract_lines_with_style_reports_size_and_bold():
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), "Bold Heading", fontsize=14, fontname="hebo")
    page.insert_text((72, 100), "Normal body text.", fontsize=10)
    data = doc.tobytes()
    doc.close()

    lines = extract_lines_with_style(data)

    assert lines[0]["text"] == "Bold Heading"
    assert lines[0]["font_size"] == 14.0
    assert lines[0]["bold"] is True

    assert lines[1]["text"] == "Normal body text."
    assert lines[1]["font_size"] == 10.0
    assert lines[1]["bold"] is False


def test_extract_lines_with_style_majority_bold_rule():
    """A line with one bold word among mostly non-bold text should not be
    classified as bold overall - only a line that's predominantly bold is."""
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), "This is a ", fontsize=10, fontname="helv")
    page.insert_text((72 + 50, 72), "critical", fontsize=10, fontname="hebo")
    page.insert_text((72 + 90, 72), " point in the middle of a sentence.", fontsize=10, fontname="helv")
    data = doc.tobytes()
    doc.close()

    lines = extract_lines_with_style(data)
    mixed_line = next(line for line in lines if "critical" in line["text"])

    assert mixed_line["bold"] is False


# --- section_parser: numbering / alias behavior (unchanged from before) ---


def test_parse_sections_basic():
    sections = parse_sections(_plain_lines(SAMPLE_TEXT))
    assert sections["abstract"] == "This paper studies X."
    assert sections["introduction"] == "We introduce Y."
    assert sections["methodology"] == "We use Z."
    assert sections["results"] == "We improve accuracy by 12%."
    assert sections["conclusion"] == "We conclude W."


def test_parse_sections_aliases():
    text = "Method\nDetails here.\nExperiments\nEval details.\n"
    sections = parse_sections(_plain_lines(text))
    assert sections["methodology"] == "Details here."
    assert sections["results"] == "Eval details."


def test_parse_sections_numbered_headings():
    text = "1. Introduction\nBody text here.\n2. Conclusion\nFinal thoughts.\n"
    sections = parse_sections(_plain_lines(text))
    assert sections["introduction"] == "Body text here."
    assert sections["conclusion"] == "Final thoughts."


def test_parse_sections_no_headings_returns_empty():
    assert parse_sections(_plain_lines("Just some plain text with no headers.")) == {}


def test_parse_sections_repeated_heading_concatenates():
    text = "Results\nFirst chunk.\nDiscussion\nSome talk.\nResults\nSecond chunk.\n"
    sections = parse_sections(_plain_lines(text))
    assert sections["results"] == "First chunk.\nSecond chunk."


def test_parse_sections_limitations_is_its_own_section():
    text = "Results\nWe improve accuracy by 12%.\nLimitations\nOnly one dataset was evaluated.\nConclusion\nWe conclude W.\n"
    sections = parse_sections(_plain_lines(text))
    assert sections["results"] == "We improve accuracy by 12%."
    assert sections["limitations"] == "Only one dataset was evaluated."
    assert sections["conclusion"] == "We conclude W."


def test_parse_sections_limitations_and_future_work_alias():
    text = "Limitations and Future Work\nSmall sample size.\n"
    sections = parse_sections(_plain_lines(text))
    assert sections["limitations"] == "Small sample size."


# --- section_parser: new capability - unaliased headings get their own section ---


def test_numbered_unaliased_heading_gets_its_own_section():
    text = "4. Results\nWe achieved good results.\n5. Ablation Study\nRemoving X hurt performance.\n6. Conclusion\nWe conclude.\n"
    sections = parse_sections(_plain_lines(text))

    assert sections["results"] == "We achieved good results."
    assert sections["ablation study"] == "Removing X hurt performance."
    assert sections["conclusion"] == "We conclude."


def test_font_size_based_heading_detection_for_unaliased_heading():
    """A heading that's neither numbered nor a known alias should still be
    detected via its font size being visually distinct from body text."""
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), "Introduction", fontsize=10)
    page.insert_text((72, 90), "Some intro text here.", fontsize=10)
    page.insert_text((72, 108), "Important Facts", fontsize=14, fontname="hebo")
    page.insert_text((72, 126), "The secret code is XYZ-123.", fontsize=10)
    data = doc.tobytes()
    doc.close()

    lines = extract_lines_with_style(data)
    sections = parse_sections(lines)

    assert sections["introduction"] == "Some intro text here."
    assert sections["important facts"] == "The secret code is XYZ-123."


def test_bold_same_size_heading_detected_without_size_increase():
    """A heading that's bold but the same font size as body text (no size
    bump) should still be detected via the bold-specific ratio threshold."""
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), "Some Novel Heading", fontsize=10, fontname="hebo")
    page.insert_text((72, 90), "Body text under the heading.", fontsize=10)
    page.insert_text((72, 108), "More normal body text to establish the baseline.", fontsize=10)
    data = doc.tobytes()
    doc.close()

    lines = extract_lines_with_style(data)
    sections = parse_sections(lines)

    assert (
        sections["some novel heading"]
        == "Body text under the heading.\nMore normal body text to establish the baseline."
    )


def test_marginal_font_size_difference_does_not_trigger_false_positive():
    """A line only slightly larger than body text (below the ratio threshold)
    and not bold should NOT be treated as a heading."""
    lines: List[StyledLine] = [
        {"text": "Just a slightly bigger sentence, not a heading.", "font_size": 10.5, "bold": False},
        {"text": "Normal body text one.", "font_size": 10.0, "bold": False},
        {"text": "Normal body text two.", "font_size": 10.0, "bold": False},
    ]
    sections = parse_sections(lines)

    assert sections == {}


def test_real_paper_style_unaliased_and_numbered_headings_together():
    """End-to-end: a paper with both numbered-but-unaliased and
    font-styled-but-unaliased headings, mimicking a real paper structure."""
    doc = fitz.open()
    page = doc.new_page()
    y = 72

    def _line(text, fontsize=10, fontname="helv"):
        nonlocal y
        page.insert_text((72, y), text, fontsize=fontsize, fontname=fontname)
        y += fontsize + 8

    _line("Abstract", fontsize=10)
    _line("This paper is about mangoes.", fontsize=10)
    _line("2. Dataset", fontsize=10)
    _line("We collected 1337 samples.", fontsize=10)
    _line("Important Facts", fontsize=14, fontname="hebo")
    _line("The codename is PROJECT-STAR.", fontsize=10)

    data = doc.tobytes()
    doc.close()

    lines = extract_lines_with_style(data)
    sections = parse_sections(lines)

    assert sections["abstract"] == "This paper is about mangoes."
    assert sections["dataset"] == "We collected 1337 samples."
    assert sections["important facts"] == "The codename is PROJECT-STAR."
