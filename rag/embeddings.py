from functools import lru_cache
from typing import List

from sentence_transformers import SentenceTransformer

import config


@lru_cache(maxsize=1)
def _get_model():
    return SentenceTransformer(config.EMBEDDING_MODEL)


def embed_texts(texts: List[str]) -> List[List[float]]:
    if not texts:
        return []
    model = _get_model()
    return [vector.tolist() for vector in model.encode(list(texts))]


def embed_text(text: str) -> List[float]:
    return embed_texts([text])[0]
