const BAZA = "/api";

async function zapytaj(sciezka, opcje) {
  const odpowiedz = await fetch(BAZA + sciezka, opcje);
  if (!odpowiedz.ok) {
    let szczegoly = "";
    try {
      const dane = await odpowiedz.json();
      szczegoly = typeof dane.detail === "string" ? dane.detail : "nieprawidłowe zapytanie";
    } catch {
    }
    throw new Error(szczegoly || `błąd serwera (${odpowiedz.status})`);
  }
  return odpowiedz.json();
}

export const szukaj = (q, metoda, limit = 10) =>
  zapytaj(`/szukaj?q=${encodeURIComponent(q)}&metoda=${metoda}&limit=${limit}`);

export const porownaj = (q, limit = 10) =>
  zapytaj(`/porownaj?q=${encodeURIComponent(q)}&limit=${limit}`);

export const listaDokumentow = (filtr = "", limit = 50, offset = 0) =>
  zapytaj(`/dokumenty?szukaj=${encodeURIComponent(filtr)}&limit=${limit}&offset=${offset}`);

export const pobierzDokument = (id) => zapytaj(`/dokumenty/${id}`);

export const wyslijDokument = (plik) => {
  const dane = new FormData();
  dane.append("plik", plik);
  return zapytaj("/dokumenty", { method: "POST", body: dane });
};

export const drzewoOntologii = () => zapytaj("/ontologia");
