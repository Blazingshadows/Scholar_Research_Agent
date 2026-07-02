import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from rag.chunking import chunk_sections


def test_short_section_produces_single_chunk():
    chunks = chunk_sections({"abstract": "This paper studies X."})
    assert len(chunks) == 1
    assert chunks[0]["section"] == "abstract"
    assert chunks[0]["chunk_index"] == 0
    assert chunks[0]["text"] == "This paper studies X."


def test_empty_and_whitespace_sections_skipped():
    chunks = chunk_sections({"abstract": "", "introduction": "   "})
    assert chunks == []


def test_long_section_splits_with_overlap():
    words = [f"word{i}" for i in range(600)]
    text = " ".join(words)
    chunks = chunk_sections({"results": text}, chunk_size=250, overlap=50)

    assert len(chunks) == 3
    assert all(c["section"] == "results" for c in chunks)
    assert [c["chunk_index"] for c in chunks] == [0, 1, 2]

    first_words = chunks[0]["text"].split()
    second_words = chunks[1]["text"].split()
    assert first_words[-50:] == second_words[:50]


def test_multiple_sections_chunk_independently():
    chunks = chunk_sections({"abstract": "short text here", "conclusion": "another short bit"})
    sections = {c["section"] for c in chunks}
    assert sections == {"abstract", "conclusion"}
    assert all(c["chunk_index"] == 0 for c in chunks)


def test_last_chunk_never_empty():
    words = [f"w{i}" for i in range(251)]
    text = " ".join(words)
    chunks = chunk_sections({"body": text}, chunk_size=250, overlap=50)
    assert all(c["text"].strip() for c in chunks)
