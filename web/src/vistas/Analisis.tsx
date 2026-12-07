import { useState } from "react";
import { api, STATS, type Equipo, type Miembro } from "../api";
import { useCarga } from "../hooks";
import { Chip, Fuentes } from "../ui";
import { ETQ_STAT } from "./Equipos";

export const fmtMult = (m: number) => (m === 0 ? "×0" : m === 0.5 ? "×½" : m === 0.25 ? "×¼" : `×${m}`);
const clase = (m: number) => (m >= 4 ? "x4" : m > 1 ? "x2" : m === 0 ? "x0" : m === 0.25 ? "xq" : m < 1 ? "xm" : "x1");
const nombreCorto = (m: Miembro) => m.mote || m.nombre;

export function Analisis({ id, version }: { id: string | null; version: number }) {
  const lista = useCarga(() => api.equipos(), [version]);
  const eqs: Equipo[] = "datos" in lista ? lista.datos : [];
  const sel = id ?? "equipo-demo";
  return (
    <section className="vista" aria-labelledby="t-analisis">
      <div className="qcab">
        <div><h3 id="t-analisis">Análisis del equipo</h3>
          <label className="eq">Equipo
            <select value={sel} onChange={(e) => { location.hash = `#/analisis/${e.target.value}`; }}>
              {eqs.length === 0 && <option value={sel}>{sel}</option>}
              {eqs.map((q) => <option key={q.id} value={q.id}>{q.nombre}</option>)}
            </select></label></div>
        <div className="acc"><a className="btn" href={`#/equipos/${sel}`}>Editar equipo</a></div>
      </div>
      <Contenido key={sel} id={sel} version={version} />
    </section>
  );
}

function Contenido({ id, version }: { id: string; version: number }) {
  const a = useCarga(() => api.analisis(id), [id, version]);
  const s = useCarga(() => api.sugerencias(id), [id, version]);
  if (a.cargando) return <p className="estado">Calculando análisis…</p>;
  if ("error" in a) return <p className="estado error" role="alert">{a.error}</p>;
  const d = a.datos;
  if (d.miembros.length === 0) return <p className="estado">El equipo no tiene miembros: <a href={`#/equipos/${id}`}>añade alguno</a> para ver su análisis.</p>;
  const compartidas = d.defensiva.filter((f) => f.compartida);
  return (
    <div className="analisis">
      <section className="bloque" aria-labelledby="b-def">
        <header><h4 id="b-def">Cobertura defensiva</h4><Fuentes de={["propio", "inferido"]}>{d.miembros.length} miembros × 18 tipos</Fuentes></header>
        <div className="cuerpo">
          <p className={compartidas.length ? "aviso on" : "suave"} role="status" style={{ margin: compartidas.length ? "0 0 12px" : undefined }}>
            {compartidas.length
              ? <><i aria-hidden="true" /><span><b>Debilidades compartidas por 3 o más miembros:</b> {compartidas.map((f) => `${f.nombre} (${f.debiles})`).join(", ")}.</span></>
              : "Ningún tipo debilita a 3 o más miembros."}
          </p>
          <div className="scroll" tabIndex={0} role="region" aria-label="Matriz de cobertura defensiva">
            <table className="tmatriz">
              <caption className="solo-lector">Multiplicador de daño que recibe cada miembro según el tipo atacante</caption>
              <thead><tr><th scope="col">Ataca</th>{d.miembros.map((m) => <th key={m.id} scope="col" title={m.nombre}>{nombreCorto(m)}</th>)}<th scope="col">Débiles</th></tr></thead>
              <tbody>{d.defensiva.map((f) => (
                <tr key={f.tipo} className={f.compartida ? "comp" : undefined}>
                  <th scope="row">{f.nombre}</th>
                  {f.multiplicadores.map((x) => <td key={x.miembro} className={`mult ${clase(x.multiplicador)}`}>{fmtMult(x.multiplicador)}</td>)}
                  <td className="num">{f.debiles}{f.compartida && <b className="marca"> ⚠ compartida</b>}</td>
                </tr>))}</tbody>
            </table>
          </div>
          <p className="fuente-pie">Leyenda: ×4 y ×2 debilidad · ×1 neutro · ×½ y ×¼ resistencia · ×0 inmunidad. Los valores van en texto además del color.</p>
        </div>
      </section>

      <section className="bloque" aria-labelledby="b-ofe">
        <header><h4 id="b-ofe">Cobertura ofensiva</h4><Fuentes de={["propio"]}>consulta 4</Fuentes></header>
        <div className="cuerpo">
          {d.ofensiva.length === 0 ? <p className="estado">Los movimientos elegidos no golpean con ventaja a ningún tipo.</p> : (
            <div className="scroll" tabIndex={0} role="region" aria-label="Cobertura ofensiva">
              <table><caption className="solo-lector">Tipos golpeados con ventaja (×2) por los movimientos del equipo</caption>
                <thead><tr><th scope="col">Tipo defensor</th><th scope="col">Movimientos</th><th scope="col">Cuáles</th></tr></thead>
                <tbody>{d.ofensiva.map((o) => <tr key={o.defensor}><th scope="row">{o.nombre}</th><td className="num">{o.movimientos}</td><td>{o.cuales}</td></tr>)}</tbody>
              </table>
            </div>)}
        </div>
      </section>

      <section className="bloque" aria-labelledby="b-rad">
        <header><h4 id="b-rad">Estadísticas reales</h4><Fuentes de={["propio", "pokeapi"]}>nivel, IV, EV y naturaleza</Fuentes></header>
        <div className="cuerpo radares">
          {(() => { const tope = Math.max(...d.miembros.flatMap((m) => STATS.map((k) => m.estadisticas[k]))); return d.miembros.map((m) => <Radar key={m.id} m={m} tope={tope} />); })()}
        </div>
      </section>

      <section className="bloque" aria-labelledby="b-sug">
        <header><h4 id="b-sug">Sugerencias</h4><Fuentes de={["propio", "inferido"]}>consulta 5 · máx. 20</Fuentes></header>
        <div className="cuerpo">
          {s.cargando ? <p className="estado">Cargando…</p> : "error" in s ? <p className="estado error" role="alert">{s.error}</p>
            : s.datos.sugerencias.length === 0 ? <p className="estado">{s.datos.mensaje ?? "Sin sugerencias."}</p>
            : <div className="scroll" tabIndex={0} role="region" aria-label="Sugerencias">
              <table><caption className="solo-lector">Especies que cubren debilidades compartidas</caption>
                <thead><tr><th scope="col">Especie</th><th scope="col">Cubre</th><th scope="col">Cubiertas</th></tr></thead>
                <tbody>{s.datos.sugerencias.slice(0, 20).map((x) => (
                  <tr key={x.id}><th scope="row"><a href={`#/especie/${x.id}`}>{x.nombre}</a></th><td>{x.cubre}</td><td className="num">{x.cubiertas}</td></tr>))}</tbody>
              </table></div>}
        </div>
      </section>

      <Exportar id={id} version={version} />
    </div>
  );
}

function Radar({ m, tope }: { m: Miembro; tope: number }) {
  const R = 70, C = 100, n = STATS.length;
  const ang = (i: number) => (-Math.PI / 2) + (2 * Math.PI * i) / n;
  const pt = (i: number, r: number) => `${(C + r * Math.cos(ang(i))).toFixed(1)},${(C + r * Math.sin(ang(i))).toFixed(1)}`;
  const poli = STATS.map((k, i) => pt(i, (R * m.estadisticas[k]) / tope)).join(" ");
  const resumen = STATS.map((k) => `${ETQ_STAT[k]} ${m.estadisticas[k]}`).join(", ");
  return (
    <figure className="radar">
      <svg viewBox="0 0 200 200" role="img" aria-label={`Radar de ${nombreCorto(m)}: ${resumen}`}>
        {[0.25, 0.5, 0.75, 1].map((f) => <polygon key={f} points={STATS.map((_, i) => pt(i, R * f)).join(" ")} fill="none" stroke="var(--regla)" strokeWidth="1" />)}
        {STATS.map((_, i) => <line key={i} x1={C} y1={C} x2={pt(i, R).split(",")[0]} y2={pt(i, R).split(",")[1]} stroke="var(--regla)" />)}
        <polygon points={poli} fill="var(--f-inferido)" fillOpacity=".3" stroke="var(--tinta)" strokeWidth="2" />
        {STATS.map((k, i) => { const [x, y] = pt(i, R + 17).split(",").map(Number);
          return <text key={k} x={x} y={y} textAnchor="middle" dominantBaseline="middle" fontSize="10" fill="var(--gris)">{ETQ_STAT[k]}</text>; })}
      </svg>
      <figcaption><b>{nombreCorto(m)}</b> <span className="suave">{m.nombre} · Nv. {m.nivel}</span><div>{m.tipos.map((t) => <Chip key={t} t={t} />)}</div>
        <dl className="valores">{STATS.map((k) => <div key={k}><dt>{ETQ_STAT[k]}</dt><dd className="num">{m.estadisticas[k]}</dd></div>)}</dl></figcaption>
    </figure>
  );
}

function Exportar({ id, version }: { id: string; version: number }) {
  const [ttl, setTtl] = useState<string | null>(null);
  const [err, setErr] = useState("");
  const [cargando, setCargando] = useState(false);
  async function pedir() {
    setErr(""); setCargando(true);
    try { setTtl(await api.exportar(id)); } catch (x) { setErr((x as Error).message); } finally { setCargando(false); }
  }
  const descarga = () => {
    if (!ttl) return;
    const url = URL.createObjectURL(new Blob([ttl], { type: "text/turtle" }));
    const a = document.createElement("a"); a.href = url; a.download = `${id}.ttl`; a.click(); URL.revokeObjectURL(url);
  };
  // si el equipo cambió, el Turtle mostrado está obsoleto
  const [vista, setVista] = useState(version);
  if (vista !== version) { setVista(version); setTtl(null); }
  return (
    <section className="bloque" aria-labelledby="b-exp">
      <header><h4 id="b-exp">Exportar a Turtle</h4><Fuentes de={["propio"]}>consulta 8</Fuentes></header>
      <div className="cuerpo">
        <div className="acc2">
          <button className="btn prim" onClick={pedir} disabled={cargando}>{cargando ? "Generando…" : ttl ? "Actualizar" : "Ver Turtle"}</button>
          {ttl && <button className="btn" onClick={descarga}>Descargar .ttl</button>}
        </div>
        {err && <p className="estado error" role="alert">{err}</p>}
        {ttl && <div className="codigo" style={{ marginTop: 12 }}><pre tabIndex={0} aria-label="Turtle exportado"><code>{ttl}</code></pre></div>}
      </div>
    </section>
  );
}
