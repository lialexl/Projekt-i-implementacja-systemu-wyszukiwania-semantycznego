from functools import lru_cache

import numpy as np

from . import config


@lru_cache(maxsize=1)
def pobierz_model():
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(config.MODEL_EMBEDDINGOWY)


def koduj(teksty: list[str], rozmiar_paczki: int = 32) -> np.ndarray:
    return pobierz_model().encode(
        teksty,
        batch_size=rozmiar_paczki,
        normalize_embeddings=True,
        show_progress_bar=False,
    )


def koduj_zapytanie(zapytanie: str) -> np.ndarray:
    return koduj([config.PREFIKS_ZAPYTANIA + zapytanie])[0]
