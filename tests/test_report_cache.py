import sys
from pathlib import Path

import chromadb

sys.path.insert(0, str(Path(__file__).parent.parent))

import memory.report_cache as report_cache
from schemas.working_memory import WorkingMemory


def _use_ephemeral_client(monkeypatch):
    client = chromadb.EphemeralClient(settings=chromadb.config.Settings(allow_reset=True))
    client.reset()
    monkeypatch.setattr(report_cache, "_get_client", lambda: client)
    return client


def test_returns_none_when_not_cached(monkeypatch):
    _use_ephemeral_client(monkeypatch)
    assert report_cache.get_cached_result("paper_1") is None


def test_stores_and_retrieves_full_working_memory(monkeypatch):
    _use_ephemeral_client(monkeypatch)
    wm = WorkingMemory(
        paper_metadata={"paper_id": "paper_1", "title": "Test"},
        sections={"abstract": "text"},
        final_report="## Executive Summary\n\ntext",
    )

    report_cache.store_result("paper_1", wm)
    cached = report_cache.get_cached_result("paper_1")

    assert cached is not None
    assert cached.paper_metadata == wm.paper_metadata
    assert cached.sections == wm.sections
    assert cached.final_report == wm.final_report


def test_restoring_same_paper_id_overwrites(monkeypatch):
    _use_ephemeral_client(monkeypatch)
    report_cache.store_result("paper_1", WorkingMemory(final_report="v1"))
    report_cache.store_result("paper_1", WorkingMemory(final_report="v2"))

    cached = report_cache.get_cached_result("paper_1")
    assert cached.final_report == "v2"


def test_different_paper_ids_isolated(monkeypatch):
    _use_ephemeral_client(monkeypatch)
    report_cache.store_result("paper_1", WorkingMemory(final_report="one"))
    report_cache.store_result("paper_2", WorkingMemory(final_report="two"))

    assert report_cache.get_cached_result("paper_1").final_report == "one"
    assert report_cache.get_cached_result("paper_2").final_report == "two"
    assert report_cache.get_cached_result("paper_3") is None
