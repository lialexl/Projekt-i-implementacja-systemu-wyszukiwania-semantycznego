import csv
import re
import unicodedata
from pathlib import Path


def nfc(tekst: str) -> str:
    return unicodedata.normalize("NFC", tekst).strip()


def klucz_pliku(nazwa: str) -> str:
    ostatni = re.split(r"[\\/]", nazwa)[-1]
    return nfc(ostatni).lower()


def wczytaj_metadane(sciezka: Path) -> dict[str, dict]:
    with open(sciezka, encoding="utf-8-sig", newline="") as plik:
        wiersze = list(csv.DictReader(plik))
    wynik = {}
    for wiersz in wiersze:
        w = {nfc(k or ""): nfc(v or "") for k, v in wiersz.items()}
        if w.get("file"):
            wynik[klucz_pliku(w["file"])] = w
    return wynik


def sciezka_taksonomii(wiersz: dict) -> list[str]:
    sciezka = [nfc(e) for e in wiersz.get("taxonomy_path", "").split(">") if e.strip()]
    if not sciezka and wiersz.get("category"):
        sciezka = [nfc(wiersz["category"])]
    return sciezka
