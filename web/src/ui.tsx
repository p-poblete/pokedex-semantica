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

export type Fuente = "propio" | "pokeapi" | "inferido" | "wikidata" | "vivo" | "mov";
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
