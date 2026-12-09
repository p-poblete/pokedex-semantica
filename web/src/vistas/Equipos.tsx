import { useEffect, useMemo, useState } from "react";
import { api, STATS, type Catalogo, type Equipo, type EquipoDetalle, type Miembro, type MiembroIn, type Stat } from "../api";
import { useCarga } from "../hooks";
import { Chip, Fuentes, Icono, colorTipo, sprite } from "../ui";
import { AnalisisEquipo, Radar } from "./Analisis";

export const ETQ_STAT: Record<Stat, string> = { ps: "PS", ataque: "Ataque", defensa: "Defensa", ataqueEsp: "At. Esp.", defensaEsp: "Def. Esp.", velocidad: "Velocidad" };
const EJEMPLOS = ["equipo-demo", "equipo-cynthia"];
const bonito = (id: string) => id.replace(/^(mov|habilidad|objeto|naturaleza)-/, "").replace(/-/g, " ");
const vacio = (): Form => ({
  variedad: "", mote: "", nivel: "50", naturaleza: "", habilidad: "", objeto: "", movs: ["", "", "", ""],
  iv: Object.fromEntries(STATS.map((s) => [s, "31"])), ev: Object.fromEntries(STATS.map((s) => [s, "0"])),
});
interface Form {
  variedad: string; mote: string; nivel: string; naturaleza: string; habilidad: string; objeto: string; movs: string[];
  iv: Record<string, string>; ev: Record<string, string>;
}

export function Equipos({ id, onCambio }: { id: string | null; onCambio: () => void }) {
  const [version, setVersion] = useState(0);
  const lista = useCarga(() => api.equipos(), [version]);
  const eqs: Equipo[] = "datos" in lista ? lista.datos : [];
  const sel = id ?? eqs[0]?.id ?? null;
  const [nuevo, setNuevo] = useState("");
  const [errLista, setErrLista] = useState("");
  const refrescar = () => { setVersion((v) => v + 1); onCambio(); };

  async function crear(e: React.FormEvent) {
    e.preventDefault(); setErrLista("");
    try { const d = await api.crearEquipo(nuevo); setNuevo(""); refrescar(); location.hash = `#/equipos/${d.id}`; }
    catch (x) { setErrLista((x as Error).message); }
  }

  return (
    <section className="vista" aria-labelledby="t-equipos">
      <h2 id="t-equipos" className="solo-lector">Equipos</h2>
      <div className="cons">
        <nav className="bloque lista" aria-label="Equipos">
          <header><h3>Equipos</h3><Fuentes de={["propio"]}>{eqs.length}</Fuentes></header>
          <div className="cuerpo">
            {lista.cargando ? <p className="estado">Cargando…</p> : "error" in lista ? <p className="estado error" role="alert">{lista.error}</p> :
              eqs.map((q) => (
                <a key={q.id} className="item-eq" href={`#/equipos/${q.id}`} aria-current={q.id === sel ? "true" : undefined}>
                  <span>{q.nombre}</span><span className="k">{EJEMPLOS.includes(q.id) ? "EJEMPLO" : `${q.miembros}/6`}</span>
                </a>))}
            <form className="form-fila" onSubmit={crear}>
              <label htmlFor="nuevo-eq">Nuevo equipo</label>
              <div className="fila"><input id="nuevo-eq" value={nuevo} onChange={(e) => setNuevo(e.target.value)} maxLength={60} required />
                <button className="btn prim" type="submit"><Icono n="mas" />Crear</button></div>
              {errLista && <p className="estado error" role="alert">{errLista}</p>}
            </form>
          </div>
        </nav>
        {sel ? <div className="eq-col"><Detalle key={sel} id={sel} version={version} onCambio={refrescar} />
          <AnalisisEquipo key={`a-${sel}`} id={sel} version={version} /></div> : <p className="estado">Sin equipos.</p>}
      </div>
    </section>
  );
}

function Detalle({ id, version, onCambio }: { id: string; version: number; onCambio: () => void }) {
  const [v, setV] = useState(0);
  const det = useCarga(() => api.equipo(id), [id, v, version]);
  const cat = useCarga(() => api.catalogo(), []);
  const [editando, setEditando] = useState<Miembro | "nuevo" | null>(null);
  const [error, setError] = useState("");
  const [nombre, setNombre] = useState("");
  const ejemplo = EJEMPLOS.includes(id);
  const d: EquipoDetalle | null = "datos" in det ? det.datos : null;
  useEffect(() => { if (d) setNombre(d.nombre); }, [d?.nombre]); // eslint-disable-line react-hooks/exhaustive-deps

  const recargar = () => { setV((x) => x + 1); onCambio(); };
  const act = async (f: () => Promise<unknown>, ok?: () => void) => {
    setError("");
    try { await f(); ok?.(); recargar(); } catch (x) { setError((x as Error).message); }
  };

  if (det.cargando) return <p className="estado">Cargando equipo…</p>;
  const tope = d ? Math.max(1, ...d.miembros.flatMap((m) => STATS.map((k) => m.estadisticas[k]))) : 1;
  if (!d) return <p className="estado error" role="alert">{"error" in det ? det.error : ""}</p>;

  return (
    <div>
      <div className="qcab">
        <div><h3>{d.nombre}</h3>
          <p>{ejemplo ? "Equipo de ejemplo: solo lectura. Duplícalo para editarlo." : `${d.miembros.length} de 6 miembros`}</p></div>
        <div className="acc">
          {ejemplo
            ? <button className="btn prim" onClick={() => act(async () => { const c = await api.duplicarEquipo(id); location.hash = `#/equipos/${c.id}`; })}><Icono n="duplicar" />Duplicar</button>
            : <button className="btn" onClick={() => { if (confirm(`¿Borrar «${d.nombre}»?`)) act(async () => { await api.borrarEquipo(id); location.hash = "#/equipos"; }); }}><Icono n="borrar" />Borrar equipo</button>}
        </div>
      </div>
      {error && !editando && <p className="estado error" role="alert">{error}</p>}
      {!ejemplo && (
        <form className="form-fila" onSubmit={(e) => { e.preventDefault(); act(() => api.renombrarEquipo(id, nombre)); }}>
          <label htmlFor="ren">Nombre del equipo</label>
          <div className="fila"><input id="ren" value={nombre} onChange={(e) => setNombre(e.target.value)} maxLength={60} required />
            <button className="btn" type="submit"><Icono n="editar" />Renombrar</button></div>
        </form>)}
      <section className="bloque" aria-labelledby="b-mi">
        <header><h4 id="b-mi">Miembros</h4><Fuentes de={["propio"]}>grafo/equipos-{ejemplo ? "ejemplo" : "usuario"}</Fuentes></header>
        <div className="cuerpo">
          {d.miembros.length === 0 && <p className="estado">Sin miembros.</p>}
          <ul className="miembros">
            {d.miembros.map((m) => (
              <li key={m.id}><Tarjeta m={m} tope={tope}>
                {!ejemplo && <div className="acc2">
                  <button className="btn" onClick={() => { setError(""); setEditando(m); }} aria-label={`Editar ${m.mote || m.nombre}`}><Icono n="editar" />Editar</button>
                  <button className="btn" aria-label={`Borrar ${m.mote || m.nombre}`}
                    onClick={() => { if (confirm("¿Borrar este miembro?")) act(() => api.borrarMiembro(id, m.id)); }}><Icono n="borrar" />Borrar</button>
                </div>}
              </Tarjeta></li>))}
          </ul>
          {!ejemplo && !editando && d.miembros.length < 6 && <button className="btn prim" onClick={() => { setError(""); setEditando("nuevo"); }}><Icono n="mas" />Añadir miembro</button>}
          {!ejemplo && d.miembros.length >= 6 && !editando && <p className="suave">Equipo completo (6 miembros).</p>}
        </div>
      </section>
      {editando && "datos" in cat && (
        <FormMiembro key={editando === "nuevo" ? "nuevo" : editando.id} cat={cat.datos} miembro={editando === "nuevo" ? null : editando} error={error}
          onCancelar={() => { setEditando(null); setError(""); }}
          onGuardar={(m) => act(() => editando === "nuevo" ? api.anadirMiembro(id, m) : api.editarMiembro(id, editando.id, m), () => setEditando(null))} />)}
      {editando && cat.cargando && <p className="estado">Cargando catálogo…</p>}
      {editando && "error" in cat && <p className="estado error" role="alert">{cat.error}</p>}
    </div>
  );
}

// Tarjeta completa de un miembro: sprite, identidad, configuración, movimientos y radar de estadísticas reales.
function Tarjeta({ m, tope, children }: { m: Miembro; tope: number; children: React.ReactNode }) {
  const nom = (id: string) => m.nombres?.[id] ?? bonito(id);
  const banda = `linear-gradient(90deg,${colorTipo(m.tipos[0] ?? "normal")} 50%,${colorTipo(m.tipos[1] ?? m.tipos[0] ?? "normal")} 50%)`;
  return (
    <article className="tm" aria-label={m.mote || m.nombre}>
      <div className="foto" style={{ "--c1": banda } as React.CSSProperties}>
        {m.numero != null && <><span className="n">{String(m.numero).padStart(4, "0")}</span>
          <img alt="" loading="lazy" width="96" height="96" src={sprite(m.numero)} /></>}
        <span className="nivel num">Nv. {m.nivel}</span>
      </div>
      <div className="tm-cuerpo">
        <div><b className="tm-nom">{m.mote || m.nombre}</b>{m.mote && m.mote !== m.nombre && <span className="suave"> · {m.nombre}</span>}</div>
        <div className="tipos">{m.tipos.map((t) => <Chip key={t} t={t} />)}</div>
        <dl className="tm-conf">
          <dt>Naturaleza</dt><dd>{m.naturaleza ?? "—"}</dd>
          <dt>Habilidad</dt><dd>{m.habilidad ? nom(m.habilidad) : "—"}</dd>
          <dt>Objeto</dt><dd>{m.objeto ? nom(m.objeto) : "—"}</dd>
        </dl>
        <ul className="tm-movs" aria-label="Movimientos">
          {[0, 1, 2, 3].map((i) => <li key={i} className={m.movimientos[i] ? undefined : "vacio"}>{m.movimientos[i] ? nom(m.movimientos[i]) : "—"}</li>)}
        </ul>
        <Radar m={m} tope={tope} />
        {children}
      </div>
    </article>
  );
}

function aForm(m: Miembro | null): Form {
  if (!m) return vacio();
  const f = vacio();
  return {
    ...f, variedad: m.variedadId, mote: m.mote ?? "", nivel: String(m.nivel), naturaleza: m.naturalezaId ?? "", habilidad: m.habilidad ?? "",
    objeto: m.objeto ?? "", movs: [...m.movimientos, "", "", "", ""].slice(0, 4),
    iv: Object.fromEntries(STATS.map((s) => [s, String(m.iv[s])])), ev: Object.fromEntries(STATS.map((s) => [s, String(m.ev[s])])),
  };
}

function FormMiembro({ cat, miembro, error, onCancelar, onGuardar }: {
  cat: Catalogo; miembro: Miembro | null; error: string; onCancelar: () => void; onGuardar: (m: MiembroIn) => void;
}) {
  const [f, setF] = useState<Form>(() => aForm(miembro));
  const nombreDe = (lista: { id: string; nombre: string }[], id: string) => lista.find((x) => x.id === id)?.nombre ?? "";
  const [textoVar, setTextoVar] = useState(() => (miembro ? nombreDe(cat.variedades, miembro.variedadId) : ""));
  const porNombre = useMemo(() => new Map(cat.variedades.map((x) => [x.nombre.toLowerCase(), x.id])), [cat]);
  const varId = porNombre.get(textoVar.trim().toLowerCase()) ?? "";
  const ops = useCarga(() => (varId ? api.opcionesVariedad(varId) : Promise.resolve(null)), [varId]);
  const o = "datos" in ops ? ops.datos : null;
  const nomMov = useMemo(() => new Map((o?.movimientos ?? []).map((x) => [x.nombre.toLowerCase(), x.id])), [o]);
  const [textoMovs, setTextoMovs] = useState<string[]>(["", "", "", ""]);
  // al cargar las opciones se traducen los ids guardados a nombres visibles
  useEffect(() => {
    if (!o) return;
    setTextoMovs((t) => f.movs.map((m, i) => (m ? o.movimientos.find((x) => x.id === m)?.nombre ?? bonito(m) : t[i])));
  }, [o]); // eslint-disable-line react-hooks/exhaustive-deps
  const [local, setLocal] = useState("");
  const set = <K extends keyof Form>(k: K, v: Form[K]) => setF((x) => ({ ...x, [k]: v }));
  const totalEv = STATS.reduce((a, s) => a + (Number(f.ev[s]) || 0), 0);

  function enviar(e: React.FormEvent) {
    e.preventDefault(); setLocal("");
    if (!varId) return setLocal("Elige una variedad de la lista.");
    const movs: string[] = [];
    for (const t of textoMovs.map((x) => x.trim()).filter(Boolean)) {
      const id = nomMov.get(t.toLowerCase());
      if (!id) return setLocal(`«${t}» no es un movimiento aprendible de esta variedad.`);
      movs.push(id);
    }
    onGuardar({
      variedad: varId, mote: f.mote.trim() || null, nivel: Number(f.nivel), naturaleza: f.naturaleza || null,
      habilidad: f.habilidad || null, objeto: f.objeto || null, movimientos: movs,
      iv: Object.fromEntries(STATS.map((s) => [s, f.iv[s].trim() === "" ? 31 : Number(f.iv[s])])), ev: Object.fromEntries(STATS.map((s) => [s, f.ev[s].trim() === "" ? 0 : Number(f.ev[s])])),
    });
  }

  return (
    <form className="bloque form-miembro" onSubmit={enviar} aria-labelledby="t-form" noValidate>
      <header><h4 id="t-form">{miembro ? "Editar miembro" : "Nuevo miembro"}</h4></header>
      <div className="cuerpo">
        <div className="campos">
          <div><label htmlFor="f-var">Variedad</label>
            <input id="f-var" list="dl-var" value={textoVar} autoComplete="off" required
              onChange={(e) => { setTextoVar(e.target.value); setF((x) => ({ ...x, habilidad: "", movs: ["", "", "", ""] })); setTextoMovs(["", "", "", ""]); }} />
            <datalist id="dl-var">{cat.variedades.map((x) => <option key={x.id} value={x.nombre} />)}</datalist></div>
          <div><label htmlFor="f-mote">Mote</label><input id="f-mote" value={f.mote} maxLength={30} onChange={(e) => set("mote", e.target.value)} /></div>
          <div><label htmlFor="f-nivel">Nivel (1–100)</label>
            <input id="f-nivel" type="number" min={1} max={100} value={f.nivel} onChange={(e) => set("nivel", e.target.value)} /></div>
          <div><label htmlFor="f-nat">Naturaleza</label>
            <select id="f-nat" value={f.naturaleza} onChange={(e) => set("naturaleza", e.target.value)}>
              <option value="">(sin naturaleza)</option>{cat.naturalezas.map((x) => <option key={x.id} value={x.id}>{x.nombre}</option>)}</select></div>
          <div><label htmlFor="f-hab">Habilidad</label>
            <select id="f-hab" value={f.habilidad} onChange={(e) => set("habilidad", e.target.value)} disabled={!o}>
              <option value="">{o ? "(sin habilidad)" : "Elige antes la variedad"}</option>
              {o?.habilidades.map((x) => <option key={x.id} value={x.id}>{x.nombre}{x.oculta ? " (oculta)" : ""}</option>)}</select></div>
          <div><label htmlFor="f-obj">Objeto</label>
            <select id="f-obj" value={f.objeto} onChange={(e) => set("objeto", e.target.value)}>
              <option value="">(sin objeto)</option>{cat.objetos.map((x) => <option key={x.id} value={x.id}>{x.nombre}</option>)}</select></div>
        </div>
        <fieldset className="movs"><legend className="etq">Movimientos (hasta 4, aprendibles por la variedad)</legend>
          {textoMovs.map((t, i) => (
            <div key={i}><label htmlFor={`f-mov${i}`} className="solo-lector">Movimiento {i + 1}</label>
              <input id={`f-mov${i}`} list="dl-mov" placeholder={`Movimiento ${i + 1}`} value={t} disabled={!o} autoComplete="off"
                onChange={(e) => setTextoMovs((a) => a.map((y, j) => (j === i ? e.target.value : y)))} /></div>))}
          <datalist id="dl-mov">{o?.movimientos.map((x) => <option key={x.id} value={x.nombre} />)}</datalist>
        </fieldset>
        <div className="ivev">
          {(["iv", "ev"] as const).map((k) => (
            <fieldset key={k}><legend className="etq">{k === "iv" ? "IV (0–31 · vacío = 31)" : `EV (0–252 · vacío = 0 · total ${totalEv}/510)`}</legend>
              <div className="stats6">{STATS.map((s) => (
                <div key={s}><label htmlFor={`f-${k}-${s}`}>{ETQ_STAT[s]}</label>
                  <input id={`f-${k}-${s}`} type="number" min={0} max={k === "iv" ? 31 : 252} value={f[k][s]}
                    onChange={(e) => set(k, { ...f[k], [s]: e.target.value })} /></div>))}</div>
            </fieldset>))}
        </div>
        {(local || error) && <p className="estado error" role="alert">{local || error}</p>}
        <div className="acc2"><button className="btn prim" type="submit"><Icono n="guardar" />Guardar miembro</button>
          <button className="btn" type="button" onClick={onCancelar}><Icono n="limpiar" />Cancelar</button></div>
      </div>
    </form>
  );
}
