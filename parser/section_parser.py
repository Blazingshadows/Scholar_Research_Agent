# Phase 3: Section-aware paper parsing
import re
from typing import Dict, List, Tuple

import config
from parser.pdf_loader import StyledLine

# Canonical section name -> recognized heading variants (lowercase). This is
# only used to keep well-known headings tidy/consistent (e.g. "Method" and
# "Approach" both collapse to "methodology") - it's deliberately NOT
# exhaustive. Any heading that doesn't match gets its own section keyed by
# its own text instead of being silently absorbed into the previous section.
SECTION_ALIASES: Dict[str, List[str]] = {
    "abstract": ["abstract"],
    "introduction": ["introduction"],
    "related_work": ["related work", "background", "literature review"],
    "methodology": [
        "methodology",
        "method",
        "methods",
        "approach",
        "materials and methods",
        "experimental setup",
        "system design",
    ],
    "results": ["results", "experiments", "experimental results", "evaluation"],
    "discussion": ["discussion"],
    "limitations": ["limitations", "limitations and future work", "threats to validity"],
    "conclusion": ["conclusion", "conclusions", "concluding remarks"],
    "references": ["references", "bibliography"],
    "acknowledgments": ["acknowledgments", "acknowledgements"],
}

_ALIAS_TO_CANONICAL: Dict[str, str] = {
    alias: canonical
    for canonical, aliases in SECTION_ALIASES.items()
    for alias in aliases
}

_HEADING_NUMBER_RE = re.compile(
    r"^\s*(?:\d+(?:\.\d+)*|[IVX]+)(?=[\.\)\s]|$)[\.\)]?\s*"
)
_MAX_HEADING_LENGTH = 60


def _looks_like_heading_shape(text: str) -> bool:
    """Basic sanity checks shared by every heading-detection path."""
    stripped = text.strip()
    return bool(stripped) and len(stripped) <= _MAX_HEADING_LENGTH and not stripped.endswith(".")


def _strip_numbering(text: str) -> str:
    return _HEADING_NUMBER_RE.sub("", text.strip()).strip()


def _is_numbered(text: str) -> bool:
    return bool(_HEADING_NUMBER_RE.match(text.strip()))


def _compute_body_baseline_size(lines: List[StyledLine]) -> float:
    """The font size covering the most characters - i.e. the body-text size."""
    if not lines:
        return 0.0
    size_char_counts: Dict[float, int] = {}
    for line in lines:
        size_char_counts[line["font_size"]] = size_char_counts.get(line["font_size"], 0) + len(line["text"])
    return max(size_char_counts, key=size_char_counts.get)


def _looks_like_heading_by_style(line: StyledLine, baseline_size: float) -> bool:
    if baseline_size <= 0:
        return False
    size_ratio = line["font_size"] / baseline_size
    if size_ratio >= config.HEADING_MIN_SIZE_RATIO:
        return True
    return bool(line["bold"]) and size_ratio >= config.BOLD_HEADING_MIN_SIZE_RATIO


def _resolve_heading(line: StyledLine, baseline_size: float) -> str:
    """Return the section name for this line if it's a heading, else ""."""
    text = line["text"]
    if not _looks_like_heading_shape(text):
        return ""

    candidate = _strip_numbering(text).lower().strip(":")
    canonical = _ALIAS_TO_CANONICAL.get(candidate, "")
    if canonical:
        return canonical

    if _is_numbered(text):
        # Numbered but not a known alias - it's still clearly a heading
        # (the numbering is a strong signal on its own), just use its own text.
        return candidate

    if _looks_like_heading_by_style(line, baseline_size):
        return candidate

    return ""


def parse_sections(lines: List[StyledLine]) -> Dict[str, str]:
    """Split extracted PDF lines (with font-size/bold info) into a section-name -> text mapping.

    A line is a heading if it's numbered, matches a known alias, or is
    visually distinct from the document's own body-text baseline (larger
    font size and/or bold) - so novel heading wording/styles get their own
    correctly-labeled section instead of silently merging into whichever
    section happened to precede them.
    """
    baseline_size = _compute_body_baseline_size(lines)

    headings: List[Tuple[int, str]] = [
        (idx, name)
        for idx, line in enumerate(lines)
        if (name := _resolve_heading(line, baseline_size))
    ]

    sections: Dict[str, str] = {}
    for i, (line_idx, name) in enumerate(headings):
        start = line_idx + 1
        end = headings[i + 1][0] if i + 1 < len(headings) else len(lines)
        body = "\n".join(lines[j]["text"] for j in range(start, end)).strip()
        if not body:
            continue
        sections[name] = f"{sections[name]}\n{body}" if name in sections else body

    return sections
