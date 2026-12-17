import argparse
import csv

from app import config
from app.db import nowe_polaczenie
from app.ingestion import taguj_po_tytule


def wczytaj_csv(nazwa: str) -> list[dict]:
    sciezka = config.KATALOG_TAKSONOMII / nazwa
    if not sciezka.exists():
        print(f"(brak pliku {nazwa} – pomijam)")
        return []
    with open(sciezka, encoding="utf-8-sig", newline="") as plik:
        return [
            {k.strip(): (v or "").strip() for k, v in wiersz.items()}
            for wiersz in csv.DictReader(plik)
        ]


def id_pojecia(conn, nazwa: str):
    wiersz = conn.execute(
        "SELECT id FROM taksony WHERE lower(nazwa) = lower(%s)", (nazwa,)
    ).fetchone()
    return wiersz["id"] if wiersz else None


def wczytaj_taksony(conn):
    wiersze = wczytaj_csv("taksony.csv")
    for w in wiersze:
        conn.execute(
            "INSERT INTO taksony (nazwa, ranga) VALUES (%s, %s) "
            "ON CONFLICT (nazwa) DO UPDATE SET ranga = EXCLUDED.ranga",
            (w["nazwa"], w.get("ranga") or None),
        )
    for w in wiersze:
        if not w.get("rodzic"):
            continue
        rodzic = id_pojecia(conn, w["rodzic"])
        if rodzic is None:
            print(f"UWAGA: nie znaleziono rodzica „{w['rodzic']}” dla „{w['nazwa']}”")
            continue
        conn.execute(
            "UPDATE taksony SET rodzic_id = %s WHERE nazwa = %s", (rodzic, w["nazwa"])
        )
    print(f"Pojęcia: {len(wiersze)}")


def wczytaj_synonimy(conn, cicho=False):
    wiersze = wczytaj_csv("synonimy.csv")
    for w in wiersze:
        takson = id_pojecia(conn, w["takson"])
        if takson is None:
            if not cicho:
                print(f"UWAGA: synonim „{w['synonim']}” – nie znaleziono pojęcia „{w['takson']}”")
            continue
        conn.execute(
            "INSERT INTO synonimy_taksonow (takson_id, synonim) VALUES (%s, %s) "
            "ON CONFLICT DO NOTHING",
            (takson, w["synonim"]),
        )
    print(f"Synonimy: {len(wiersze)}")


def przypisz_dokumenty(conn):
    wiersze = wczytaj_csv("przypisania.csv")
    przypisano = 0
    for w in wiersze:
        if not w.get("tytul") or not w.get("grupa"):
            continue
        dokument = conn.execute(
            "SELECT id FROM dokumenty WHERE lower(tytul) = lower(%s)", (w["tytul"],)
        ).fetchone()
        if dokument is None:
            print(f"UWAGA: nie znaleziono dokumentu „{w['tytul']}”")
            continue
        grupa = id_pojecia(conn, w["grupa"])
        if grupa is None:
            print(f"UWAGA: nie znaleziono grupy „{w['grupa']}” (dokument „{w['tytul']}”)")
            continue
        lisc = id_pojecia(conn, w["tytul"])
        if lisc is None:
            lisc = conn.execute(
                "INSERT INTO taksony (nazwa, ranga, rodzic_id) VALUES (%s, 'takson', %s) RETURNING id",
                (w["tytul"], grupa),
            ).fetchone()["id"]
        conn.execute(
            "INSERT INTO dokumenty_taksony (dokument_id, takson_id) VALUES (%s, %s) "
            "ON CONFLICT DO NOTHING",
            (dokument["id"], lisc),
        )
        przypisano += 1
    print(f"Przypisania z pliku: {przypisano}")


def automatyczne_tagowanie(conn):
    bez_pojec = conn.execute(
        "SELECT id, tytul FROM dokumenty d "
        "WHERE NOT EXISTS (SELECT 1 FROM dokumenty_taksony dt WHERE dt.dokument_id = d.id)"
    ).fetchall()
    dodane = sum(taguj_po_tytule(conn, d["id"], d["tytul"]) for d in bez_pojec)
    print(f"Przypisane automatycznie po tytule: {dodane}")


def raport(conn, eksportuj: bool):
    brakujace = conn.execute(
        "SELECT tytul FROM dokumenty d "
        "WHERE NOT EXISTS (SELECT 1 FROM dokumenty_taksony dt WHERE dt.dokument_id = d.id) "
        "ORDER BY tytul"
    ).fetchall()
    razem = conn.execute("SELECT count(*) AS n FROM dokumenty").fetchone()["n"]
    print(f"\nDokumenty bez przypisania do ontologii: {len(brakujace)} z {razem}")
    if eksportuj:
        sciezka = config.KATALOG_TAKSONOMII / "przypisania_brakujace.csv"
        with open(sciezka, "w", encoding="utf-8", newline="") as plik:
            zapis = csv.writer(plik)
            zapis.writerow(["tytul", "grupa"])
            for w in brakujace:
                zapis.writerow([w["tytul"], ""])
        print(
            f"Zapisano listę w {sciezka}\n"
            "Uzupełnij kolumnę „grupa”, skopiuj wiersze do przypisania.csv i uruchom skrypt ponownie."
        )
    else:
        for w in brakujace[:15]:
            print("  -", w["tytul"])
        if len(brakujace) > 15:
            print(f"  … i {len(brakujace) - 15} kolejnych (użyj --eksportuj-brakujace)")


def main():
    parser = argparse.ArgumentParser(description="Wczytuje ontologię (taksonomię) z plików CSV i przypisuje do niej dokumenty.")
    parser.add_argument("--od-nowa", action="store_true", help="wyczyść ontologię przed wczytaniem")
    parser.add_argument("--eksportuj-brakujace", action="store_true")
    argumenty = parser.parse_args()

    conn = nowe_polaczenie()
    with conn.transaction():
        if argumenty.od_nowa:
            conn.execute("TRUNCATE taksony RESTART IDENTITY CASCADE")
            print("Wyczyszczono ontologię.")
        wczytaj_taksony(conn)
        wczytaj_synonimy(conn)
        przypisz_dokumenty(conn)
        automatyczne_tagowanie(conn)
    raport(conn, argumenty.eksportuj_brakujace)
    print("\nJeśli API już działa, wywołaj POST /ontologia/odswiez lub zrestartuj serwer.")


if __name__ == "__main__":
    main()
