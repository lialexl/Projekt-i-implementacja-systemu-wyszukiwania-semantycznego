CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE dokumenty (
    id            SERIAL PRIMARY KEY,
    tytul         TEXT NOT NULL,
    nazwa_pliku   TEXT UNIQUE NOT NULL,
    typ_pliku     TEXT NOT NULL,
    tresc         TEXT NOT NULL,
    adres_zrodla  TEXT,
    data_dodania  TIMESTAMPTZ NOT NULL DEFAULT now(),
    tsv           tsvector GENERATED ALWAYS AS
                  (to_tsvector('simple', tytul || ' ' || tresc)) STORED
);
CREATE INDEX dokumenty_tsv_idx ON dokumenty USING gin (tsv);

CREATE TABLE fragmenty (
    id           SERIAL PRIMARY KEY,
    dokument_id  INT NOT NULL REFERENCES dokumenty(id) ON DELETE CASCADE,
    numer        INT NOT NULL,
    tekst        TEXT NOT NULL,
    wektor       vector(768) NOT NULL
);
CREATE INDEX fragmenty_dokument_idx ON fragmenty (dokument_id);
CREATE INDEX fragmenty_wektor_idx ON fragmenty USING hnsw (wektor vector_cosine_ops);

CREATE TABLE taksony (
    id         SERIAL PRIMARY KEY,
    nazwa      TEXT UNIQUE NOT NULL,
    ranga      TEXT,
    rodzic_id  INT REFERENCES taksony(id) ON DELETE CASCADE
);
CREATE INDEX taksony_rodzic_idx ON taksony (rodzic_id);

CREATE TABLE synonimy_taksonow (
    takson_id  INT NOT NULL REFERENCES taksony(id) ON DELETE CASCADE,
    synonim    TEXT NOT NULL,
    UNIQUE (takson_id, synonim)
);

CREATE TABLE dokumenty_taksony (
    dokument_id  INT NOT NULL REFERENCES dokumenty(id) ON DELETE CASCADE,
    takson_id    INT NOT NULL REFERENCES taksony(id) ON DELETE CASCADE,
    PRIMARY KEY (dokument_id, takson_id)
);
CREATE INDEX dokumenty_taksony_takson_idx ON dokumenty_taksony (takson_id);
