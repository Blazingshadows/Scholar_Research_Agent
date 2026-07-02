from typing import Dict, List

CHUNK_SIZE_WORDS = 250
CHUNK_OVERLAP_WORDS = 50


def chunk_sections(
    sections: Dict[str, str],
    chunk_size: int = CHUNK_SIZE_WORDS,
    overlap: int = CHUNK_OVERLAP_WORDS,
) -> List[dict]:
    """Split each section's text into overlapping word-based chunks.

    Returns a list of {"text": str, "section": str, "chunk_index": int}.
    """
    step = max(chunk_size - overlap, 1)
    chunks: List[dict] = []

    for section, text in sections.items():
        if not text or not text.strip():
            continue

        words = text.split()
        chunk_index = 0
        start = 0
        while start < len(words):
            chunk_words = words[start : start + chunk_size]
            chunks.append({"text": " ".join(chunk_words), "section": section, "chunk_index": chunk_index})
            chunk_index += 1
            if start + chunk_size >= len(words):
                break
            start += step

    return chunks
