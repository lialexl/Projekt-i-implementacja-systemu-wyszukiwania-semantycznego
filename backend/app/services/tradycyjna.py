import re

SQL = """
SELECT id, tytul, rank,
       ts_headline('simple', tresc, zap,
                   'StartSel=«, StopSel=», MaxWords=35, MinWords=15, ShortWord=1') AS fragment
FROM (
    SELECT d.id, d.tytul, d.tresc, zap, ts_rank(d.tsv, zap) AS rank
    FROM dokumenty d, plainto_tsquery('simple', %(q)s) AS zap
    WHERE d.tsv @@ zap
    ORDER BY rank DESC
    LIMIT %(limit)s
) t
ORDER BY rank DESC
"""


def szukaj(conn, zapytanie: str, limit: int, wektor=None):
    wiersze = conn.execute(SQL, {"q": zapytanie, "limit": limit}).fetchall()
    wyniki = []
    for w in wiersze:
        znalezione = sorted(set(re.findall(r"«([^»]*)»", w["fragment"].lower())))
        opis = f"Zgodność słów kluczowych (ts_rank = {w['rank']:.3f})"
        if znalezione:
            opis += ". Znalezione słowa: " + ", ".join(znalezione)
        wyniki.append(
            {
                "id": w["id"],
                "tytul": w["tytul"],
                "fragment": w["fragment"],
                "wynik": float(w["rank"]),
                "wyjasnienie": opis,
            }
        )
    info = None
    if not wyniki:
        info = (
            "Nie znaleziono dokumentów zawierających wszystkie słowa zapytania "
            "(w tej samej formie, bez uwzględnienia odmiany)."
        )
    return wyniki, info
