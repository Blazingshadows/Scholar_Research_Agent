# Phase 3: Section-aware paper parsing
import re
from typing import Dict, List, Tuple

# Canonical section name -> recognized heading variants (lowercase).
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


def _match_heading(line: str) -> str:
    """Return the canonical section name if `line` looks like a section heading."""
    stripped = line.strip()
    if not stripped or len(stripped) > _MAX_HEADING_LENGTH or stripped.endswith("."):
        return ""
    candidate = _HEADING_NUMBER_RE.sub("", stripped).strip().lower().strip(":")
    return _ALIAS_TO_CANONICAL.get(candidate, "")


def _find_headings(lines: List[str]) -> List[Tuple[int, str]]:
    return [
        (idx, canonical)
        for idx, line in enumerate(lines)
        if (canonical := _match_heading(line))
    ]


def parse_sections(raw_text: str) -> Dict[str, str]:
    """Split raw extracted PDF text into a section-name -> section-text mapping."""
    lines = raw_text.splitlines()
    headings = _find_headings(lines)

    sections: Dict[str, str] = {}
    for i, (line_idx, name) in enumerate(headings):
        start = line_idx + 1
        end = headings[i + 1][0] if i + 1 < len(headings) else len(lines)
        body = "\n".join(lines[start:end]).strip()
        if not body:
            continue
        sections[name] = f"{sections[name]}\n{body}" if name in sections else body

    return sections
