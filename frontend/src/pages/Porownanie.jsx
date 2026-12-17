import { useState } from "react";
import { porownaj } from "../api.js";
import { T } from "../teksty.js";
import ListaWynikow from "../components/ListaWynikow.jsx";

export default function Porownanie() {
  const [zapytanie, setZapytanie] = useState("");
  const [odpowiedz, setOdpowiedz] = useState(null);
  const [ladowanie, setLadowanie] = useState(false);
  const [blad, setBlad] = useState("");

  async function wyslij(zdarzenie) {
    zdarzenie.preventDefault();
    if (!zapytanie.trim()) return;
    setLadowanie(true);
    setBlad("");
    try {
      setOdpowiedz(await porownaj(zapytanie.trim()));
    } catch (e) {
      setBlad(T.blad(e.message));
      setOdpowiedz(null);
    } finally {
      setLadowanie(false);
    }
  }

  const licznik = new Map();
  if (odpowiedz) {
    odpowiedz.metody.forEach((m) =>
      m.wyniki.forEach((w) => licznik.set(w.id, (licznik.get(w.id) || 0) + 1))
    );
  }
  const wszystkie = [...licznik.values()].filter((n) => n === 3).length;
  const jedna = [...licznik.values()].filter((n) => n === 1).length;

  const oznaczenie = (w) => {
    const n = licznik.get(w.id);
    const tekst = n === 3 ? T.porownanie.wszystkie : n === 2 ? T.porownanie.dwie : T.porownanie.tylkoTu;
    return <p className={`zbieznosc zbieznosc-${n}`}>{tekst}</p>;
  };

  return (
    <section>
      <h2>{T.porownanie.naglowek}</h2>
      <form onSubmit={wyslij} className="formularz">
        <div className="pole-szukaj">
          <input
            type="search"
            value={zapytanie}
            onChange={(e) => setZapytanie(e.target.value)}
            placeholder={T.wyszukiwarka.placeholder}
            aria-label={T.porownanie.naglowek}
          />
          <button type="submit" disabled={ladowanie}>
            {ladowanie ? T.porownanie.porownywanie : T.porownanie.porownaj}
          </button>
        </div>
      </form>

      {blad && <p className="blad" role="alert">{blad}</p>}
      {!odpowiedz && !blad && <p className="pusto">{T.porownanie.pusto}</p>}
      {odpowiedz && (
        <>
          <p className="podsumowanie">{T.porownanie.podsumowanie(wszystkie, jedna)}</p>
          <div className="kolumny">
            {odpowiedz.metody.map((m) => (
              <article key={m.metoda} className={`kolumna metoda-${m.metoda}`}>
                <header>
                  <h3>{m.nazwa}</h3>
                  <p className="czas">
                    {T.wyszukiwarka.liczbaWynikow(m.wyniki.length)} · {T.porownanie.czas(m.czas_ms)}
                  </p>
                </header>
                {m.info && <p className="info">{m.info}</p>}
                {m.wyniki.length === 0 ? (
                  <p className="pusto">{T.wyszukiwarka.brakWynikow}</p>
                ) : (
                  <ListaWynikow wyniki={m.wyniki} oznaczenie={oznaczenie} />
                )}
              </article>
            ))}
          </div>
        </>
      )}
    </section>
  );
}
