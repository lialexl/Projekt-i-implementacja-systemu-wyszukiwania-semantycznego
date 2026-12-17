import { useEffect, useState } from "react";
import { drzewoOntologii } from "../api.js";
import { T } from "../teksty.js";

function Wezel({ wezel, poziom }) {
  const naglowek = (
    <>
      <span className="nazwa-pojecia">{wezel.nazwa}</span>
      {wezel.ranga && <span className="ranga">{wezel.ranga}</span>}
      <span className="liczba">{wezel.liczba_dokumentow}</span>
    </>
  );
  if (wezel.dzieci.length === 0) {
    return <li className="lisc">{naglowek}</li>;
  }
  return (
    <li>
      <details open={poziom < 2}>
        <summary>{naglowek}</summary>
        <ul>
          {wezel.dzieci.map((d) => (
            <Wezel key={d.id} wezel={d} poziom={poziom + 1} />
          ))}
        </ul>
      </details>
    </li>
  );
}

export default function Ontologia() {
  const [drzewo, setDrzewo] = useState(null);
  const [blad, setBlad] = useState("");

  useEffect(() => {
    drzewoOntologii()
      .then(setDrzewo)
      .catch((e) => setBlad(T.blad(e.message)));
  }, []);

  return (
    <section>
      <h2>{T.ontologia.naglowek}</h2>
      <p className="opis">{T.ontologia.opis}</p>
      {blad && <p className="blad" role="alert">{blad}</p>}
      {drzewo && drzewo.length === 0 && <p className="pusto">{T.ontologia.pusto}</p>}
      {drzewo && drzewo.length > 0 && (
        <ul className="drzewo">
          {drzewo.map((w) => (
            <Wezel key={w.id} wezel={w} poziom={0} />
          ))}
        </ul>
      )}
    </section>
  );
}
