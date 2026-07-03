import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))

from memory.working_memory import WorkingMemoryStore
from schemas.claim import Claim
from schemas.enums import ClaimType


def test_get_before_create_raises():
    store = WorkingMemoryStore()
    with pytest.raises(RuntimeError):
        store.get()


def test_create_with_defaults():
    store = WorkingMemoryStore()
    wm = store.create()

    assert wm.paper_metadata == {}
    assert wm.sections == {}
    assert wm.claims == []


def test_create_with_initial_data():
    store = WorkingMemoryStore()
    wm = store.create(paper_metadata={"title": "Test Paper"}, sections={"abstract": "..."})

    assert wm.paper_metadata == {"title": "Test Paper"}
    assert wm.sections == {"abstract": "..."}


def test_get_returns_same_instance_as_create():
    store = WorkingMemoryStore()
    created = store.create()
    assert store.get() is created


def test_mutations_persist_across_get_calls():
    store = WorkingMemoryStore()
    store.create()
    claim = Claim(id="c1", text="x", section="results", claim_type=ClaimType.PERFORMANCE)
    store.get().claims.append(claim)

    assert store.get().claims == [claim]


def test_destroy_clears_state():
    store = WorkingMemoryStore()
    store.create()
    store.destroy()

    with pytest.raises(RuntimeError):
        store.get()


def test_create_after_destroy_starts_fresh():
    store = WorkingMemoryStore()
    store.create(paper_metadata={"title": "A"})
    store.destroy()
    wm = store.create(paper_metadata={"title": "B"})

    assert wm.paper_metadata == {"title": "B"}
