SQL = """
WITH najblizsze AS (
    SELECT f.dokument_id, f.tekst, 1 - (f.wektor <=> %(v)s::vector) AS wynik
    FROM fragmenty f
    ORDER BY f.wektor <=> %(v)s::vector
    LIMIT %(pula)s
)
SELECT DISTINCT ON (d.id) d.id, d.tytul, n.tekst AS fragment, n.wynik
FROM najblizsze n
JOIN dokumenty d ON d.id = n.dokument_id
ORDER BY d.id, n.wynik DESC
"""


def skroc(tekst: str, maks: int = 300) -> str:
    return tekst if len(tekst) <= maks else tekst[:maks].rsplit(" ", 1)[0] + "…"


def szukaj(conn, zapytanie: str, limit: int, wektor):
    pula = max(limit * 10, 50)
    wiersze = conn.execute(SQL, {"v": wektor, "pula": pula}).fetchall()
    wiersze.sort(key=lambda w: w["wynik"], reverse=True)
    wyniki = [
        {
            "id": w["id"],
            "tytul": w["tytul"],
            "fragment": skroc(w["fragment"]),
            "wynik": float(w["wynik"]),
            "wyjasnienie": f"Podobieństwo kosinusowe najlepszego fragmentu: {w['wynik']:.3f}",
        }
        for w in wiersze[:limit]
    ]
    return wyniki, None
