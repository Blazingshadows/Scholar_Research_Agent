import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import memory.chat_session as chat_session
from schemas.chat import ChatMessage


def _reset():
    chat_session._history.clear()


def test_get_history_empty_for_unknown_paper():
    _reset()
    assert chat_session.get_history("unknown_paper") == []


def test_append_message_persists_and_preserves_order():
    _reset()
    chat_session.append_message("paper_1", ChatMessage(role="user", content="Q1"))
    chat_session.append_message("paper_1", ChatMessage(role="assistant", content="A1"))

    history = chat_session.get_history("paper_1")
    assert [m.content for m in history] == ["Q1", "A1"]


def test_history_is_isolated_per_paper():
    _reset()
    chat_session.append_message("paper_1", ChatMessage(role="user", content="Q1"))
    chat_session.append_message("paper_2", ChatMessage(role="user", content="Q2"))

    assert [m.content for m in chat_session.get_history("paper_1")] == ["Q1"]
    assert [m.content for m in chat_session.get_history("paper_2")] == ["Q2"]
