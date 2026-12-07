import { ponerLuces } from "./ui";

export class ErrorApi extends Error {
  constructor(public estado: number, mensaje: string) { super(mensaje); }
}

async function pedir<T>(url: string, init?: RequestInit): Promise<T> {
  let r: Response;
  try { r = await fetch(url, init); } catch { ponerLuces({ grafo: false, error: true }); throw new ErrorApi(0, "No se pudo contactar con la API."); }
  ponerLuces({ grafo: r.status !== 502 && r.status !== 503, error: r.status >= 500 });
  if (!r.ok) {
    let d = `Error ${r.status}`;
    try { const j = await r.json(); if (typeof j.detail === "string") d = j.detail; } catch { /* sin cuerpo */ }
    throw new ErrorApi(r.status, d);
  }
  return r.json() as Promise<T>;
}

export interface Resumen { id: number; nombre: string; generacion: string; tipos: string[] }
export interface Listado { total: number; desde: number; limite: number; items: Resumen[] }
export interface Variedad {
  nombre: string; altura?: number; peso?: number; psBase: number; ataqueBase: number; defensaBase: number;
  ataqueEspBase: number; defensaEspBase: number; velocidadBase: number; tipos: string[]; habilidades: string[];
}
export interface Ficha {
  id: number;
  grafo: {
    defensa: { tipo: string; nombre: string; multiplicador: number }[];
    fuente: string; nombre: string; generacion: string; esLegendaria: boolean; esMitica: boolean; esBebe: boolean;
    variedades: string[]; habilidadOculta: string[]; evolucionaA: string[]; wikidata?: string;
    variedadPorDefecto: Variedad | null;
  };
  pokeapi: { fuente: string; sprite: string | null; artwork: string | null; textoPokedex: string | null } | null;
  aviso: string | null;
}
export interface Procedencia { id: number; grafos: Record<string, { s: string; p: string; o: string }[]> }
export interface Equipo { id: string; nombre: string; miembros: number }
export interface Consulta {
  nombre: string; cabecera: string; codigo: string; tipo: "select" | "ask" | "construct" | string;
  ejecutable: boolean; usaEquipo: boolean;
}
export interface Resultado {
  nombre: string; tipo: string; equipo: string | null; columnas?: string[]; filas?: Record<string, unknown>[];
  total?: number; resultado?: boolean; turtle?: string; aviso?: string;
}

export const api = {
  especies: (q: URLSearchParams) => pedir<Listado>(`/especies?${q}`),
  ficha: (id: number) => pedir<Ficha>(`/especies/${id}`),
  procedencia: (id: number) => pedir<Procedencia>(`/procedencia/${id}`),
  equipos: () => pedir<Equipo[]>("/equipos"),
  consultas: () => pedir<Consulta[]>("/consultas"),
  ejecutar: (nombre: string, equipo?: string) =>
    pedir<Resultado>(`/consultas/${encodeURIComponent(nombre)}${equipo ? `?equipo=${encodeURIComponent(equipo)}` : ""}`,
      { method: "POST" }),
};
