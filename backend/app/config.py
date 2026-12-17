import os
from pathlib import Path

KATALOG_PROJEKTU = Path(__file__).resolve().parents[2]

DATABASE_URL = os.getenv(
    "DATABASE_URL", "postgresql://projekt:projekt@localhost:5432/zwierzeta"
)

MODEL_EMBEDDINGOWY = os.getenv(
    "MODEL_EMBEDDINGOWY", "sdadas/st-polish-paraphrase-from-mpnet"
)
WYMIAR_WEKTORA = 768

PREFIKS_ZAPYTANIA = os.getenv("PREFIKS_ZAPYTANIA", "")
PREFIKS_DOKUMENTU = os.getenv("PREFIKS_DOKUMENTU", "")

KATALOG_ARTYKULOW = Path(
    os.getenv("KATALOG_ARTYKULOW", KATALOG_PROJEKTU / "data" / "articles")
)
KATALOG_TAKSONOMII = KATALOG_PROJEKTU / "data" / "taxonomy"
KATALOG_EWALUACJI = KATALOG_PROJEKTU / "data" / "eval"

ROZMIAR_FRAGMENTU = 200
NAKLADKA = 40

DOMYSLNY_LIMIT = 10
