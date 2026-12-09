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
    try { const j = await r.json(); if (typeof j.detail === "string") d = j.detail;
      else if (Array.isArray(j.detail)) d = j.detail.map((x: { loc?: unknown[]; msg?: string }) => `${(x.loc ?? []).slice(1).join(".")}: ${x.msg}`).join("; "); } catch { /* sin cuerpo */ }
    throw new ErrorApi(r.status, d);
  }
  if (r.status === 204) return undefined as T;
  if ((r.headers.get("content-type") ?? "").startsWith("text/turtle")) return r.text() as Promise<T>;
  return r.json() as Promise<T>;
}

const JSON_ = (metodo: string, cuerpo?: unknown): RequestInit =>
  ({ method: metodo, headers: { "Content-Type": "application/json" }, body: cuerpo === undefined ? undefined : JSON.stringify(cuerpo) });

export interface Resumen { id: number; nombre: string; generacion: string; tipos: string[] }
export interface Listado { total: number; desde: number; limite: number; items: Resumen[] }
export interface Variedad {
  nombre: string; altura?: number; peso?: number; psBase: number; ataqueBase: number; defensaBase: number;
  ataqueEspBase: number; defensaEspBase: number; velocidadBase: number; tipos: string[]; habilidades: string[];
}
export interface HabilidadInfo { id: string; nombre: string; descripcion: string | null; oculta: boolean }
export interface DetalleVariedad {
  id: string; nombre: string; idPokeApi: number | null; especie: { id: number; nombre: string };
  altura: number | null; peso: number | null; tipos: string[]; habilidades: HabilidadInfo[];
  psBase: number; ataqueBase: number; defensaBase: number; ataqueEspBase: number; defensaEspBase: number; velocidadBase: number;
}
export interface Ficha {
  id: number;
  grafo: {
    defensa: { tipo: string; nombre: string; multiplicador: number }[];
    fuente: string; nombre: string; generacion: string; esLegendaria: boolean; esMitica: boolean; esBebe: boolean;
    variedades: string[]; habilidadOculta: string[]; evolucionaA: string[]; wikidata?: string; cadena: PasoEvolucion[];
    megas: { especie: number; id: string; nombre: string; idPokeApi: number | null }[];
    formas: { id: string; nombre: string; idPokeApi: number | null; porDefecto: boolean }[];
    habilidadesInfo: HabilidadInfo[];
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

export const STATS = ["ps", "ataque", "defensa", "ataqueEsp", "defensaEsp", "velocidad"] as const;
export type Stat = (typeof STATS)[number];
export interface MiembroIn {
  variedad: string; mote: string | null; nivel: number; naturaleza: string | null; habilidad: string | null; objeto: string | null;
  movimientos: string[]; iv: Record<string, number>; ev: Record<string, number>;
}
export interface Miembro {
  id: string; mote: string | null; variedadId: string; nombre: string; numero: number | null; nivel: number; naturaleza: string | null; naturalezaId: string | null;
  habilidad: string | null; objeto: string | null; movimientos: string[]; tipos: string[]; nombres: Record<string, string>;
  iv: Record<Stat, number>; ev: Record<Stat, number>; estadisticas: Record<Stat, number>;
}
export interface EquipoDetalle { id: string; nombre: string; miembros: Miembro[] }
export interface Opcion { id: string; nombre: string }
export interface Catalogo { variedades: Opcion[]; naturalezas: Opcion[]; objetos: Opcion[] }
export interface OpcionesVariedad { variedad: string; habilidades: (Opcion & { oculta: boolean })[]; movimientos: Opcion[] }
export interface FilaDefensiva {
  tipo: string; nombre: string; multiplicadores: { miembro: string; multiplicador: number }[];
  debiles: number; resistentes: number; inmunes: number; compartida: boolean;
}
export interface Analisis {
  equipo: string; miembros: Miembro[]; defensiva: FilaDefensiva[]; debilidadesCompartidas: string[];
  ofensiva: { defensor: string; nombre: string; movimientos: number; cuales: string }[];
}
export interface Sugerencias {
  equipo: string; mensaje: string | null;
  sugerencias: { id: number; nombre: string; cubiertas: number; cubre: string; total: number }[];
}
export interface Razonamiento {
  triplesPorGrafo: Record<string, number>;
  ejemplos: { deduccion: string; afirmado: { triples: number; ejemplo?: string }; inferido: { triples: number; ejemplo?: string } }[];
}
const e = encodeURIComponent;

export const api = {
  catalogo: () => pedir<Catalogo>("/catalogo"),
  variedad: (id: string) => pedir<DetalleVariedad>(`/variedades/${e(id)}`),
  opcionesVariedad: (id: string) => pedir<OpcionesVariedad>(`/variedades/${e(id)}/opciones`),
  equipo: (id: string) => pedir<EquipoDetalle>(`/equipos/${e(id)}`),
  crearEquipo: (nombre: string) => pedir<EquipoDetalle>("/equipos", JSON_("POST", { nombre })),
  renombrarEquipo: (id: string, nombre: string) => pedir<EquipoDetalle>(`/equipos/${e(id)}`, JSON_("PUT", { nombre })),
  borrarEquipo: (id: string) => pedir<void>(`/equipos/${e(id)}`, { method: "DELETE" }),
  duplicarEquipo: (id: string) => pedir<EquipoDetalle>(`/equipos/${e(id)}/duplicar`, JSON_("POST")),
  anadirMiembro: (id: string, m: MiembroIn) => pedir<unknown>(`/equipos/${e(id)}/miembros`, JSON_("POST", m)),
  editarMiembro: (id: string, mid: string, m: MiembroIn) => pedir<unknown>(`/equipos/${e(id)}/miembros/${e(mid)}`, JSON_("PUT", m)),
  borrarMiembro: (id: string, mid: string) => pedir<void>(`/equipos/${e(id)}/miembros/${e(mid)}`, { method: "DELETE" }),
  analisis: (id: string) => pedir<Analisis>(`/equipos/${e(id)}/analisis`),
  sugerencias: (id: string) => pedir<Sugerencias>(`/equipos/${e(id)}/sugerencias`),
  exportar: (id: string) => pedir<string>(`/equipos/${e(id)}/export`),
  especies: (q: URLSearchParams) => pedir<Listado>(`/especies?${q}`),
  ficha: (id: number) => pedir<Ficha>(`/especies/${id}`),
  procedencia: (id: number) => pedir<Procedencia>(`/procedencia/${id}`),
  razonamiento: () => pedir<Razonamiento>("/razonamiento"),
  equipos: () => pedir<Equipo[]>("/equipos"),
  consultas: () => pedir<Consulta[]>("/consultas"),
  ejecutar: (nombre: string, equipo?: string) =>
    pedir<Resultado>(`/consultas/${encodeURIComponent(nombre)}${equipo ? `?equipo=${encodeURIComponent(equipo)}` : ""}`,
      { method: "POST" }),
};
export interface PasoEvolucion {
  desde: { id: number; nombre: string }; hacia: { id: number; nombre: string };
  nivel: number | null; objeto: string | null; disparador: string | null;
}
