import { useEffect, useRef, useState } from "react";
import { api } from "./api";
import { useRuta } from "./hooks";
import { pulsar, useLuces, type Tecla } from "./ui";
import { Pokedex } from "./vistas/Pokedex";
import { Ficha } from "./vistas/Ficha";
import { Consultas } from "./vistas/Consultas";
import { Equipos } from "./vistas/Equipos";
import { Analisis } from "./vistas/Analisis";
import { Razonamiento } from "./vistas/Razonamiento";

let ultima = 1; // última especie vista: destino de la tecla «Ficha»
let ultimoEquipo = "equipo-demo"; // último equipo abierto: destino de «Análisis»

export function App() {
  const ruta = useRuta();
  const m = ruta.match(/^#\/especie\/(\d+)$/);
  if (m) ultima = Number(m[1]);
  const me = ruta.match(/^#\/(equipos|analisis)(?:\/([a-z0-9-]+))?$/);
  if (me?.[2]) ultimoEquipo = me[2];
  const [versionEq, setVersionEq] = useState(0); // sube al editar equipos: el análisis se vuelve a pedir
  const seccion = m ? "ficha" : me ? me[1] : ruta.startsWith("#/consultas") ? "consultas" : ruta.startsWith("#/razonamiento") ? "razonamiento" : "pokedex";
  const luces = useLuces();
  const principal = useRef<HTMLElement>(null);
  const [buscando, setBuscando] = useState(false);
  const [aviso, setAviso] = useState("");

  useEffect(() => { principal.current?.focus({ preventScroll: true }); principal.current?.scrollTo(0, 0); }, [ruta]);

  useEffect(() => {
    const h = (e: KeyboardEvent) => {
      if (e.ctrlKey || e.metaKey || e.altKey) return;
      const t = e.target as HTMLElement;
      if (["INPUT", "SELECT", "TEXTAREA"].includes(t.tagName)) return;
      if (e.key === "/") { e.preventDefault(); document.getElementById("buscar")?.focus(); }
      else if (["ArrowLeft", "ArrowRight", "ArrowUp", "ArrowDown", "a", "b"].includes(e.key)) {
        if (e.key.startsWith("Arrow") && t.tagName === "BUTTON" && t.closest("footer")) return;
        e.preventDefault(); pulsar(e.key as Tecla);
      }
    };
    addEventListener("keydown", h);
    return () => removeEventListener("keydown", h);
  }, []);

  async function buscar(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const q = String(new FormData(e.currentTarget).get("q") ?? "").trim().toLowerCase();
    if (!q) return;
    setAviso("");
    if (/^\d+$/.test(q)) { const n = Number(q); if (n >= 1 && n <= 1025) location.hash = `#/especie/${n}`; else setAviso("Número fuera de 1–1025."); return; }
    setBuscando(true);
    try {
      const l = await api.especies(new URLSearchParams({ limite: "1025" }));
      const hit = l.items.find((s) => s.nombre.toLowerCase() === q) ?? l.items.find((s) => s.nombre.toLowerCase().includes(q));
      if (hit) { location.hash = `#/especie/${hit.id}`; (e.target as HTMLFormElement).reset(); (document.activeElement as HTMLElement)?.blur(); }
      else setAviso(`Sin resultados para «${q}».`);
    } catch (x) { setAviso((x as Error).message); } finally { setBuscando(false); }
  }

  const on = (b: boolean) => (b ? "luz on" : "luz");
  const rojo = luces.error || luces.pokeapi === "caida";
  const resumen = `${luces.grafo ? "Grafo conectado" : "Grafo sin conexión"}; PokeAPI ${luces.pokeapi === "caida" ? "no responde" : luces.pokeapi === "consultando" ? "consultando" : "en espera"}`;

  return (
    <>
      <a className="saltar" href="#principal" onClick={(e) => { e.preventDefault(); principal.current?.focus(); }}>Saltar al contenido</a>
      <header className="cabeza">
        <div className="lente" aria-hidden="true"><i /></div>
        <div className="luces" role="status" aria-label={resumen}>
          <span className={`${on(luces.grafo)} verde`} title="Grafo (Fuseki) y API" />
          <span className={`${on(luces.pokeapi === "consultando")} ambar`} title="PokeAPI consultando" />
          <span className={`${on(rojo)} roja`} title="Error" />
        </div>
        <span className="nombre">Pokédex semántica</span>
        <nav className="teclas" aria-label="Principal">
          <a className="tecla" href="#/pokedex" aria-current={seccion === "pokedex" ? "page" : undefined}>Pokédex</a>
          <a className="tecla" href={`#/especie/${ultima}`} aria-current={seccion === "ficha" ? "page" : undefined}>Ficha</a>
          <a className="tecla" href="#/consultas" aria-current={seccion === "consultas" ? "page" : undefined}>Consultas</a>
          <a className="tecla" href={`#/equipos/${ultimoEquipo}`} aria-current={seccion === "equipos" ? "page" : undefined}>Equipos</a>
          <a className="tecla" href={`#/analisis/${ultimoEquipo}`} aria-current={seccion === "analisis" ? "page" : undefined}>Análisis</a>
          <a className="tecla" href="#/razonamiento" aria-current={seccion === "razonamiento" ? "page" : undefined}>Razonamiento</a>
        </nav>
        <form className="busca" onSubmit={buscar} role="search">
          <input id="buscar" name="q" placeholder="Nombre o número" aria-label="Buscar especie" autoComplete="off" aria-busy={buscando} />
          <kbd aria-hidden="true">/</kbd>
        </form>
      </header>
      {aviso && <p className="aviso-busca" role="status">{aviso}</p>}

      <div className="bisel">
        <main id="principal" className="lcd" tabIndex={-1} ref={principal}>
          {m ? <Ficha id={Number(m[1])} /> : seccion === "consultas" ? <Consultas />
            : seccion === "equipos" ? <Equipos id={me?.[2] ?? null} onCambio={() => setVersionEq((v) => v + 1)} />
            : seccion === "analisis" ? <Analisis id={me?.[2] ?? null} version={versionEq} /> : seccion === "razonamiento" ? <Razonamiento /> : <Pokedex />}
        </main>
      </div>

      <footer className="botonera">
        <div className="cruz" role="group" aria-label="Cruceta">
          <button className="u" aria-label="Arriba" onClick={() => pulsar("ArrowUp")}>▲</button>
          <button className="l" aria-label="Anterior" onClick={() => pulsar("ArrowLeft")}>◀</button>
          <span aria-hidden="true" />
          <button className="r" aria-label="Siguiente" onClick={() => pulsar("ArrowRight")}>▶</button>
          <button className="d" aria-label="Abajo" onClick={() => pulsar("ArrowDown")}>▼</button>
        </div>
        <p className="ayuda"><b>◀ ▶</b> anterior / siguiente · <b>A</b> abrir o ejecutar · <b>B</b> volver · <b>/</b> buscar</p>
        <div className="leyenda-f" role="group" aria-label="Fuentes de datos">
          <span><i style={{ background: "var(--f-propio)", boxShadow: "0 0 0 2px #fff" }} />propio</span>
          <span><i style={{ background: "var(--f-pokeapi)" }} />pokeapi</span>
          <span><i style={{ background: "var(--f-inferido)" }} />inferido</span>
          <span><i style={{ background: "var(--f-wikidata)" }} />wikidata</span>
          <span><i style={{ background: "var(--f-vivo)" }} />en vivo</span>
        </div>
        <div className="ab">
          <label>Volver <button aria-label="B: volver" onClick={() => pulsar("b")}>B</button></label>
          <label>Abrir <button aria-label="A: abrir o ejecutar" onClick={() => pulsar("a")}>A</button></label>
        </div>
      </footer>
    </>
  );
}
