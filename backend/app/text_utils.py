import re
from pathlib import Path
from urllib.parse import quote

OBSLUGIWANE = {".txt", ".docx", ".pdf"}


def wczytaj_tekst(sciezka: Path) -> str:
    rozszerzenie = sciezka.suffix.lower()
    if rozszerzenie == ".txt":
        for kodowanie in ("utf-8-sig", "utf-8", "cp1250"):
            try:
                return sciezka.read_text(encoding=kodowanie)
            except UnicodeDecodeError:
                continue
        return sciezka.read_text(encoding="utf-8", errors="ignore")
    if rozszerzenie == ".docx":
        from docx import Document

        return "\n".join(akapit.text for akapit in Document(str(sciezka)).paragraphs)
    if rozszerzenie == ".pdf":
        import pdfplumber

        with pdfplumber.open(str(sciezka)) as pdf:
            return "\n".join((strona.extract_text() or "") for strona in pdf.pages)
    raise ValueError(f"Nieobsługiwany format pliku: {rozszerzenie}")


_SEKCJE_KONCOWE = r"(?:Zobacz też|Przypisy|Linki zewnętrzne|Bibliografia|Uwagi)"


def oczysc_tekst(tekst: str) -> str:
    tekst = tekst.replace("\xa0", " ")
    tekst = re.sub(r"\[\d+\]", " ", tekst)
    tekst = re.sub(r"\[(?:edytuj|potrzebny przypis)[^\]]*\]", " ", tekst, flags=re.I)
    tekst = re.split(
        rf"\n[ \t]*=*[ \t]*{_SEKCJE_KONCOWE}[ \t]*=*[ \t]*\n", tekst, maxsplit=1
    )[0]
    tekst = re.sub(r"[ \t]+", " ", tekst)
    tekst = re.sub(r"\n{3,}", "\n\n", tekst)
    return tekst.strip()


def podziel_na_fragmenty(tekst: str, rozmiar: int = 200, nakladka: int = 40) -> list[str]:
    slowa = tekst.split()
    if not slowa:
        return []
    krok = max(rozmiar - nakladka, 1)
    fragmenty = []
    for poczatek in range(0, len(slowa), krok):
        fragmenty.append(" ".join(slowa[poczatek : poczatek + rozmiar]))
        if poczatek + rozmiar >= len(slowa):
            break
    return fragmenty


def tytul_z_pliku(nazwa_pliku: str) -> str:
    return Path(nazwa_pliku).stem.replace("_", " ").strip()


def adres_wikipedii(tytul: str) -> str:
    return "https://pl.wikipedia.org/wiki/" + quote(tytul.replace(" ", "_"))
