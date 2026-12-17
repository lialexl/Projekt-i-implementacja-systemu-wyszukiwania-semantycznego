from pydantic import BaseModel


class Wynik(BaseModel):
    id: int
    tytul: str
    fragment: str
    wynik: float | None = None
    wyjasnienie: str = ""


class OdpowiedzMetody(BaseModel):
    metoda: str
    nazwa: str
    czas_ms: float
    wyniki: list[Wynik]
    info: str | None = None


class OdpowiedzPorownania(BaseModel):
    zapytanie: str
    metody: list[OdpowiedzMetody]
