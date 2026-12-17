from pathlib import Path

from . import config
from .embeddings import koduj
from .text_utils import (
    adres_wikipedii,
    oczysc_tekst,
    podziel_na_fragmenty,
    tytul_z_pliku,
    wczytaj_tekst,
)


def czy_istnieje(conn, nazwa_pliku: str) -> bool:
    wiersz = conn.execute(
        "SELECT 1 FROM dokumenty WHERE nazwa_pliku = %s", (nazwa_pliku,)
    ).fetchone()
    return wiersz is not None


def taguj_po_tytule(conn, dokument_id: int, tytul: str) -> bool:
    wiersz = conn.execute(
        """
        SELECT id FROM taksony WHERE lower(nazwa) = lower(%(t)s)
        UNION
        SELECT takson_id FROM synonimy_taksonow WHERE lower(synonim) = lower(%(t)s)
        LIMIT 1
        """,
        {"t": tytul},
    ).fetchone()
    if wiersz is None:
        return False
    conn.execute(
        "INSERT INTO dokumenty_taksony (dokument_id, takson_id) VALUES (%s, %s) "
        "ON CONFLICT DO NOTHING",
        (dokument_id, wiersz["id"]),
    )
    return True


def przetworz_plik(conn, sciezka: Path, nazwa_pliku: str | None = None) -> dict | None:
    nazwa_pliku = nazwa_pliku or sciezka.name
    if czy_istnieje(conn, nazwa_pliku):
        return None

    tekst = oczysc_tekst(wczytaj_tekst(sciezka))
    if len(tekst) < 50:
        raise ValueError("Plik zawiera zbyt mało tekstu.")

    tytul = tytul_z_pliku(nazwa_pliku)
    fragmenty = podziel_na_fragmenty(tekst, config.ROZMIAR_FRAGMENTU, config.NAKLADKA)
    wektory = koduj([config.PREFIKS_DOKUMENTU + f for f in fragmenty])

    with conn.transaction():
        dokument_id = conn.execute(
            """
            INSERT INTO dokumenty (tytul, nazwa_pliku, typ_pliku, tresc, adres_zrodla)
            VALUES (%s, %s, %s, %s, %s) RETURNING id
            """,
            (
                tytul,
                nazwa_pliku,
                sciezka.suffix.lower().lstrip("."),
                tekst,
                adres_wikipedii(tytul),
            ),
        ).fetchone()["id"]
        with conn.cursor() as kursor:
            kursor.executemany(
                "INSERT INTO fragmenty (dokument_id, numer, tekst, wektor) "
                "VALUES (%s, %s, %s, %s)",
                [
                    (dokument_id, numer, fragment, wektor)
                    for numer, (fragment, wektor) in enumerate(zip(fragmenty, wektory))
                ],
            )
        przypisano = taguj_po_tytule(conn, dokument_id, tytul)

    return {
        "id": dokument_id,
        "tytul": tytul,
        "liczba_fragmentow": len(fragmenty),
        "przypisano_do_ontologii": przypisano,
    }
