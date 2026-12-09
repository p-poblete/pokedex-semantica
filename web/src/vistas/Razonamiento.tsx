import { api } from "../api";
import { useCarga } from "../hooks";
import { Fuentes } from "../ui";

const AFIRMADOS = ["ontologia", "propio", "pokeapi", "pokeapi-movimientos", "wikidata", "equipos-ejemplo", "equipos-usuario"];
const n = (x: number) => x.toLocaleString("es");

export function Razonamiento() {
  const r = useCarga(() => api.razonamiento(), []);
  return (
    <section className="vista" aria-labelledby="t-razon">
      <div className="qcab"><div><h3 id="t-razon">Razonamiento</h3>
        <p>Lo afirmado en los grafos frente a lo que el razonador deduce y guarda en el grafo <code>inferido</code>.</p></div></div>
      {r.cargando ? <p className="estado">Consultando el grafo…</p>
        : "error" in r ? <p className="estado error" role="alert">{r.error}</p> : <Contenido d={r.datos} />}
    </section>
  );
}

function Contenido({ d }: { d: { triplesPorGrafo: Record<string, number>; ejemplos: Awaited<ReturnType<typeof api.razonamiento>>["ejemplos"] } }) {
  const g = d.triplesPorGrafo;
  const otros = Object.keys(g).filter((k) => k !== "inferido" && !AFIRMADOS.includes(k));
  const afirmados = [...AFIRMADOS.filter((k) => k in g), ...otros];
  const total = afirmados.reduce((a, k) => a + g[k], 0);
  const inf = g.inferido ?? 0;
  return (
    <div className="razon">
      <section className="bloque" aria-labelledby="b-grafos">
        <header><h4 id="b-grafos">Triples por grafo</h4>
          <Fuentes de={["propio", "inferido"]}>{n(total)} afirmados · {n(inf)} inferidos</Fuentes></header>
        <div className="cuerpo">
          {(() => { const max = Math.max(1, inf, ...afirmados.map((k) => g[k]));
            return <ul className="barras" aria-hidden="true">
              {[...afirmados, "inferido"].map((k) => { const v = k === "inferido" ? inf : g[k];
                return <li key={k} title={`${k}: ${n(v)} triples`}><span className="b-etq">{k}</span>
                  <span className="b-pista"><i style={{ width: `${Math.max(0.4, (v / max) * 100)}%`, background: k === "inferido" ? "var(--f-inferido)" : "var(--tinta)" }} /></span>
                  <b className="num">{n(v)}</b></li>; })}
            </ul>; })()}
          <details><summary>Ver tabla</summary><div className="scroll" tabIndex={0} role="region" aria-label="Triples por grafo">
          <table>
            <caption className="solo-lector">Número de triples de cada grafo, separando afirmados e inferidos</caption>
            <thead><tr><th scope="col">Grafo</th><th scope="col">Tipo</th><th scope="col" className="der">Triples</th></tr></thead>
            <tbody>
              {afirmados.map((k) => (
                <tr key={k}><th scope="row">{k}</th><td>afirmado</td><td className="der num">{n(g[k])}</td></tr>))}
              <tr className="marca"><th scope="row">inferido</th><td>inferido</td><td className="der num">{n(inf)}</td></tr>
            </tbody>
          </table></div></details></div>
      </section>

      <section className="bloque" aria-labelledby="b-deduc">
        <header><h4 id="b-deduc">Deducciones: afirmado frente a inferido</h4><Fuentes de={["inferido"]}>{d.ejemplos.length} patrones</Fuentes></header>
        <div className="cuerpo">
          <div className="leyenda"><span><i style={{ background: "var(--tinta)" }} />Afirmado</span><span><i style={{ background: "var(--f-inferido)" }} />Inferido</span></div>
          {(() => { const max = Math.max(1, ...d.ejemplos.flatMap((e) => [e.afirmado.triples, e.inferido.triples]));
            return <ul className="barras dobles" aria-hidden="true">
              {d.ejemplos.map((e) => (
                <li key={e.deduccion} title={`${e.deduccion}: ${n(e.afirmado.triples)} afirmados · ${n(e.inferido.triples)} inferidos`}>
                  <span className="b-etq">{e.deduccion}</span>
                  <span className="b-dos">
                    <span className="b-pista"><i style={{ width: `${Math.max(0.4, (e.afirmado.triples / max) * 100)}%`, background: "var(--tinta)" }} /><b className="num">{n(e.afirmado.triples)}</b></span>
                    <span className="b-pista"><i style={{ width: `${Math.max(0.4, (e.inferido.triples / max) * 100)}%`, background: "var(--f-inferido)" }} /><b className="num">{n(e.inferido.triples)}</b></span>
                  </span></li>))}
            </ul>; })()}
          <details><summary>Ver tabla con ejemplos</summary><div className="scroll" tabIndex={0} role="region" aria-label="Deducciones">
          <table>
            <caption className="solo-lector">Triples afirmados e inferidos por cada patrón de deducción, con un ejemplo</caption>
            <thead><tr><th scope="col">Deducción</th><th scope="col" className="der">Afirmado</th><th scope="col" className="der">Inferido</th><th scope="col">Ejemplo</th></tr></thead>
            <tbody>{d.ejemplos.map((e) => (
              <tr key={e.deduccion}>
                <th scope="row">{e.deduccion}</th>
                <td className="der num">{n(e.afirmado.triples)}</td>
                <td className="der num">{n(e.inferido.triples)}</td>
                <td>{e.inferido.ejemplo ?? e.afirmado.ejemplo ?? "—"}</td>
              </tr>))}</tbody>
          </table></div></details></div>
      </section>
    </div>
  );
}
