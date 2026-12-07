import { Fragment, useState } from "react";
import { api, type Consulta, type Equipo, type Resultado } from "../api";
import { useCarga } from "../hooks";
import { Fuentes, useMando } from "../ui";

const PALABRAS = /(#.*$)|(\?\w+)|\b(PREFIX|SELECT|CONSTRUCT|ASK|WHERE|FILTER|NOT|EXISTS|UNION|VALUES|OPTIONAL|GROUP|ORDER|BY|AS|COUNT|DISTINCT|BIND|IF|SERVICE|INSERT|DELETE|DATA|LIMIT|HAVING|SUM|MAX|MIN|SAMPLE|GROUP_CONCAT|MINUS|GRAPH|FROM|DESC|ASC)\b/gi;

function Codigo({ texto }: { texto: string }) {
  return <pre tabIndex={0}><code>{texto.split("\n").map((l, i) => {
    const partes: React.ReactNode[] = []; let u = 0; let m: RegExpExecArray | null;
    PALABRAS.lastIndex = 0;
    while ((m = PALABRAS.exec(l))) {
      partes.push(l.slice(u, m.index));
      partes.push(<span key={m.index} className={m[1] ? "c" : m[2] ? "v" : "k"}>{m[0]}</span>);
      u = m.index + m[0].length;
    }
    partes.push(l.slice(u));
    return <span className="l" key={i}>{partes.length ? partes : " "}{"\n"}</span>;
  })}</code></pre>;
}

export function Consultas() {
  const lista = useCarga(() => api.consultas(), []);
  const equipos = useCarga(() => api.equipos(), []);
  const [equipo, setEquipo] = useState("equipo-demo");
  const [sel, setSel] = useState(0);
  const [res, setRes] = useState<Record<string, Resultado>>({});
  const [errs, setErrs] = useState<Record<string, string>>({});
  const [corriendo, setCorriendo] = useState<string | null>(null);
  const [copiado, setCopiado] = useState(false);
  const cs = "datos" in lista ? lista.datos : [];
  const c: Consulta | undefined = cs[sel];

  const ejecutar = () => {
    if (!c || !c.ejecutable || corriendo) return;
    const n = c.nombre;
    setCorriendo(n); setErrs((e) => ({ ...e, [n]: "" }));
    api.ejecutar(n, c.usaEquipo ? equipo : undefined)
      .then((r) => setRes((x) => ({ ...x, [n]: r })), (e: Error) => { setRes(({ [n]: _, ...x }) => x); setErrs((x) => ({ ...x, [n]: e.message })); })
      .finally(() => setCorriendo(null));
  };
  useMando((k) => {
    if (k === "ArrowLeft" || k === "ArrowUp") setSel((s) => Math.max(0, s - 1));
    else if (k === "ArrowRight" || k === "ArrowDown") setSel((s) => Math.min(cs.length - 1, s + 1));
    else if (k === "a") ejecutar();
    else if (k === "b") location.hash = "#/pokedex";
  });
  const copiar = () => c && navigator.clipboard?.writeText(c.codigo).then(() => { setCopiado(true); setTimeout(() => setCopiado(false), 1500); });
  const eqs: Equipo[] = "datos" in equipos ? equipos.datos : [{ id: "equipo-demo", nombre: "Equipo demo", miembros: 0 }];

  return (
    <section className="vista" aria-labelledby="t-consultas">
      <h2 id="t-consultas" className="solo-lector">Consultas SPARQL</h2>
      {lista.cargando ? <p className="estado">Cargando consultas…</p>
        : "error" in lista ? <p className="estado error" role="alert">{lista.error}</p>
        : <div className="cons">
          <nav className="bloque lista" aria-label="Catálogo de consultas">
            <header><h3>Catálogo</h3><span className="fuente">{cs.length} consultas</span></header>
            <div className="cuerpo">
              {cs.map((q, i) => (
                <button key={q.nombre} className={q.ejecutable ? "" : "no"} aria-current={i === sel ? "true" : undefined} onClick={() => setSel(i)}>
                  <span className="num">{i + 1}</span><span>{q.nombre}</span><span className="k">{q.tipo.toUpperCase()}</span>
                </button>))}
            </div>
          </nav>

          {c && <div>
            <div className="qcab">
              <div><h3>{c.nombre}</h3>{c.cabecera && <p>{c.cabecera}</p>}
                {c.usaEquipo && c.ejecutable && (
                  <label className="eq">Equipo
                    <select value={equipo} onChange={(e) => setEquipo(e.target.value)}>
                      {eqs.map((q) => <option key={q.id} value={q.id}>{q.nombre}</option>)}
                    </select></label>)}</div>
              <div className="acc">
                <button className="btn" onClick={copiar}>{copiado ? "Copiado" : "Copiar código"}</button>
                {c.ejecutable && <button className="btn prim" onClick={ejecutar} disabled={!!corriendo}>{corriendo === c.nombre ? "Ejecutando…" : "Ejecutar · A"}</button>}
              </div>
            </div>
            {!c.ejecutable && <p className="aviso on" role="status"><i aria-hidden="true" /><span>Esta consulta es una actualización SPARQL (Update): solo se muestra; la ejecuta la vista Equipos.</span></p>}
            <div className="qcuerpo">
              <div className="codigo"><header><span>{c.nombre}</span><span>{c.tipo.toUpperCase()}</span></header><Codigo texto={c.codigo} /></div>
              <section className="bloque" aria-labelledby="b-res" aria-live="polite">
                <header><h4 id="b-res">Resultado</h4>
                  <Fuentes de={["pokeapi", "inferido"]}>{res[c.nombre]?.total != null ? `${res[c.nombre].total} filas` : "grafo"}</Fuentes></header>
                <div className="cuerpo">
                  {errs[c.nombre] ? <p className="estado error" role="alert">{errs[c.nombre]}</p>
                    : res[c.nombre] ? <Salida r={res[c.nombre]} />
                    : <p className="estado">{c.ejecutable ? "Pulsa «Ejecutar» (o A) para ver el resultado junto al código." : "Sin resultado: consulta de solo lectura del código."}</p>}
                </div>
              </section>
            </div>
          </div>}
        </div>}
    </section>
  );
}

function Salida({ r }: { r: Resultado }) {
  const celda = (v: unknown) => (v == null ? "" : String(v));
  const cols = r.columnas ?? [];
  return (
    <Fragment>
      {r.equipo && <p className="suave">Equipo: {r.equipo}</p>}
      {r.aviso && <p className="aviso on" role="status"><i aria-hidden="true" /><span>{r.aviso}</span></p>}
      {r.tipo === "ask" ? <p className="ask">{r.resultado ? "Sí" : "No"}</p>
        : r.tipo === "construct" ? <div className="codigo"><Codigo texto={r.turtle ?? ""} /></div>
        : !r.filas || r.filas.length === 0 ? <p className="estado">Sin resultados.</p>
        : <div className="scroll" tabIndex={0} role="region" aria-label="Tabla de resultados">
          <table>
            <caption className="solo-lector">{r.total} filas</caption>
            <thead><tr>{cols.map((k) => <th key={k} scope="col">{k}</th>)}</tr></thead>
            <tbody>{r.filas.map((f, i) => <tr key={i}>{cols.map((k) => <td key={k}>{celda(f[k])}</td>)}</tr>)}</tbody>
          </table>
        </div>}
    </Fragment>
  );
}
