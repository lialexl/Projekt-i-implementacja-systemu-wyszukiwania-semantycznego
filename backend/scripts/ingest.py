import argparse
import sys

from app import config
from app.db import nowe_polaczenie
from app.embeddings import pobierz_model
from app.ingestion import przetworz_plik
from app.text_utils import OBSLUGIWANE


def main():
    parser = argparse.ArgumentParser(description="Wczytuje artykuły (TXT, DOCX, PDF) do bazy: tekst, fragmenty i wektory.")
    parser.add_argument("--katalog", default=str(config.KATALOG_ARTYKULOW))
    argumenty = parser.parse_args()

    from pathlib import Path

    katalog = Path(argumenty.katalog)
    if not katalog.is_dir():
        sys.exit(f"Nie znaleziono katalogu: {katalog}")
    pliki = sorted(
        p for p in katalog.rglob("*") if p.is_file() and p.suffix.lower() in OBSLUGIWANE
    )
    if not pliki:
        sys.exit(f"W katalogu {katalog} nie ma plików TXT, DOCX ani PDF.")

    print(f"Znaleziono plików: {len(pliki)}. Ładowanie modelu {config.MODEL_EMBEDDINGOWY}…")
    pobierz_model()
    conn = nowe_polaczenie()

    nowe = pominiete = bledy = 0
    for numer, sciezka in enumerate(pliki, start=1):
        nazwa = str(sciezka.relative_to(katalog))
        try:
            wynik = przetworz_plik(conn, sciezka, nazwa)
        except Exception as blad:
            bledy += 1
            print(f"[{numer}/{len(pliki)}] BŁĄD {nazwa}: {blad}")
            continue
        if wynik is None:
            pominiete += 1
            print(f"[{numer}/{len(pliki)}] pominięto (już w bazie): {nazwa}")
        else:
            nowe += 1
            print(f"[{numer}/{len(pliki)}] {nazwa}: {wynik['liczba_fragmentow']} fragmentów")

    dokumenty = conn.execute("SELECT count(*) AS n FROM dokumenty").fetchone()["n"]
    fragmenty = conn.execute("SELECT count(*) AS n FROM fragmenty").fetchone()["n"]
    print(f"\nGotowe. Nowe: {nowe}, pominięte: {pominiete}, błędy: {bledy}.")
    print(f"W bazie: {dokumenty} dokumentów, {fragmenty} fragmentów.")


if __name__ == "__main__":
    main()
