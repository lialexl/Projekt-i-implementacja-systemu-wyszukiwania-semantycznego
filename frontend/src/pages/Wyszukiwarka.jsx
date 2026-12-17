import { useState } from "react";
import { szukaj } from "../api.js";
import { T } from "../teksty.js";
import ListaWynikow from "../components/ListaWynikow.jsx";

const KLUCZE = ["tradycyjna", "semantyczna", "ontologia"];

export default function Wyszukiwarka() {
  const [zapytanie, setZapytanie] = useState("");
  const [metoda, setMetoda] = useState("semantyczna");
  const [odpowiedz, setOdpowiedz] = useState(null);
  const [ladowanie, setLadowanie] = useState(false);
  const [blad, setBlad] = useState("");

  async function wyslij(zdarzenie) {
    zdarzenie.preventDefault();
    if (!zapytanie.trim()) return;
    setLadowanie(true);
    setBlad("");
    try {
      setOdpowiedz(await szukaj(zapytanie.trim(), metoda));
    } catch (e) {
      setBlad(T.blad(e.message));
      setOdpowiedz(null);
    } finally {
      setLadowanie(false);
    }
  }

  return (
    <section>
      <h2>{T.wyszukiwarka.naglowek}</h2>
      <form onSubmit={wyslij} className="formularz">
        <div className="pole-szukaj">
          <input
            type="search"
            value={zapytanie}
            onChange={(e) => setZapytanie(e.target.value)}
            placeholder={T.wyszukiwarka.placeholder}
            aria-label={T.wyszukiwarka.naglowek}
          />
          <button type="submit" disabled={ladowanie}>
            {ladowanie ? T.wyszukiwarka.szukanie : T.wyszukiwarka.szukaj}
          </button>
        </div>
        <fieldset className="wybor-metody">
          <legend>{T.wyszukiwarka.metoda}</legend>
          {KLUCZE.map((k) => (
            <label key={k} className={`metoda-${k}`}>
              <input
                type="radio"
                name="metoda"
                value={k}
                checked={metoda === k}
                onChange={() => setMetoda(k)}
              />
              <span>
                <strong>{T.metody[k]}</strong>
                <small>{T.opisyMetod[k]}</small>
              </span>
            </label>
          ))}
        </fieldset>
      </form>

      {blad && <p className="blad" role="alert">{blad}</p>}
      {!odpowiedz && !blad && <p className="pusto">{T.wyszukiwarka.pusto}</p>}
      {odpowiedz && (
        <div className="wyniki-blok">
          <p className="podsumowanie">
            {T.wyszukiwarka.liczbaWynikow(odpowiedz.wyniki.length)} ·{" "}
            {T.porownanie.czas(odpowiedz.czas_ms)}
          </p>
          {odpowiedz.info && <p className="info">{odpowiedz.info}</p>}
          {odpowiedz.wyniki.length === 0 ? (
            <p className="pusto">{T.wyszukiwarka.brakWynikow}</p>
          ) : (
            <ListaWynikow wyniki={odpowiedz.wyniki} />
          )}
        </div>
      )}
    </section>
  );
}
