import { useState } from "react";
import { T } from "./teksty.js";
import Wyszukiwarka from "./pages/Wyszukiwarka.jsx";
import Porownanie from "./pages/Porownanie.jsx";
import Dokumenty from "./pages/Dokumenty.jsx";
import Ontologia from "./pages/Ontologia.jsx";

const STRONY = {
  wyszukiwarka: Wyszukiwarka,
  porownanie: Porownanie,
  dokumenty: Dokumenty,
  ontologia: Ontologia,
};

export default function App() {
  const [strona, setStrona] = useState("wyszukiwarka");
  const Strona = STRONY[strona];

  return (
    <>
      <header className="gorny-pasek">
        <h1>{T.tytulAplikacji}</h1>
        <nav aria-label="Główna nawigacja">
          {Object.keys(STRONY).map((klucz) => (
            <button
              key={klucz}
              className={klucz === strona ? "aktywna" : ""}
              aria-current={klucz === strona ? "page" : undefined}
              onClick={() => setStrona(klucz)}
            >
              {T.nawigacja[klucz]}
            </button>
          ))}
        </nav>
      </header>
      <main>
        <Strona />
      </main>
    </>
  );
}
