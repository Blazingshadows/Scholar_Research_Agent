import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent.parent))

import rag.embeddings as embeddings_module


class _FakeModel:
    def encode(self, texts):
        return np.array([[float(len(t))] for t in texts])


def test_embed_texts_returns_vectors(monkeypatch):
    embeddings_module._get_model.cache_clear()
    monkeypatch.setattr(embeddings_module, "SentenceTransformer", lambda name: _FakeModel())

    vectors = embeddings_module.embed_texts(["ab", "abcd"])

    assert vectors == [[2.0], [4.0]]


def test_embed_texts_empty_list_returns_empty():
    assert embeddings_module.embed_texts([]) == []


def test_embed_text_single_string(monkeypatch):
    embeddings_module._get_model.cache_clear()
    monkeypatch.setattr(embeddings_module, "SentenceTransformer", lambda name: _FakeModel())

    assert embeddings_module.embed_text("abc") == [3.0]


def test_model_constructed_once_and_reused(monkeypatch):
    embeddings_module._get_model.cache_clear()
    construction_calls = []

    def fake_ctor(name):
        construction_calls.append(name)
        return _FakeModel()

    monkeypatch.setattr(embeddings_module, "SentenceTransformer", fake_ctor)

    embeddings_module.embed_texts(["a"])
    embeddings_module.embed_texts(["b", "c"])

    assert len(construction_calls) == 1
