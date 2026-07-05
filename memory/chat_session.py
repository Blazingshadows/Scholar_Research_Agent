"""In-memory chat history per paper, keyed by paper_id.

Ephemeral UX-continuity data, not an analysis artifact worth cross-session
persistence - deliberately not a third Chroma collection alongside
report_cache.py and long_term_memory.py, each of which is single-purpose.
Lost on process restart, matching Streamlit's own session-lifecycle today.
"""

from typing import Dict, List

from schemas.chat import ChatMessage

_history: Dict[str, List[ChatMessage]] = {}


def get_history(paper_id: str) -> List[ChatMessage]:
    return _history.get(paper_id, [])


def append_message(paper_id: str, message: ChatMessage) -> None:
    _history.setdefault(paper_id, []).append(message)
