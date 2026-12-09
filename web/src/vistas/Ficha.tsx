import { useEffect, useRef, useState } from "react";
import { api, type HabilidadInfo, type PasoEvolucion } from "../api";
import { useCarga } from "../hooks";
import { Chip, Fuentes, ilustracion, ponerLuces, sprite, useMando } from "../ui";

const STATS: [string, "psBase" | "ataqueBase" | "defensaBase" | "ataqueEspBase" | "defensaEspBase" | "velocidadBase"][] = [
  ["PS", "psBase"], ["Ataque", "ataqueBase"], ["Defensa", "defensaBase"],
  ["At. especial", "ataqueEspBase"], ["Def. especial", "defensaEspBase"], ["Velocidad", "velocidadBase"]];
const CELDA: Record<string, [string, string]> = {
  "4": ["var(--x4)", "#fff"], "2": ["var(--x2)", "#17201a"], "1": ["var(--x1)", "#5f6b64"],
  "0.5": ["var(--xm)", "#0b3a22"], "0.25": ["var(--xq)", "#fff"], "0": ["var(--x0)", "#fff"],
};
const ETQ: Record<string, string> = { "4": "×4", "2": "×2", "1": "1", "0.5": "×½", "0.25": "×¼", "0": "×0" };
const FUENTE_GRAFO: Record<string, string> = {
  "pokeapi-movimientos": "var(--f-mov)", pokeapi: "var(--f-pokeapi)", inferido: "var(--f-inferido)",
  wikidata: "var(--f-wikidata)", propio: "var(--f-propio)", ontologia: "var(--f-propio)",
};

export function Ficha({ id }: { id: number }) {
  const est = useCarga(() => api.ficha(id), [id]);
  const prov = useCarga(() => api.procedencia(id), [id]);
  const [forma, setForma] = useState<string | null>(null); // variedad abierta en su cuadro
  useEffect(() => setForma(null), [id]);

  useEffect(() => {
    if (est.cargando) ponerLuces({ pokeapi: "consultando" });
    else if ("error" in est) ponerLuces({ pokeapi: null });
    else ponerLuces({ pokeapi: est.datos.pokeapi ? "ok" : "caida" });
  }, [est]);
  useEffect(() => () => ponerLuces({ pokeapi: null }), []);
  useMando((k) => {
    if (k === "ArrowLeft" || k === "ArrowUp") { if (id > 1) location.hash = `#/especie/${id - 1}`; }
    else if (k === "ArrowRight" || k === "ArrowDown") { if (id < 1025) location.hash = `#/especie/${id + 1}`; }
    else if (k === "b") location.hash = "#/pokedex";
  });

  return (
    <article className="vista" aria-labelledby="t-ficha">
      {est.cargando ? <p className="estado">Cargando ficha…</p>
        : "error" in est ? <><p className="estado error" role="alert">{est.error}</p><p><a className="btn" href="#/pokedex">← Volver a la Pokédex</a></p></>
        : (() => {
          const { grafo: g, pokeapi: v, aviso } = est.datos;
          const d = g.variedadPorDefecto;
          const clases = [g.esLegendaria && "Legendaria", g.esMitica && "Mítica", g.esBebe && "Bebé"].filter(Boolean);
          const meta = [g.generacion, d?.altura != null && `${d.altura} m`, d?.peso != null && `${d.peso} kg`,
            g.habilidadOculta.length > 0 && `habilidad oculta ${g.habilidadOculta.join(", ")}`, ...clases].filter(Boolean).join(" · ");
          const def = g.defensa ?? [];
          const grupo = (f: (m: number) => boolean) => def.filter((x) => f(x.multiplicador));
          const total = d ? STATS.reduce((s, [, k]) => s + d[k], 0) : 0;
          return <>
            <div className="ident">
              <span className="n" aria-hidden="true">{String(id).padStart(4, "0")}</span>
              <div className="linea"><h2 id="t-ficha">{g.nombre}</h2>
                <span className="tipos">{d?.tipos.map((t) => <Chip key={t} t={t} />)}</span></div>
              <p className="meta">{meta}</p>
              <div className="acc">
                <a className="btn" href="#/pokedex">← Pokédex</a>
                {g.wikidata && <a className="btn" href={g.wikidata} target="_blank" rel="noreferrer noopener">Wikidata ↗<span className="solo-lector"> (enlace externo)</span></a>}
                <button className="btn prim" aria-disabled="true" title="Llega en el corte 5">Añadir a un equipo</button>
              </div>
            </div>

            <div className="ficha">
              <section className="bloque vivo" aria-labelledby="b-vivo">
                <header><h3 id="b-vivo">En vivo</h3>
                  <Fuentes de={["vivo"]}>{v ? "PokeAPI · ahora" : "PokeAPI (no disponible)"}</Fuentes></header>
                {/* sin PokeAPI, la ilustración se toma del repositorio estático de sprites (GitHub) por número */}
                <img className="arte" src={v?.artwork ?? v?.sprite ?? ilustracion(id)} alt={`Ilustración de ${g.nombre}`} width="320" height="320" />
                {aviso && <p className="aviso on" role="status"><i aria-hidden="true" /><span>{aviso}</span></p>}
                <div className="cuerpo">
                  {v ? <>
                    <p>{v.textoPokedex ?? "Sin texto de Pokédex en español."}</p>
                    {v.sprite && <div className="sprite"><img src={v.sprite} alt={`Sprite de ${g.nombre}`} width="48" height="48" />
                      <span>Sprite y texto de la Pokédex, en vivo desde PokeAPI</span></div>}
                  </> : <p className="estado">Sin datos en vivo. La ilustración viene del repositorio de sprites de PokeAPI en GitHub.</p>}
                </div>
              </section>

              <div className="col">
                {d && <section className="bloque" aria-labelledby="b-stats">
                  <header><h3 id="b-stats">Estadísticas base</h3><Fuentes de={["pokeapi"]}>grafo pokeapi</Fuentes></header>
                  <div className="cuerpo">
                    <div className="stats num" role="table" aria-label={`Estadísticas base de ${d.nombre}`}>
                      {STATS.map(([n, k]) => (
                        <div role="row" key={k} style={{ display: "contents" }}>
                          <span role="rowheader">{n}</span><b role="cell" style={{ textAlign: "right" }}>{d[k]}</b>
                          <span role="cell" className="segs" aria-hidden="true">
                            {Array.from({ length: 16 }, (_, i) => <i key={i} className={i < Math.round((d[k] / 160) * 16) ? (d[k] >= 100 ? "on alto" : "on") : ""} />)}
                          </span>
                        </div>))}
                    </div>
                    <div className="total"><span>Total</span><b className="num">{total}</b></div>
                  </div>
                </section>}

                <section className="bloque" aria-labelledby="b-grafo">
                  <header><h3 id="b-grafo">Datos del grafo</h3><Fuentes de={["propio", "pokeapi", "wikidata"]}>propio · pokeapi · wikidata</Fuentes></header>
                  <div className="cuerpo"><dl>
                    <dt>Habilidades</dt><dd><Habilidades hs={g.habilidadesInfo ?? []} /></dd>
                    <dt>Otras formas</dt><dd>{(g.formas ?? []).filter((f) => !f.porDefecto).length
                      ? <span className="formas">{g.formas.filter((f) => !f.porDefecto).map((f) => (
                        <button key={f.id} type="button" className="etiq btn-forma" onClick={() => setForma(f.id)} aria-haspopup="dialog">{f.nombre}</button>))}</span>
                      : <span className="suave">Solo la forma base</span>}</dd>
                    <dt>Mismo que</dt><dd>{g.wikidata ? <><a href={g.wikidata} target="_blank" rel="noreferrer noopener">wd:{g.wikidata.split("/").pop()}</a> <span className="suave">owl:sameAs</span></> : <span className="suave">Sin enlace</span>}</dd>
                  </dl><p className="fuente-pie">Fuente: {g.fuente}</p></div>
                </section>
              </div>

              <div className="col">
                {def.length > 0 && <section className="bloque" aria-labelledby="b-def">
                  <header><h3 id="b-def">Defensa por tipo atacante</h3><Fuentes de={["inferido"]}>inferido</Fuentes></header>
                  <div className="cuerpo">
                    <div className="resdef">
                      {([["Débil", (m: number) => m > 1], ["Resiste", (m: number) => m > 0 && m < 1], ["Inmune", (m: number) => m === 0]] as const).map(([t, f]) => (
                        <div key={t}><h4>{t}</h4><span className="tipos">
                          {grupo(f).map((x) => <span key={x.tipo}><Chip t={x.nombre} />{x.multiplicador === 4 && <b className="x4t"> ×4</b>}</span>)}
                          {grupo(f).length === 0 && <span className="suave">—</span>}</span></div>))}
                    </div>
                    <div className="matriz">
                      {def.map((x) => { const [b, c] = CELDA[String(x.multiplicador)] ?? CELDA["1"]; const e = ETQ[String(x.multiplicador)] ?? `×${x.multiplicador}`;
                        return <div key={x.tipo} className="celda" style={{ background: b, color: c }} title={`${x.nombre}: ${e}`}>
                          {x.nombre}<b>{e}</b></div>; })}
                    </div>
                    <div className="leyenda">{(["4", "2", "1", "0.5", "0"] as const).map((k) => <span key={k}><i style={{ background: CELDA[k][0] }} />{ETQ[k]}</span>)}</div>
                  </div>
                </section>}

                <section className="bloque" aria-labelledby="b-prov">
                  <header><h3 id="b-prov">Procedencia</h3><span className="fuente">triples por grafo</span></header>
                  <div className="cuerpo">
                    {prov.cargando ? <p className="estado">Cargando procedencia…</p>
                      : "error" in prov ? <p className="estado error" role="alert">{prov.error}</p>
                      : (() => {
                        const gs = Object.entries(prov.datos.grafos); const max = Math.max(1, ...gs.map(([, t]) => t.length));
                        return <>
                          <div className="proc num">{gs.map(([gr, ts]) => <FilaProc key={gr} gr={gr} n={ts.length} max={max} />)}</div>
                          {gs.map(([gr, ts]) => (
                            <details key={gr}>
                              <summary>Grafo «{gr}»: {ts.length} tripletas</summary>
                              <div className="scroll" tabIndex={0} role="region" aria-label={`Tripletas del grafo ${gr}`}>
                                <table><thead><tr><th scope="col">Sujeto</th><th scope="col">Predicado</th><th scope="col">Objeto</th></tr></thead>
                                  <tbody>{ts.map((t, i) => <tr key={i}><td>{t.s}</td><td>{t.p}</td><td>{t.o}</td></tr>)}</tbody></table>
                              </div>
                            </details>))}
                        </>;
                      })()}
                  </div>
                </section>
              </div>
            </div>
            <Cadena pasos={g.cadena ?? []} megas={g.megas ?? []} actual={{ id, nombre: g.nombre }} onForma={setForma} />
            {forma && <CuadroVariedad key={forma} id={forma} actual={id} onCerrar={() => setForma(null)} />}
          </>;
        })()}
    </article>
  );
}

function FilaProc({ gr, n, max }: { gr: string; n: number; max: number }) {
  const c = FUENTE_GRAFO[gr] ?? "var(--f-propio)";
  return <>
    <span className="p" style={{ background: c }} aria-hidden="true" /><span>{gr}</span>
    <span className="b" aria-hidden="true"><i style={{ width: `${Math.max(3, (n / max) * 100)}%`, background: c }} /></span>
    <span style={{ textAlign: "right" }}>{n}</span>
  </>;
}

// Cadena evolutiva de la familia como árbol: cada etapa con su sprite y, en la flecha, la condición.
type Mega = { especie: number; id: string; nombre: string; idPokeApi: number | null };
function Cadena({ pasos, megas, actual, onForma }: { pasos: PasoEvolucion[]; megas: Mega[]; actual: { id: number; nombre: string }; onForma: (id: string) => void }) {
  const hijos = new Map<number, PasoEvolucion[]>();
  for (const p of pasos) hijos.set(p.desde.id, [...(hijos.get(p.desde.id) ?? []), p]);
  const raiz = pasos.find((p) => !pasos.some((q) => q.hacia.id === p.desde.id))?.desde ?? (megas.length ? actual : undefined);
  const cond = (p: PasoEvolucion) => [p.nivel != null && `Nv. ${p.nivel}`, p.objeto, !p.nivel && !p.objeto && p.disparador].filter(Boolean).join(" · ") || "—";
  const Etapa = ({ e }: { e: { id: number; nombre: string } }) => (
    <a className="evo-et" href={`#/especie/${e.id}`} aria-current={e.id === actual.id ? "page" : undefined}>
      <img src={sprite(e.id)} alt="" width="72" height="72" loading="lazy" />
      <span className="n">{String(e.id).padStart(4, "0")}</span><b>{e.nombre}</b>
    </a>);
  const Rama = ({ e }: { e: { id: number; nombre: string } }) => {
    const hs = hijos.get(e.id) ?? [], ms = megas.filter((m) => m.especie === e.id);
    return <div className="evo-rama"><Etapa e={e} />
      {hs.length + ms.length > 0 && <ul className="evo-hijos">
        {hs.map((p) => <li key={p.hacia.id}><span className="evo-cond"><span aria-hidden="true">→</span> {cond(p)}</span><Rama e={p.hacia} /></li>)}
        {ms.map((m) => <li key={m.id} className="evo-mega"><span className="evo-cond"><span aria-hidden="true">⇢</span> Megaevolución</span>
          <button type="button" className="evo-et" onClick={() => onForma(m.id)} aria-haspopup="dialog">
            <img src={sprite(m.idPokeApi ?? m.especie)} alt="" width="72" height="72" loading="lazy" />
            <span className="n">forma</span><b>{m.nombre}</b>
          </button></li>)}
      </ul>}
    </div>;
  };
  return (
    <section className="bloque evo" aria-labelledby="b-evo">
      <header><h3 id="b-evo">Cadena evolutiva</h3><Fuentes de={["pokeapi"]}>nodos :Evolucion (desde → hacia) · variedades mega</Fuentes></header>
      <div className="cuerpo">{raiz ? <Rama e={raiz} /> : <p className="estado">Esta especie no evoluciona ni procede de otra.</p>}</div>
    </section>
  );
}

function Habilidades({ hs }: { hs: HabilidadInfo[] }) {
  if (!hs.length) return <>—</>;
  return <ul className="habs">{hs.map((h) => (
    <li key={h.id}><b>{h.nombre}</b>{h.oculta && <span className="etiq oculta">oculta</span>}
      <span className="suave">{h.descripcion ?? "Sin descripción en el grafo."}</span></li>))}</ul>;
}

// Cuadro modal de una variedad o forma (megaevolución, regional…), con sus datos del grafo.
function CuadroVariedad({ id, actual, onCerrar }: { id: string; actual: number; onCerrar: () => void }) {
  const r = useCarga(() => api.variedad(id), [id]);
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => { ref.current?.showModal(); }, []);
  const v = "datos" in r ? r.datos : null;
  const total = v ? STATS.reduce((a, [, k]) => a + (v[k] ?? 0), 0) : 0;
  return (
    <dialog ref={ref} className="cuadro bloque" aria-labelledby="t-forma" onClose={onCerrar} onClick={(e) => { if (e.target === ref.current) ref.current?.close(); }}>
      <header><h3 id="t-forma">{v?.nombre ?? "Forma"}</h3><Fuentes de={["pokeapi"]}>grafo pokeapi</Fuentes>
        <button type="button" className="btn cerrar" onClick={() => ref.current?.close()} aria-label="Cerrar">✕</button></header>
      <div className="cuerpo">
        {r.cargando ? <p className="estado">Cargando…</p> : "error" in r ? <p className="estado error" role="alert">{r.error}</p> : v && <>
          <div className="cuadro-cab">
            <img src={sprite(v.idPokeApi ?? v.especie.id)} alt={`Sprite de ${v.nombre}`} width="120" height="120" />
            <div><span className="tipos">{v.tipos.map((t) => <Chip key={t} t={t} />)}</span>
              <p className="suave">{[v.altura != null && `${v.altura} m`, v.peso != null && `${v.peso} kg`].filter(Boolean).join(" · ")}</p>
              {v.especie.id !== actual && <a href={`#/especie/${v.especie.id}`}>Ver ficha de {v.especie.nombre}</a>}</div>
          </div>
          <div className="stats num" role="table" aria-label={`Estadísticas base de ${v.nombre}`}>
            {STATS.map(([n, k]) => (
              <div role="row" key={k} style={{ display: "contents" }}>
                <span role="rowheader">{n}</span><b role="cell" style={{ textAlign: "right" }}>{v[k]}</b>
                <span role="cell" className="segs" aria-hidden="true">
                  {Array.from({ length: 16 }, (_, i) => <i key={i} className={i < Math.round((v[k] / 160) * 16) ? (v[k] >= 100 ? "on alto" : "on") : ""} />)}
                </span>
              </div>))}
          </div>
          <div className="total"><span>Total</span><b className="num">{total}</b></div>
          <h4 className="etq" style={{ marginTop: 14 }}>Habilidades</h4>
          <Habilidades hs={v.habilidades} />
        </>}
      </div>
    </dialog>
  );
}
