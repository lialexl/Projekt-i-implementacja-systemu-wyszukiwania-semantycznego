import csv
import json
import sys
from collections import defaultdict

from app import config
from app.db import nowe_polaczenie
from app.embeddings import koduj_zapytanie, pobierz_model
from app.services import ontologia, semantyczna, tradycyjna

METODY = {
    "tradycyjna": tradycyjna.szukaj,
    "semantyczna": semantyczna.szukaj,
    "ontologia": ontologia.szukaj,
}


def main():
    sciezka = config.KATALOG_EWALUACJI / "zapytania.json"
    zapytania = json.loads(sciezka.read_text(encoding="utf-8"))
    zapytania = [z for z in zapytania if z.get("trafne")]
    if not zapytania:
        sys.exit("Uzupełnij pole „trafne” w data/eval/zapytania.json.")

    pobierz_model()
    conn = nowe_polaczenie()
    wiersze = []
    for z in zapytania:
        trafne = {t.lower() for t in z["trafne"]}
        wektor = koduj_zapytanie(z["zapytanie"])
        for klucz, funkcja in METODY.items():
            wyniki, _ = funkcja(conn, z["zapytanie"], 10, wektor)
            tytuly = [w["tytul"].lower() for w in wyniki]
            p5 = len(trafne & set(tytuly[:5])) / 5
            r10 = len(trafne & set(tytuly[:10])) / len(trafne)
            wiersze.append(
                {
                    "zapytanie": z["zapytanie"],
                    "grupa": z.get("grupa", ""),
                    "metoda": klucz,
                    "precision@5": round(p5, 3),
                    "recall@10": round(r10, 3),
                }
            )

    sciezka_wynikow = config.KATALOG_EWALUACJI / "wyniki.csv"
    with open(sciezka_wynikow, "w", encoding="utf-8", newline="") as plik:
        zapis = csv.DictWriter(plik, fieldnames=list(wiersze[0]))
        zapis.writeheader()
        zapis.writerows(wiersze)

    def srednie(klucz_grupowania):
        suma = defaultdict(lambda: [0.0, 0.0, 0])
        for w in wiersze:
            s = suma[klucz_grupowania(w)]
            s[0] += w["precision@5"]
            s[1] += w["recall@10"]
            s[2] += 1
        return suma

    print("\nŚrednie dla metod:")
    for (metoda,), (p, r, n) in sorted(srednie(lambda w: (w["metoda"],)).items()):
        print(f"  {metoda:<12} precision@5 = {p / n:.3f}   recall@10 = {r / n:.3f}")
    print("\nŚrednie dla grup zapytań:")
    for (grupa, metoda), (p, r, n) in sorted(srednie(lambda w: (w["grupa"], w["metoda"])).items()):
        print(f"  {grupa:<22} {metoda:<12} P@5 = {p / n:.3f}   R@10 = {r / n:.3f}")
    print(f"\nSzczegóły zapisano w {sciezka_wynikow}")


if __name__ == "__main__":
    main()
