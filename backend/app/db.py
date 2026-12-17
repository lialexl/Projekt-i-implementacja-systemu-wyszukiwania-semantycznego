from contextlib import contextmanager

import psycopg
from pgvector.psycopg import register_vector
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

from . import config

_pula: ConnectionPool | None = None


def _przygotuj_polaczenie(conn):
    register_vector(conn)


def pobierz_pule() -> ConnectionPool:
    global _pula
    if _pula is None:
        _pula = ConnectionPool(
            config.DATABASE_URL,
            min_size=1,
            max_size=5,
            kwargs={"row_factory": dict_row, "autocommit": True},
            configure=_przygotuj_polaczenie,
            open=True,
        )
    return _pula


def zamknij_pule():
    global _pula
    if _pula is not None:
        _pula.close()
        _pula = None


@contextmanager
def polaczenie():
    with pobierz_pule().connection() as conn:
        yield conn


def nowe_polaczenie() -> psycopg.Connection:
    conn = psycopg.connect(config.DATABASE_URL, autocommit=True, row_factory=dict_row)
    register_vector(conn)
    return conn
