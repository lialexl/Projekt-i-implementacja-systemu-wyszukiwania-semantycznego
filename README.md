# Zwierzęta: porównanie metod wyszukiwania

Aplikacja porównuje trzy metody wyszukiwania w bazie artykułów o zwierzętach (Wikipedia, język polski):

1. **Wyszukiwanie tradycyjne**: pełnotekstowe PostgreSQL (słowa kluczowe, bez uwzględnienia odmiany).
2. **Wyszukiwanie semantyczne**: wektory z `sentence-transformers` i wyszukiwanie najbliższych fragmentów w `pgvector`.
3. **Wyszukiwanie semantyczne wykorzystujące ontologię**: zapytanie jest dopasowywane do pojęć taksonomii zwierząt
   (z tolerancją na odmianę), rozwijane o pojęcia podrzędne, a znalezione dokumenty są szeregowane podobieństwem semantycznym.

**Stos:** React (Vite) · Python + FastAPI · PostgreSQL + pgvector · sentence-transformers.

## Wymagania

- Docker (dla bazy danych), Python 3.10+, Node.js 18+
- około 1 GB wolnego miejsca (model osadzeń pobiera się przy pierwszym uruchomieniu)

## Struktura projektu

```
docker-compose.yml          baza PostgreSQL z pgvector
backend/
  sql/schema.sql            schemat bazy (tworzony automatycznie przy pierwszym starcie bazy)
  app/                      API FastAPI (main.py, services/ z trzema metodami wyszukiwania)
  scripts/                  ingest.py, import_metadata.py, build_taxonomy.py, evaluate.py
frontend/                   aplikacja React (cały interfejs po polsku, teksty w src/teksty.js)
data/
  articles/                 TUTAJ wstaw artykuły (TXT, DOCX, PDF)
  taxonomy/                 taksony.csv, synonimy.csv, przypisania.csv
  eval/zapytania.json       zapytania testowe do ewaluacji
```

## Uruchomienie krok po kroku

### 1. Baza danych

```bash
docker compose up -d
```

Aby zacząć od zera (np. po zmianie schematu): `docker compose down -v && docker compose up -d`.

### 2. Backend: środowisko

```bash
cd backend
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 3. Wczytanie artykułów

Skopiuj pliki (TXT, DOCX, PDF) do `data/articles/`. Jeśli masz plik `metadata.csv`
(kolumny `title, category, taxonomy_path, url, file, format, chars`), wstaw go do tego samego katalogu:
tytuły i adresy URL będą brane z niego (nazwy plików zawierają prefiks kategorii, więc nie nadają się na tytuły).
Następnie, z katalogu `backend/`:

```bash
python -m scripts.ingest
```

Skrypt wyciąga tekst, usuwa przypisy i sekcje końcowe („Zobacz też”, „Przypisy”…), dzieli tekst na fragmenty
po ok. 200 słów, liczy wektory i zapisuje wszystko w bazie. Można go uruchamiać wielokrotnie (wczytane pliki są pomijane);
opcja `--od-nowa` najpierw usuwa wszystkie dokumenty. Na końcu sprawdź liczby: powinno być 294 dokumenty.

> Przy plikach PDF sprawdź kilka rekordów pod kątem polskich znaków (ą, ę, ł). Jeśli są zniekształcone,
> przekonwertuj PDF-y na TXT.

### 4. Ontologia

**Wariant A: z pliku `metadata.csv` (zalecany).** Z kolumny `taxonomy_path` (np. `Ssaki > Cetartiodactyla > Żyrafowate`)
powstaje całe drzewo pojęć, a każdy artykuł trafia na swoje miejsce:

```bash
python -m scripts.import_metadata --od-nowa
```

Jeśli `metadata.csv` leży gdzie indziej: `--metadane /sciezka/metadata.csv`. Pojęcia, które występują w kilku
gałęziach, zostają w pierwszej z nich (skrypt wypisze ostrzeżenie). Synonimy (np. polska nazwa dla łacińskiej:
`Cetartiodactyla` = `parzystokopytne`) dopisz w `data/taxonomy/synonimy.csv` (kolumny `takson,synonim`; nazwa
pojęcia musi być dokładnie taka jak w ontologii) i uruchom skrypt ponownie.

**Wariant B: ręcznie.** W `data/taxonomy/` jest startowa taksonomia (`taksony.csv`) i synonimy (`synonimy.csv`).
Dostosuj je do swoich artykułów, a potem przypisz artykuły do grup:

```bash
python -m scripts.build_taxonomy --eksportuj-brakujace
```

Skrypt zapisze listę nieprzypisanych artykułów do `data/taxonomy/przypisania_brakujace.csv`.
Uzupełnij kolumnę `grupa` (nazwa pojęcia z `taksony.csv`, np. `Psowate`), skopiuj wiersze do `przypisania.csv` i uruchom:

```bash
python -m scripts.build_taxonomy
```

Dla każdego artykułu powstaje pojęcie „liść” (pod wskazaną grupą). Dzięki temu zapytanie „wilk” trafia w artykuł,
a „psowate” w całą rodzinę. Opcja `--od-nowa` czyści ontologię przed ponownym wczytaniem.

W obu wariantach, jeśli API już działa, wywołaj `POST /ontologia/odswiez` albo zrestartuj serwer.

### 5. Uruchomienie API

```bash
uvicorn app.main:app --reload --port 8000
```

Dokumentacja i testy endpointów: <http://localhost:8000/docs>. Model jest ładowany raz, przy starcie.

| Endpoint | Opis |
|---|---|
| `GET /szukaj?q=...&metoda=tradycyjna\|semantyczna\|ontologia` | wyniki jednej metody |
| `GET /porownaj?q=...` | wyniki wszystkich trzech metod z czasami |
| `GET /dokumenty`, `GET /dokumenty/{id}`, `POST /dokumenty` | lista, podgląd i dodawanie plików |
| `GET /ontologia`, `POST /ontologia/odswiez` | drzewo pojęć, przeładowanie ontologii |

### 6. Frontend

```bash
cd frontend
npm install
npm run dev
```

Aplikacja działa pod adresem <http://localhost:5173> (zapytania do `/api` Vite przekazuje na port 8000).
Ekrany: **Wyszukiwarka**, **Porównanie metod** (trzy kolumny, czasy, wspólne i unikalne dokumenty),
**Dokumenty** (przeglądanie i dodawanie plików), **Ontologia** (drzewo pojęć).

## Ewaluacja metod

1. Uzupełnij `data/eval/zapytania.json`: w polu `trafne` wpisz tytuły artykułów, które uważasz za poprawne wyniki
   (zapytania z pustą listą są pomijane). Dodaj własne zapytania w czterech grupach: dokładne słowa, odmiana, opis, kategoria.
2. Z katalogu `backend/` uruchom:

```bash
python -m scripts.evaluate
```

Skrypt liczy precision@5 i recall@10 dla każdej metody i grupy zapytań oraz zapisuje szczegóły w `data/eval/wyniki.csv`.

## Ważne szczegóły

- **Model osadzeń:** domyślnie `sdadas/st-polish-paraphrase-from-mpnet` (768 wymiarów). Zmieniając model na inny wymiar,
  zmień `vector(768)` w `schema.sql` oraz `WYMIAR_WEKTORA` w `app/config.py` i utwórz bazę od nowa. Modele rodziny E5
  wymagają prefiksów (`PREFIKS_ZAPYTANIA="query: "`, `PREFIKS_DOKUMENTU="passage: "`, zmienne środowiskowe).
- **Wyszukiwanie tradycyjne** używa konfiguracji `simple` (bez stemmingu), więc „wilk” nie znajdzie „wilków”.
  To świadomy wybór, który pokazuje ograniczenia dopasowania słów kluczowych.
- **Czasy** metod semantycznej i ontologicznej zawierają czas kodowania zapytania.
- **Dopasowanie do ontologii** używa prostej heurystyki odmiany (wspólny przedrostek słowa), co wystarcza dla taksonomii
  tej wielkości. Dla lepszej jakości można użyć lematyzacji (spaCy `pl_core_news_sm` lub Morfeusz2).
- **Adres źródła** dokumentu pochodzi z kolumny `url` w `metadata.csv`; bez niej budowany jest z tytułu jako `https://pl.wikipedia.org/wiki/<Tytuł>`.
  Treści Wikipedii są objęte licencją CC BY-SA, więc zachowaj informację o źródle.

## Konfiguracja

Zmienne środowiskowe (opcjonalne, zob. `.env.example`): `DATABASE_URL`, `MODEL_EMBEDDINGOWY`, `KATALOG_ARTYKULOW`,
`PREFIKS_ZAPYTANIA`, `PREFIKS_DOKUMENTU`.
