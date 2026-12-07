import { useEffect, useRef, useState } from "react";
import { api } from "../api";
import { useCarga } from "../hooks";
import { Chip, Fuentes, TIPOS, colorTipo, useMando } from "../ui";

const NOMBRES = ["normal", "fuego", "agua", "eléctrico", "planta", "hielo", "lucha", "veneno", "tierra", "volador",
  "psíquico", "bicho", "roca", "fantasma", "dragón", "siniestro", "acero", "hada"];
const CLASES = [["", "Todas"], ["legendaria", "Legend."], ["mitica", "Mítica"], ["bebe", "Bebé"]];
const vacio = { tipo: "", gen: "", clase: "", noDebilA: "" };
const LIMITE = 60;
const sprite = (id: number) => `https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon/${id}.png`;

export function Pokedex() {
  const [f, setF] = useState(vacio);
  const [pag, setPag] = useState(0);
  const [sel, setSel] = useState(0);
  const rejilla = useRef<HTMLUListElement>(null);
  const q = new URLSearchParams({ limite: String(LIMITE), desde: String(pag * LIMITE) });
  for (const [k, v] of Object.entries(f)) if (v) q.set(k, v);
  const est = useCarga(() => api.especies(q), [q.toString()]);
  const poner = (c: Partial<typeof vacio>) => { setF({ ...f, ...c }); setPag(0); setSel(0); };
  const items = "datos" in est ? est.datos.items : [];

  useMando((k) => {
    if (!items.length) return;
    const cols = rejilla.current ? getComputedStyle(rejilla.current).gridTemplateColumns.split(" ").length : 1;
    const d = { ArrowRight: 1, ArrowLeft: -1, ArrowDown: cols, ArrowUp: -cols }[k as string];
    if (d) setSel((s) => Math.max(0, Math.min(items.length - 1, s + d)));
    else if (k === "a") location.hash = `#/especie/${items[sel].id}`;
  });
  useEffect(() => { rejilla.current?.querySelector('[aria-current="true"]')?.scrollIntoView({ block: "nearest" }); }, [sel]);

  const activos = [f.tipo && `Tipo: ${f.tipo}`, f.gen && `Generación ${f.gen}`, f.clase && `Clase: ${CLASES.find(([v]) => v === f.clase)?.[1]}`,
    f.noDebilA && `No débil a ${f.noDebilA}`].filter(Boolean) as string[];

  return (
    <section className="vista" aria-labelledby="t-pokedex">
      <h2 id="t-pokedex" className="solo-lector">Pokédex</h2>
      <div className="dex">
        <form className="bloque filtros" onSubmit={(e) => e.preventDefault()} aria-label="Filtros">
          <header><h3>Filtros</h3><Fuentes de={["pokeapi", "inferido"]}>pokeapi · inferido</Fuentes></header>
          <div className="cuerpo">
            <fieldset><legend className="etq">Tipo</legend>
              <div className="rejilla">
                {NOMBRES.map((t) => (
                  <button type="button" key={t} aria-pressed={f.tipo === t} onClick={() => poner({ tipo: f.tipo === t ? "" : t })}>
                    <i style={{ background: TIPOS[t.normalize("NFD").replace(/[̀-ͯ]/g, "")] }} aria-hidden="true" />{t}
                  </button>))}
              </div></fieldset>
            <label className="etq-sel"><span className="etq">Generación</span>
              <select value={f.gen} onChange={(e) => poner({ gen: e.target.value })}>
                <option value="">Todas</option>
                {[1, 2, 3, 4, 5, 6, 7, 8, 9].map((g) => <option key={g} value={g}>{g}</option>)}
              </select></label>
            <fieldset><legend className="etq">Clase</legend>
              <div className="seg">
                {CLASES.map(([v, n]) => <button type="button" key={v} aria-pressed={f.clase === v} onClick={() => poner({ clase: v })}>{n}</button>)}
              </div></fieldset>
            <label className="etq-sel"><span className="etq">No débil a…</span>
              <select value={f.noDebilA} onChange={(e) => poner({ noDebilA: e.target.value })}>
                <option value="">Cualquiera</option>
                {NOMBRES.map((t) => <option key={t} value={t}>{t}</option>)}
              </select></label>
            {activos.length > 0 && <div className="activos">{activos.map((a) => <span key={a}>{a}</span>)}
              <button type="button" className="btn" onClick={() => poner(vacio)}>Limpiar filtros</button></div>}
          </div>
        </form>

        <div aria-live="polite">
          {est.cargando ? <p className="estado">Cargando especies…</p>
            : "error" in est ? <p className="estado error" role="alert">{est.error}</p>
            : est.datos.total === 0 ? <p className="estado">Ninguna especie cumple los filtros.</p>
            : <>
              <div className="resumen"><strong className="num">{est.datos.total}</strong>
                <span>especies{est.datos.total > LIMITE ? ` (mostrando ${est.datos.desde + 1}–${est.datos.desde + items.length})` : ""}</span>
                <span className="pista"><b>◀ ▶</b> recorrer · <b>A</b> abrir ficha</span></div>
              <ul className="tarjetas" ref={rejilla}>
                {items.map((s, i) => (
                  <li key={s.id}>
                    <a href={`#/especie/${s.id}`} className="tj" aria-current={i === sel ? "true" : undefined}
                      style={{ "--c1": `linear-gradient(90deg,${colorTipo(s.tipos[0])} 50%,${colorTipo(s.tipos[1] ?? s.tipos[0])} 50%)` } as React.CSSProperties}>
                      <span className="foto"><span className="n">{String(s.id).padStart(4, "0")}</span>
                        <img alt="" loading="lazy" width="88" height="88" src={sprite(s.id)} /></span>
                      <b>{s.nombre}</b>
                      <span className="tipos">{s.tipos.map((t) => <Chip key={t} t={t} />)}</span>
                    </a>
                  </li>))}
              </ul>
              {est.datos.total > LIMITE && (
                <div className="paginas">
                  <button className="btn" disabled={pag === 0} onClick={() => { setPag(pag - 1); setSel(0); }}>Anterior</button>
                  <span>Página {pag + 1} de {Math.ceil(est.datos.total / LIMITE)}</span>
                  <button className="btn" disabled={(pag + 1) * LIMITE >= est.datos.total} onClick={() => { setPag(pag + 1); setSel(0); }}>Siguiente</button>
                </div>)}
            </>}
        </div>
      </div>
    </section>
  );
}
