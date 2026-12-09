import { useState } from "react";
import { api, STATS, type FilaDefensiva, type Miembro } from "../api";
import { useCarga } from "../hooks";
import { Chip, Fuentes, Icono, colorTipo } from "../ui";
import { ETQ_STAT } from "./Equipos";

export const fmtMult = (m: number) => (m === 0 ? "×0" : m === 0.5 ? "×½" : m === 0.25 ? "×¼" : `×${m}`);
const clase = (m: number) => (m >= 4 ? "x4" : m > 1 ? "x2" : m === 0 ? "x0" : m === 0.25 ? "xq" : m < 1 ? "xm" : "x1");
const nombreCorto = (m: Miembro) => m.mote || m.nombre;

export function AnalisisEquipo({ id, version }: { id: string; version: number }) {
  const a = useCarga(() => api.analisis(id), [id, version]);
  const s = useCarga(() => api.sugerencias(id), [id, version]);
  if (a.cargando) return <p className="estado">Calculando análisis…</p>;
  if ("error" in a) return <p className="estado error" role="alert">{a.error}</p>;
  const d = a.datos;
  if (d.miembros.length === 0) return <p className="estado">Añade miembros para ver el análisis del equipo.</p>;
  const compartidas = d.defensiva.filter((f) => f.compartida);
  return (
    <div className="analisis">
      <h3 className="titulo-sec">Análisis del equipo</h3>
      <Balance filas={d.defensiva} n={d.miembros.length} />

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
          {d.ofensiva.length === 0 ? <p className="estado">Los movimientos elegidos no golpean con ventaja a ningún tipo.</p> : (() => {
            const max = Math.max(...d.ofensiva.map((o) => o.movimientos));
            return <ul className="barras ofe" aria-label="Movimientos del equipo que golpean con ventaja (×2) a cada tipo">
              {d.ofensiva.map((o) => (
                <li key={o.defensor} title={`${o.nombre}: ${o.cuales}`}>
                  <span className="b-etq"><Chip t={o.nombre} /></span>
                  <span className="b-pista"><i style={{ width: `${(o.movimientos / max) * 100}%`, background: colorTipo(o.nombre) }} /></span>
                  <b className="num">{o.movimientos}</b>
                  <span className="b-nota">{o.cuales}</span>
                </li>))}
            </ul>;
          })()}
          <p className="fuente-pie">{d.ofensiva.length} de 18 tipos cubiertos con ventaja. Barra = número de movimientos súper eficaces.</p>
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

export function Radar({ m, tope }: { m: Miembro; tope: number }) {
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
      <figcaption><dl className="valores">{STATS.map((k) => <div key={k}><dt>{ETQ_STAT[k]}</dt><dd className="num">{m.estadisticas[k]}</dd></div>)}</dl></figcaption>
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
          <button className="btn prim" onClick={pedir} disabled={cargando}><Icono n="ver" />{cargando ? "Generando…" : ttl ? "Actualizar" : "Ver Turtle"}</button>
          {ttl && <button className="btn" onClick={descarga}><Icono n="descargar" />Descargar .ttl</button>}
        </div>
        {err && <p className="estado error" role="alert">{err}</p>}
        {ttl && <div className="codigo" style={{ marginTop: 12 }}><pre tabIndex={0} aria-label="Turtle exportado"><code>{ttl}</code></pre></div>}
      </div>
    </section>
  );
}

// Balance defensivo: por tipo atacante, miembros débiles (izquierda) frente a miembros que resisten o son inmunes (derecha).
function Balance({ filas, n }: { filas: FilaDefensiva[]; n: number }) {
  return (
    <section className="bloque" aria-labelledby="b-bal">
      <header><h4 id="b-bal">Balance defensivo por tipo</h4><Fuentes de={["propio", "inferido"]}>consulta 3</Fuentes></header>
      <div className="cuerpo">
        <div className="leyenda"><span><i style={{ background: "var(--c-debil)" }} />Débiles (×2 o ×4)</span>
          <span><i style={{ background: "var(--c-resiste)" }} />Resisten o inmunes</span></div>
        <ul className="balance" aria-label={`Miembros débiles y resistentes a cada tipo atacante, sobre ${n}`}>
          {filas.map((f) => { const r = f.resistentes + f.inmunes;
            return <li key={f.tipo} className={f.compartida ? "comp" : undefined}
              title={`${f.nombre}: ${f.debiles} débiles · ${f.resistentes} resisten · ${f.inmunes} inmunes`}>
              <b className="num izq">{f.debiles || ""}</b>
              <span className="b-pista izq"><i style={{ width: `${(f.debiles / n) * 100}%`, background: "var(--c-debil)" }} /></span>
              <span className="b-etq"><Chip t={f.nombre} /></span>
              <span className="b-pista"><i style={{ width: `${(r / n) * 100}%`, background: "var(--c-resiste)" }} /></span>
              <b className="num">{r || ""}</b>
              <span className="solo-lector">{f.debiles} débiles, {r} resisten o son inmunes{f.compartida ? ", debilidad compartida" : ""}</span>
            </li>; })}
        </ul>
        <p className="fuente-pie">Escala: {n} miembros por lado. Un borde rojo marca las debilidades compartidas por 3 o más miembros.</p>
      </div>
    </section>
  );
}
