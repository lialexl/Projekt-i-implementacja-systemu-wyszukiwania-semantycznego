function Fragment({ tekst }) {
  const czesci = tekst.split(/(«[^»]*»)/g);
  return (
    <p className="fragment">
      {czesci.map((c, i) =>
        c.startsWith("«") ? <mark key={i}>{c.slice(1, -1)}</mark> : c
      )}
    </p>
  );
}

const format = (liczba) => liczba.toFixed(3).replace(".", ",");

export default function ListaWynikow({ wyniki, oznaczenie }) {
  return (
    <ol className="wyniki">
      {wyniki.map((w) => (
        <li key={w.id}>
          <h3>{w.tytul}</h3>
          {oznaczenie && oznaczenie(w)}
          <Fragment tekst={w.fragment} />
          <p className="meta">
            {w.wynik != null && <span>Wynik: {format(w.wynik)}. </span>}
            {w.wyjasnienie}
          </p>
        </li>
      ))}
    </ol>
  );
}
