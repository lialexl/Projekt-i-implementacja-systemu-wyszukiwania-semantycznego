import argparse
import sys
from collections import Counter
from pathlib import Path

from app import config
from app.db import nowe_polaczenie
from app.metadata import klucz_pliku, nfc, sciezka_taksonomii, wczytaj_metadane
from scripts.build_taxonomy import wczytaj_synonimy


def main():
    parser = argparse.ArgumentParser(description="Buduje ontologię (taksonomię) z pliku metadata.csv i przypisuje do niej dokumenty.")
    parser.add_argument("--metadane", default=None, help="ścieżka do metadata.csv")
    parser.add_argument("--od-nowa", action="store_true", help="wyczyść ontologię przed budową")
    parser.add_argument("--bez-synonimow", action="store_true")
    argumenty = parser.parse_args()

    sciezka_meta = (
        Path(argumenty.metadane) if argumenty.metadane else config.KATALOG_ARTYKULOW / "metadata.csv"
    )
    if not sciezka_meta.exists():
        sys.exit(f"Nie znaleziono pliku {sciezka_meta} (użyj --metadane).")
    metadane = wczytaj_metadane(sciezka_meta)

    conn = nowe_polaczenie()
    dokumenty = {
        klucz_pliku(d["nazwa_pliku"]): d
        for d in conn.execute("SELECT id, nazwa_pliku, tytul FROM dokumenty").fetchall()
    }
    if not dokumenty:
        sys.exit("Baza nie zawiera dokumentów. Najpierw uruchom: python -m scripts.ingest")

    konflikty: set[str] = set()
    brak_dokumentu: list[str] = []
    przypisano = 0

    def zapewnij(nazwa: str, rodzic_id, ranga=None) -> int:
        wiersz = conn.execute(
            "SELECT id, rodzic_id FROM taksony WHERE lower(nazwa) = lower(%s)", (nazwa,)
        ).fetchone()
        if wiersz:
            if rodzic_id is not None and wiersz["rodzic_id"] != rodzic_id:
                konflikty.add(nazwa)
            return wiersz["id"]
        return conn.execute(
            "INSERT INTO taksony (nazwa, ranga, rodzic_id) VALUES (%s, %s, %s) RETURNING id",
            (nazwa, ranga, rodzic_id),
        ).fetchone()["id"]

    with conn.transaction():
        if argumenty.od_nowa:
            conn.execute("TRUNCATE taksony RESTART IDENTITY CASCADE")
            print("Wyczyszczono ontologię.")
        korzen = zapewnij("Zwierzęta", None, "królestwo")

        for klucz, wpis in metadane.items():
            dokument = dokumenty.get(klucz)
            if dokument is None:
                brak_dokumentu.append(wpis["file"])
                continue
            sciezka = sciezka_taksonomii(wpis)
            if not sciezka:
                print(f"UWAGA: brak ścieżki taksonomii dla „{wpis.get('title')}”")
                continue
            rodzic = korzen
            for element in sciezka:
                rodzic = zapewnij(element, rodzic)
            tytul = nfc(wpis.get("title") or dokument["tytul"])
            if tytul.lower() == sciezka[-1].lower():
                takson = rodzic
            else:
                takson = zapewnij(tytul, rodzic, "artykuł")
            conn.execute(
                "INSERT INTO dokumenty_taksony (dokument_id, takson_id) VALUES (%s, %s) "
                "ON CONFLICT DO NOTHING",
                (dokument["id"], takson),
            )
            przypisano += 1

        if not argumenty.bez_synonimow:
            wczytaj_synonimy(conn, cicho=True)

    pojecia = conn.execute("SELECT count(*) AS n FROM taksony").fetchone()["n"]
    print(f"\nPojęć w ontologii: {pojecia}. Przypisane dokumenty: {przypisano} z {len(dokumenty)}.")
    kategorie = Counter(w.get("category", "?") for w in metadane.values())
    print("Kategorie:", ", ".join(f"{k} ({n})" for k, n in kategorie.most_common()))
    if brak_dokumentu:
        print(f"UWAGA: {len(brak_dokumentu)} wpisów bez dokumentu w bazie, np.: {brak_dokumentu[:3]}")
    if konflikty:
        print(
            f"UWAGA: {len(konflikty)} pojęć występuje w kilku gałęziach (zostaje pierwsza), np.: "
            f"{sorted(konflikty)[:5]}"
        )
    print("\nJeśli API już działa, wywołaj POST /ontologia/odswiez lub zrestartuj serwer.")


if __name__ == "__main__":
    main()
