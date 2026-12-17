import os
import re
from threading import Lock

STOPSLOWA = {
    "i", "oraz", "w", "we", "z", "ze", "na", "do", "o", "od", "dla", "po", "przy",
    "jaki", "jaka", "jakie", "który", "która", "które", "się", "jest", "są", "czy",
    "to", "a", "lub", "albo", "jak", "co", "gdzie", "kto", "że",
}

_blokada = Lock()
_stan = None


def tokeny(tekst: str) -> list[str]:
    return re.findall(r"\w+", tekst.lower())


def podobne(a: str, b: str) -> bool:
    if a == b:
        return True
    krotsze = min(a, b, key=len)
    if len(krotsze) < 3 or abs(len(a) - len(b)) > 4:
        return False
    wspolny = len(os.path.commonprefix([a, b]))
    minimum = len(krotsze) - (1 if len(krotsze) >= 5 else 0)
    return wspolny >= max(3, minimum)


class Stan:

    def __init__(self, taksony: list[dict], synonimy: list[dict]):
        self.taksony = {t["id"]: t for t in taksony}
        self.dzieci: dict[int | None, list[int]] = {}
        for t in taksony:
            self.dzieci.setdefault(t["rodzic_id"], []).append(t["id"])
        self.terminy: list[tuple[list[str], int]] = []
        for t in taksony:
            self.terminy.append((tokeny(t["nazwa"]), t["id"]))
        for s in synonimy:
            self.terminy.append((tokeny(s["synonim"]), s["takson_id"]))

    def potomkowie(self, poczatkowe: set[int]) -> set[int]:
        wynik, stos = set(), list(poczatkowe)
        while stos:
            biezacy = stos.pop()
            if biezacy in wynik:
                continue
            wynik.add(biezacy)
            stos.extend(self.dzieci.get(biezacy, []))
        return wynik

    def sciezka(self, takson_id: int) -> str:
        nazwy = []
        biezacy = takson_id
        while biezacy is not None and biezacy in self.taksony:
            nazwy.append(self.taksony[biezacy]["nazwa"])
            biezacy = self.taksony[biezacy]["rodzic_id"]
        return " → ".join(reversed(nazwy))

    def dopasuj(self, zapytanie: str) -> list[set[int]]:
        slowa = [t for t in tokeny(zapytanie) if t not in STOPSLOWA and len(t) >= 2]
        if not slowa:
            return []

        def pokrywa(tokeny_terminu, szukane):
            return all(any(podobne(s, tt) for tt in tokeny_terminu) for s in szukane)

        cala = {tid for tt, tid in self.terminy if pokrywa(tt, slowa)}
        if cala:
            return [cala]
        grupy = []
        for slowo in slowa:
            dopasowane = {tid for tt, tid in self.terminy if pokrywa(tt, [slowo])}
            if dopasowane:
                grupy.append(dopasowane)
        return grupy


def wczytaj_stan(conn) -> Stan:
    taksony = conn.execute("SELECT id, nazwa, ranga, rodzic_id FROM taksony").fetchall()
    synonimy = conn.execute("SELECT takson_id, synonim FROM synonimy_taksonow").fetchall()
    return Stan(taksony, synonimy)


def pobierz_stan(conn) -> Stan:
    global _stan
    with _blokada:
        if _stan is None:
            _stan = wczytaj_stan(conn)
        return _stan


def odswiez(conn) -> Stan:
    global _stan
    with _blokada:
        _stan = wczytaj_stan(conn)
        return _stan


def szukaj(conn, zapytanie: str, limit: int, wektor):
    stan = pobierz_stan(conn)
    grupy = stan.dopasuj(zapytanie)
    if not grupy:
        return [], "W ontologii nie znaleziono pojęć pasujących do zapytania."

    nazwy = sorted({stan.taksony[t]["nazwa"] for g in grupy for t in g})
    zbiory = [stan.potomkowie(g) for g in grupy]
    wszystkie = set().union(*zbiory)

    wiersze = conn.execute(
        "SELECT dokument_id, takson_id FROM dokumenty_taksony WHERE takson_id = ANY(%s)",
        (list(wszystkie),),
    ).fetchall()
    tagi: dict[int, set[int]] = {}
    for w in wiersze:
        tagi.setdefault(w["dokument_id"], set()).add(w["takson_id"])
    uprawnione = {d: t for d, t in tagi.items() if all(t & z for z in zbiory)}

    opis_pojec = ", ".join(nazwy[:8]) + ("…" if len(nazwy) > 8 else "")
    if not uprawnione:
        return [], f"Dopasowane pojęcia: {opis_pojec}, ale żaden dokument nie jest do nich przypisany."

    ids = list(uprawnione)
    wiersze = conn.execute(
        """
        SELECT DISTINCT ON (f.dokument_id) f.dokument_id, d.tytul, f.tekst,
               1 - (f.wektor <=> %(v)s::vector) AS wynik
        FROM fragmenty f JOIN dokumenty d ON d.id = f.dokument_id
        WHERE f.dokument_id = ANY(%(ids)s)
        ORDER BY f.dokument_id, f.wektor <=> %(v)s::vector
        """,
        {"v": wektor, "ids": ids},
    ).fetchall()
    wiersze.sort(key=lambda w: w["wynik"], reverse=True)

    from .semantyczna import skroc

    wyniki = []
    for w in wiersze[:limit]:
        takson = min(uprawnione[w["dokument_id"]])
        wyniki.append(
            {
                "id": w["dokument_id"],
                "tytul": w["tytul"],
                "fragment": skroc(w["tekst"]),
                "wynik": float(w["wynik"]),
                "wyjasnienie": f"Ścieżka w ontologii: {stan.sciezka(takson)}",
            }
        )
    info = (
        f"Dopasowane pojęcia: {opis_pojec} (po rozwinięciu o pojęcia podrzędne: {len(wszystkie)}). "
        f"Pasujących dokumentów: {len(uprawnione)}. Kolejność według podobieństwa semantycznego."
    )
    return wyniki, info


def drzewo(conn) -> list[dict]:
    stan = pobierz_stan(conn)
    wiersze = conn.execute("SELECT dokument_id, takson_id FROM dokumenty_taksony").fetchall()
    bezposrednie: dict[int, set[int]] = {}
    for w in wiersze:
        bezposrednie.setdefault(w["takson_id"], set()).add(w["dokument_id"])

    def buduj(takson_id: int):
        dzieci, dokumenty = [], set(bezposrednie.get(takson_id, set()))
        for dziecko in sorted(
            stan.dzieci.get(takson_id, []), key=lambda i: stan.taksony[i]["nazwa"]
        ):
            wezel, dok = buduj(dziecko)
            dzieci.append(wezel)
            dokumenty |= dok
        t = stan.taksony[takson_id]
        return (
            {
                "id": takson_id,
                "nazwa": t["nazwa"],
                "ranga": t["ranga"],
                "liczba_dokumentow": len(dokumenty),
                "dzieci": dzieci,
            },
            dokumenty,
        )

    korzenie = sorted(stan.dzieci.get(None, []), key=lambda i: stan.taksony[i]["nazwa"])
    return [buduj(k)[0] for k in korzenie]
