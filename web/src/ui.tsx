import { useEffect, useSyncExternalStore } from "react";

export const TIPOS: Record<string, string> = {
  normal: "#9fa19f", fuego: "#e62829", agua: "#2980ef", planta: "#3fa129", electrico: "#fac000", hielo: "#3dcef3",
  lucha: "#ff8000", veneno: "#9141cb", tierra: "#915121", volador: "#81b9ef", psiquico: "#ef4179", bicho: "#91a119",
  roca: "#afa981", fantasma: "#704170", dragon: "#5060e1", siniestro: "#624d4e", acero: "#60a1b8", hada: "#ef70ef",
};
export const slug = (t: string) => t.normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();

function luminancia(h: string) {
  const c = [1, 3, 5].map((i) => { const v = parseInt(h.slice(i, i + 2), 16) / 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; });
  return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2];
}
export const colorTipo = (t: string) => TIPOS[slug(t)] ?? "#9fa19f";
export const tintaTipo = (t: string) => (luminancia(colorTipo(t)) > 0.3 ? "#161314" : "#fff");

export function Chip({ t }: { t: string }) {
  return <span className="tipo" style={{ background: colorTipo(t), color: tintaTipo(t) }}>{t}</span>;
}

const SPRITES = "https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon";
export const sprite = (n: number) => `${SPRITES}/${n}.png`;
export const ilustracion = (n: number) => `${SPRITES}/other/official-artwork/${n}.png`;

// Iconos de trazo (24×24); siempre acompañan a un texto, así que son decorativos.
const ICONOS = {
  pokedex: "M3 5h7v14H3zM14 5h7v6h-7zM14 15h7v4h-7z",
  ficha: "M6 3h9l4 4v14H6zM15 3v4h4M9 12h7M9 16h5",
  equipos: "M9 11a3 3 0 1 0 0-6 3 3 0 0 0 0 6zM3 20c0-3.3 2.7-6 6-6s6 2.7 6 6M16 5a3 3 0 0 1 0 6M18 14c2 .6 3 3 3 6",
  razonamiento: "M5 6h4v4H5zM15 6h4v4h-4zM10 16h4v4h-4zM9 8h6M7 10l5 6M17 10l-5 6",
  consultas: "M8 7l-5 5 5 5M16 7l5 5-5 5M14 4l-4 16",
  editar: "M4 20h4L19 9l-4-4L4 16zM13 7l4 4",
  borrar: "M4 7h16M10 11v6M14 11v6M6 7l1 13h10l1-13M9 7V4h6v3",
  mas: "M12 5v14M5 12h14",
  duplicar: "M8 8h12v12H8zM4 16V4h12",
  copiar: "M9 9h11v11H9zM5 15H4V4h11v1",
  ejecutar: "M7 4l13 8-13 8z",
  descargar: "M12 4v11M7 10l5 5 5-5M5 20h14",
  ver: "M2 12s4-7 10-7 10 7 10 7-4 7-10 7S2 12 2 12zM12 15a3 3 0 1 0 0-6 3 3 0 0 0 0 6z",
  limpiar: "M6 6l12 12M18 6L6 18",
  guardar: "M5 12l5 5L20 7",
  filtros: "M3 5h18l-7 8v6l-4 2v-8z",
};
export type NombreIcono = keyof typeof ICONOS;
export function Icono({ n }: { n: NombreIcono }) {
  return <svg className="ico" viewBox="0 0 24 24" width="16" height="16" aria-hidden="true" focusable="false"
    fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d={ICONOS[n]} /></svg>;
}

export type Fuente ="propio" | "pokeapi" | "inferido" | "wikidata" | "vivo" | "mov";
export function Fuentes({ de, children }: { de: Fuente[]; children: React.ReactNode }) {
  return (
    <span className="fuente">
      {de.map((f) => <i key={f} className={f === "vivo" ? "vivo-pulso" : undefined} style={{ background: `var(--f-${f})` }} aria-hidden="true" />)}
      {children}
    </span>
  );
}

// ── Estado real que pintan las luces de la carcasa ──────────────────────────
export interface EstadoLuces { grafo: boolean; pokeapi: "consultando" | "ok" | "caida" | null; error: boolean }
let luces: EstadoLuces = { grafo: true, pokeapi: null, error: false };
const subs = new Set<() => void>();
export function ponerLuces(p: Partial<EstadoLuces>) {
  luces = { ...luces, ...p };
  subs.forEach((f) => f());
}
export const useLuces = () => useSyncExternalStore((f) => { subs.add(f); return () => { subs.delete(f); }; }, () => luces);

// ── Mando: teclas del teclado y de la botonera hacia la vista activa ────────
export type Tecla = "ArrowLeft" | "ArrowRight" | "ArrowUp" | "ArrowDown" | "a" | "b";
export const pulsar = (k: Tecla) => window.dispatchEvent(new CustomEvent<Tecla>("mando", { detail: k }));
export function useMando(fn: (k: Tecla) => void) {
  useEffect(() => {
    const h = (e: Event) => fn((e as CustomEvent<Tecla>).detail);
    window.addEventListener("mando", h);
    return () => window.removeEventListener("mando", h);
  });
}
