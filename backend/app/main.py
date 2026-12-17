import logging
import shutil
import tempfile
import time
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, File, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from .db import pobierz_pule, polaczenie, zamknij_pule
from .embeddings import koduj_zapytanie, pobierz_model
from .ingestion import przetworz_plik
from .schemas import OdpowiedzMetody, OdpowiedzPorownania
from .services import ontologia, semantyczna, tradycyjna
from .text_utils import OBSLUGIWANE

logger = logging.getLogger("zwierzeta")

METODY = {
    "tradycyjna": ("Wyszukiwanie tradycyjne", tradycyjna.szukaj),
    "semantyczna": ("Wyszukiwanie semantyczne", semantyczna.szukaj),
    "ontologia": ("Wyszukiwanie semantyczne z ontologią", ontologia.szukaj),
}
NazwaMetody = Literal["tradycyjna", "semantyczna", "ontologia"]


@asynccontextmanager
async def lifespan(app: FastAPI):
    pobierz_pule()
    pobierz_model()
    try:
        with polaczenie() as conn:
            ontologia.pobierz_stan(conn)
    except Exception as blad:
        logger.warning("Nie udało się wczytać ontologii: %s", blad)
    yield
    zamknij_pule()


app = FastAPI(title="Porównanie metod wyszukiwania – zwierzęta", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


def zakoduj(zapytanie: str):
    start = time.perf_counter()
    wektor = koduj_zapytanie(zapytanie)
    return wektor, (time.perf_counter() - start) * 1000


def uruchom_metode(conn, klucz, zapytanie, limit, wektor, czas_kodowania) -> OdpowiedzMetody:
    nazwa, funkcja = METODY[klucz]
    start = time.perf_counter()
    wyniki, info = funkcja(conn, zapytanie, limit, wektor)
    czas = (time.perf_counter() - start) * 1000
    if klucz != "tradycyjna":
        czas += czas_kodowania
    return OdpowiedzMetody(
        metoda=klucz, nazwa=nazwa, czas_ms=round(czas, 1), wyniki=wyniki, info=info
    )


def oczysc_zapytanie(q: str) -> str:
    q = q.strip()
    if not q:
        raise HTTPException(status_code=400, detail="Wpisz zapytanie.")
    return q


@app.get("/zdrowie")
def zdrowie():
    return {"status": "ok"}


@app.get("/szukaj", response_model=OdpowiedzMetody)
def szukaj(
    q: str = Query(..., max_length=200),
    metoda: NazwaMetody = "tradycyjna",
    limit: int = Query(10, ge=1, le=50),
):
    q = oczysc_zapytanie(q)
    wektor, czas_kodowania = (None, 0.0) if metoda == "tradycyjna" else zakoduj(q)
    with polaczenie() as conn:
        return uruchom_metode(conn, metoda, q, limit, wektor, czas_kodowania)


@app.get("/porownaj", response_model=OdpowiedzPorownania)
def porownaj(q: str = Query(..., max_length=200), limit: int = Query(10, ge=1, le=50)):
    q = oczysc_zapytanie(q)
    wektor, czas_kodowania = zakoduj(q)
    with polaczenie() as conn:
        metody = [
            uruchom_metode(conn, klucz, q, limit, wektor, czas_kodowania)
            for klucz in METODY
        ]
    return OdpowiedzPorownania(zapytanie=q, metody=metody)


@app.get("/dokumenty")
def lista_dokumentow(
    szukaj: str = Query("", max_length=200),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
):
    wzorzec = f"%{szukaj.strip()}%"
    with polaczenie() as conn:
        lacznie = conn.execute(
            "SELECT count(*) AS n FROM dokumenty WHERE tytul ILIKE %s", (wzorzec,)
        ).fetchone()["n"]
        wiersze = conn.execute(
            """
            SELECT d.id, d.tytul, d.nazwa_pliku, d.typ_pliku, d.adres_zrodla,
                   (SELECT string_agg(t.nazwa, ', ' ORDER BY t.nazwa)
                      FROM dokumenty_taksony dt JOIN taksony t ON t.id = dt.takson_id
                     WHERE dt.dokument_id = d.id) AS pojecia
            FROM dokumenty d
            WHERE d.tytul ILIKE %s
            ORDER BY d.tytul
            LIMIT %s OFFSET %s
            """,
            (wzorzec, limit, offset),
        ).fetchall()
    return {"lacznie": lacznie, "dokumenty": wiersze}


@app.get("/dokumenty/{dokument_id}")
def pobierz_dokument(dokument_id: int):
    with polaczenie() as conn:
        wiersz = conn.execute(
            "SELECT id, tytul, nazwa_pliku, typ_pliku, adres_zrodla, tresc "
            "FROM dokumenty WHERE id = %s",
            (dokument_id,),
        ).fetchone()
    if wiersz is None:
        raise HTTPException(status_code=404, detail="Nie znaleziono dokumentu.")
    return wiersz


@app.post("/dokumenty")
def dodaj_dokument(plik: UploadFile = File(...)):
    nazwa = Path(plik.filename or "").name
    if Path(nazwa).suffix.lower() not in OBSLUGIWANE:
        raise HTTPException(status_code=400, detail="Obsługiwane formaty: TXT, DOCX, PDF.")
    with tempfile.TemporaryDirectory() as katalog:
        sciezka = Path(katalog) / nazwa
        with open(sciezka, "wb") as wyjscie:
            shutil.copyfileobj(plik.file, wyjscie)
        try:
            with polaczenie() as conn:
                wynik = przetworz_plik(conn, sciezka, nazwa)
        except ValueError as blad:
            raise HTTPException(status_code=400, detail=str(blad))
        except Exception:
            logger.exception("Błąd przetwarzania pliku %s", nazwa)
            raise HTTPException(status_code=400, detail="Nie udało się odczytać pliku.")
    if wynik is None:
        raise HTTPException(status_code=409, detail="Dokument o takiej nazwie pliku już istnieje.")
    return wynik


@app.get("/ontologia")
def pobierz_ontologie():
    with polaczenie() as conn:
        return ontologia.drzewo(conn)


@app.post("/ontologia/odswiez")
def odswiez_ontologie():
    with polaczenie() as conn:
        stan = ontologia.odswiez(conn)
    return {"liczba_pojec": len(stan.taksony)}
