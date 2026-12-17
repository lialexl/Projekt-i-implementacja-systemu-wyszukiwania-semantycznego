import { Fragment, useEffect, useState } from "react";
import { listaDokumentow, pobierzDokument, wyslijDokument } from "../api.js";
import { T } from "../teksty.js";

const NA_STRONIE = 50;

export default function Dokumenty() {
  const [filtr, setFiltr] = useState("");
  const [strona, setStrona] = useState(0);
  const [dane, setDane] = useState({ lacznie: 0, dokumenty: [] });
  const [otwarty, setOtwarty] = useState(null);
  const [tresc, setTresc] = useState(null);
  const [komunikat, setKomunikat] = useState("");
  const [blad, setBlad] = useState("");
  const [wysylanie, setWysylanie] = useState(false);

  async function odswiez() {
    try {
      setBlad("");
      setDane(await listaDokumentow(filtr, NA_STRONIE, strona * NA_STRONIE));
    } catch (e) {
      setBlad(T.blad(e.message));
    }
  }

  useEffect(() => {
    odswiez();
  }, [filtr, strona]);

  async function przelaczTresc(id) {
    if (otwarty === id) {
      setOtwarty(null);
      return;
    }
    try {
      setTresc(await pobierzDokument(id));
      setOtwarty(id);
    } catch (e) {
      setBlad(T.blad(e.message));
    }
  }

  async function dodaj(zdarzenie) {
    const plik = zdarzenie.target.files[0];
    if (!plik) return;
    setWysylanie(true);
    setKomunikat("");
    setBlad("");
    try {
      const wynik = await wyslijDokument(plik);
      setKomunikat(T.dokumenty.dodano(wynik.tytul));
      await odswiez();
    } catch (e) {
      setBlad(T.blad(e.message));
    } finally {
      setWysylanie(false);
      zdarzenie.target.value = "";
    }
  }

  const ostatnia = Math.max(Math.ceil(dane.lacznie / NA_STRONIE) - 1, 0);

  return (
    <section>
      <h2>{T.dokumenty.naglowek}</h2>
      <div className="pasek-narzedzi">
        <input
          type="search"
          value={filtr}
          onChange={(e) => {
            setFiltr(e.target.value);
            setStrona(0);
          }}
          placeholder={T.dokumenty.filtr}
          aria-label={T.dokumenty.filtr}
        />
        <label className="przycisk-plik">
          {wysylanie ? T.dokumenty.wysylanie : T.dokumenty.wyslij}
          <input type="file" accept=".txt,.docx,.pdf" onChange={dodaj} disabled={wysylanie} hidden />
        </label>
      </div>

      {komunikat && <p className="info" role="status">{komunikat}</p>}
      {blad && <p className="blad" role="alert">{blad}</p>}
      <p className="podsumowanie">{T.dokumenty.lacznie(dane.lacznie)}</p>

      {dane.dokumenty.length === 0 && !blad ? (
        <p className="pusto">{T.dokumenty.pusto}</p>
      ) : (
        <div className="tabela-opakowanie">
          <table>
            <thead>
              <tr>
                <th>{T.dokumenty.kolumnaTytul}</th>
                <th>{T.dokumenty.kolumnaTyp}</th>
                <th>{T.dokumenty.kolumnaPojecia}</th>
              </tr>
            </thead>
            <tbody>
              {dane.dokumenty.map((d) => (
                <Fragment key={d.id}>
                  <tr>
                    <td>
                      <button className="link" onClick={() => przelaczTresc(d.id)} aria-expanded={otwarty === d.id}>
                        {d.tytul}
                      </button>
                    </td>
                    <td>{d.typ_pliku.toUpperCase()}</td>
                    <td>{d.pojecia || <span className="przygaszone">{T.dokumenty.brakPojec}</span>}</td>
                  </tr>
                  {otwarty === d.id && tresc && (
                    <tr className="tresc">
                      <td colSpan={3}>
                        <p className="tresc-tekst">{tresc.tresc}</p>
                        {tresc.adres_zrodla && (
                          <p className="meta">
                            <a href={tresc.adres_zrodla} target="_blank" rel="noreferrer">
                              {T.dokumenty.zrodlo}
                            </a>
                          </p>
                        )}
                      </td>
                    </tr>
                  )}
                </Fragment>
              ))}
            </tbody>
          </table>
        </div>
      )}

      <div className="strony">
        <button onClick={() => setStrona(strona - 1)} disabled={strona === 0}>
          {T.dokumenty.poprzednia}
        </button>
        <span>
          {strona + 1} / {ostatnia + 1}
        </span>
        <button onClick={() => setStrona(strona + 1)} disabled={strona >= ostatnia}>
          {T.dokumenty.nastepna}
        </button>
      </div>
    </section>
  );
}
