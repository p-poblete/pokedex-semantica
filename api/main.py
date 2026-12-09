"""API de la Pokédex semántica: lectura (corte 3) y escritura de equipos de usuario (corte 5a)."""
import logging
from typing import Literal

from pydantic import BaseModel, Field
from fastapi import FastAPI, HTTPException, Path, Query
from fastapi.responses import JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from rdflib import Literal as Lit
from rdflib import URIRef

from . import calculo, equipos, escritura, pokeapi
from .sparql import (GRAFO, NS, PREFIJOS, RAIZ, ConsultaFallida, FusekiNoDisponible, catalogo, consulta_n,
                     consultar, filas, filas_de, local, parametrizar, partir)

log = logging.getLogger("api")

app = FastAPI(title="Pokédex semántica", version="0.3")

EquipoPath = Path(pattern=equipos.ID_EQUIPO, description="slug del equipo, p. ej. equipo-demo")
EspeciePath = Path(ge=1, le=1025, description="número nacional de la Pokédex")


@app.exception_handler(FusekiNoDisponible)
def _sin_fuseki(_, e):
    return JSONResponse({"detail": "Fuseki no disponible"}, status_code=503)


@app.exception_handler(ConsultaFallida)
def _fallo(_, e):
    log.warning("consulta fallida: %s", e)  # el detalle de Fuseki queda en el log, no en la respuesta
    return JSONResponse({"detail": "La consulta falló en el triple store"}, status_code=502)


@app.exception_handler(escritura.ErrorValidacion)
def _invalido(_, e):
    return JSONResponse({"detail": str(e)}, status_code=422)


@app.exception_handler(escritura.Conflicto)
def _conflicto(_, e):
    return JSONResponse({"detail": str(e)}, status_code=409)


@app.exception_handler(equipos.IdInvalido)
def _id_invalido(_, e):
    return JSONResponse({"detail": str(e)}, status_code=400)


def equipo_existente(id_: str) -> str:
    if not equipos.existe(id_):
        raise HTTPException(404, f"No existe el equipo «{id_}»")
    return id_


def tipo_valido(texto: str | None) -> str | None:
    if texto is None:
        return None
    slug = calculo.slug_tipo(texto)
    if slug is None:
        raise HTTPException(400, f"Tipo no válido: use uno de {', '.join(calculo.TIPOS)}")
    return slug


# --- Especies -----------------------------------------------------------------------------------

_CLASES = {"legendaria": "esLegendaria", "mitica": "esMitica", "bebe": "esBebe"}
_NO_DEBIL = """{ SELECT ?var WHERE { { SELECT ?var (SUM(?ex) AS ?suma) (MAX(?inm) AS ?inmune) WHERE {
    { SELECT DISTINCT ?var ?def ?ex ?inm WHERE { VALUES ?atkF { :tipo-agua } ?esp :variedadPorDefecto ?var . ?var :esDeTipo ?def .
      BIND(IF(EXISTS { ?def :inmuneContra ?atkF }, 1, 0) AS ?inm)
      BIND(IF(EXISTS { ?def :debilContra ?atkF }, 1, IF(EXISTS { ?def :resistenteContra ?atkF }, -1, 0)) AS ?ex) } }
  } GROUP BY ?var } FILTER(?inmune = 1 || ?suma <= 0) } }"""


@app.get("/especies")
def listar_especies(tipo: str | None = None, gen: int | None = Query(None, ge=1, le=9),
                    clase: Literal["legendaria", "mitica", "bebe"] | None = None, noDebilA: str | None = None,
                    limite: int = Query(100, ge=1, le=1025), desde: int = Query(0, ge=0, le=1025)):
    tipo, no_debil = tipo_valido(tipo), tipo_valido(noDebilA)
    q, val = "", {}
    if tipo:
        q += "?var :esDeTipo ?tipoF . VALUES ?tipoF { :tipo-agua }\n"
        val["tipoF"] = URIRef(f"{NS}tipo-{tipo}")
    if gen:
        q += "?esp :debutaEn ?genF . VALUES ?genF { :generacion-1 }\n"
        val["genF"] = URIRef(f"{NS}generacion-{gen}")
    if clase:
        q += f"?esp :{_CLASES[clase]} true .\n"
    if no_debil:
        q += _NO_DEBIL
        val["atkF"] = URIRef(f"{NS}tipo-{no_debil}")
    sel = PREFIJOS + f"""SELECT ?id ?nombre ?generacion (GROUP_CONCAT(DISTINCT ?tn; separator="|") AS ?tipos)
        WHERE {{ ?esp :idNacional ?id ; :nombre ?nombre ; :debutaEn ?g ; :variedadPorDefecto ?var .
          ?g :nombre ?generacion . ?var :esDeTipo ?t . ?t :nombre ?tn . {q} }}
        GROUP BY ?id ?nombre ?generacion ORDER BY ?id"""
    todas = filas(parametrizar(sel, **val))
    for f in todas:
        f["tipos"] = partir(f["tipos"])
    return {"total": len(todas), "desde": desde, "limite": limite, "items": todas[desde:desde + limite]}


_VARIEDAD = PREFIJOS + """SELECT ?nombre ?altura ?peso ?psBase ?ataqueBase ?defensaBase ?ataqueEspBase ?defensaEspBase ?velocidadBase
    (GROUP_CONCAT(DISTINCT ?tn; separator="|") AS ?tipos) (GROUP_CONCAT(DISTINCT ?hn; separator="|") AS ?habilidades)
    WHERE { VALUES ?id { 1 } ?esp :idNacional ?id ; :variedadPorDefecto ?var . ?var :nombre ?nombre ;
      :psBase ?psBase ; :ataqueBase ?ataqueBase ; :defensaBase ?defensaBase ;
      :ataqueEspBase ?ataqueEspBase ; :defensaEspBase ?defensaEspBase ; :velocidadBase ?velocidadBase .
      OPTIONAL { ?var :altura ?altura } OPTIONAL { ?var :peso ?peso }
      OPTIONAL { ?var :esDeTipo ?t . ?t :nombre ?tn } OPTIONAL { ?var :tieneHabilidad ?h . ?h :nombre ?hn } }
    GROUP BY ?nombre ?altura ?peso ?psBase ?ataqueBase ?defensaBase ?ataqueEspBase ?defensaEspBase ?velocidadBase"""


# Cadena evolutiva completa de la familia: se sube por :hacia hasta la raíz y se recorren
# todos los nodos :Evolucion que cuelgan de ella (desde → hacia, con nivel, objeto y disparador).
_CADENA = PREFIJOS + """SELECT ?desdeId ?desdeNom ?haciaId ?haciaNom ?nivel ?objeto ?disparador
    WHERE { VALUES ?id { 1 } ?esp :idNacional ?id .
      ?raiz (^:desde/:hacia)* ?esp . FILTER NOT EXISTS { ?r0 :hacia ?raiz }
      ?raiz (^:desde/:hacia)* ?a . ?e :desde ?a ; :hacia ?b .
      ?a :idNacional ?desdeId ; :nombre ?desdeNom . ?b :idNacional ?haciaId ; :nombre ?haciaNom .
      OPTIONAL { ?e :nivelMinimo ?nivel }
      OPTIONAL { ?e :requiereObjeto ?o . ?o :nombre ?objeto }
      OPTIONAL { ?e :disparador ?d . OPTIONAL { ?d :nombre ?dEs FILTER(lang(?dEs) = "es") } OPTIONAL { ?d :nombre ?dOtro } }
      BIND(COALESCE(?dEs, ?dOtro) AS ?disparador) }
    ORDER BY ?desdeId ?haciaId"""


# Megaevoluciones de toda la familia (variedades -mega, -mega-x, -mega-y de cada etapa).
_MEGAS = PREFIJOS + """SELECT DISTINCT ?espId ?v ?nombre ?pid
    WHERE { VALUES ?id { 1 } ?esp :idNacional ?id .
      ?raiz (^:desde/:hacia)* ?esp . FILTER NOT EXISTS { ?r0 :hacia ?raiz }
      ?raiz (^:desde/:hacia)* ?a . ?a :idNacional ?espId ; :tieneVariedad ?v . ?v :nombre ?nombre .
      FILTER(REGEX(STR(?v), "-mega(-[xy])?$")) OPTIONAL { ?v :idPokeApi ?pid } }
    ORDER BY ?espId ?v"""

# Formas de la especie, con su id para abrir cada una.
_FORMAS = PREFIJOS + """SELECT ?v ?nombre ?pid ?defecto
    WHERE { VALUES ?id { 1 } ?esp :idNacional ?id ; :tieneVariedad ?v . ?v :nombre ?nombre .
      OPTIONAL { ?v :idPokeApi ?pid } BIND(EXISTS { ?esp :variedadPorDefecto ?v } AS ?defecto) }
    ORDER BY DESC(?defecto) ?v"""


def habilidades_de(v: URIRef) -> list[dict]:
    """Habilidades normales y ocultas de una variedad, con su descripción (en español si la hay)."""
    q = PREFIJOS + parametrizar("""SELECT ?h (SAMPLE(?n) AS ?nombre) (SAMPLE(?d) AS ?descripcion) (MAX(?o) AS ?oculta)
        WHERE { VALUES ?v { :x } { ?v :tieneHabilidad ?h BIND(0 AS ?o) } UNION { ?v :tieneHabilidadOculta ?h BIND(1 AS ?o) }
          ?h :nombre ?n . OPTIONAL { ?h :descripcion ?d } }
        GROUP BY ?h ORDER BY ?oculta ?nombre""", v=v)
    return [{"id": local(f["h"]), "nombre": f["nombre"], "descripcion": f.get("descripcion"), "oculta": bool(f["oculta"])}
            for f in filas(q)]


def cadena_evolutiva(n: Lit) -> list[dict]:
    pasos: dict[tuple, dict] = {}
    for f in filas(parametrizar(_CADENA, id=n)):  # varios nombres (es/en) dan filas repetidas: una por paso
        pasos.setdefault((f["desdeId"], f["haciaId"]), {
            "desde": {"id": f["desdeId"], "nombre": f["desdeNom"]}, "hacia": {"id": f["haciaId"], "nombre": f["haciaNom"]},
            "nivel": f.get("nivel"), "objeto": f.get("objeto"), "disparador": f.get("disparador")})
    return list(pasos.values())


@app.get("/especies/{id}")
def ficha(id: int = EspeciePath):
    n = Lit(id)
    base = filas(parametrizar(consulta_n(2).codigo, id=n))
    if not base:
        raise HTTPException(404, f"No existe la especie {id}")
    ficha_ = base[0]
    for k in ("variedades", "habilidadOculta", "evolucionaA"):
        ficha_[k] = [x.strip() for x in partir(ficha_.get(k))]
    var = filas(parametrizar(_VARIEDAD, id=n))
    for v in var[:1]:
        for k in ("tipos", "habilidades"):
            v[k] = partir(v[k])
    defensa = []
    if var:
        tabla, nombres = equipos.tabla_tipos()
        slugs = [s for s in map(calculo.slug_tipo, var[0]["tipos"]) if s]
        defensa = [{"tipo": t, "nombre": nombres.get(t, t),
                    "multiplicador": calculo.multiplicador(slugs, t, tabla)} for t in calculo.TIPOS]
    defecto = filas(PREFIJOS + parametrizar("SELECT ?v WHERE { VALUES ?id { 1 } ?e :idNacional ?id ; :variedadPorDefecto ?v }", id=n))
    vivo, aviso = pokeapi.en_vivo(id)
    return {
        "id": id,
        "grafo": {"fuente": "Grafo de conocimiento (Fuseki: grafos propio, pokeapi y wikidata)",
                  **ficha_, "variedadPorDefecto": var[0] if var else None, "defensa": defensa,
                  "cadena": cadena_evolutiva(n),
                  "megas": [{"especie": f["espId"], "id": local(f["v"]), "nombre": f["nombre"], "idPokeApi": f.get("pid")}
                            for f in filas(parametrizar(_MEGAS, id=n))],
                  "formas": [{"id": local(f["v"]), "nombre": f["nombre"], "idPokeApi": f.get("pid"), "porDefecto": bool(f["defecto"])}
                             for f in filas(parametrizar(_FORMAS, id=n))],
                  "habilidadesInfo": habilidades_de(URIRef(NS + local(defecto[0]["v"]))) if defecto else []},
        "pokeapi": vivo,
        "aviso": aviso,
    }


# --- Equipos ------------------------------------------------------------------------------------

@app.get("/equipos")
def listar_equipos():
    return equipos.listar()


@app.get("/equipos/{id}")
def equipo(id: str = EquipoPath):
    equipo_existente(id)
    nombre = next((e["nombre"] for e in equipos.listar() if e["id"] == id), id)
    return {"id": id, "nombre": nombre, "miembros": equipos.miembros(id)}


@app.get("/equipos/{id}/analisis")
def analisis(id: str = EquipoPath):
    return equipos.analisis(equipo_existente(id))


@app.get("/equipos/{id}/sugerencias")
def sugerencias(id: str = EquipoPath):
    return equipos.sugerencias(equipo_existente(id))


@app.get("/equipos/{id}/export")
def exportar(id: str = EquipoPath):
    q = parametrizar(consulta_n(8).codigo, equipo=equipos.iri(equipo_existente(id)))
    return Response(consultar(q, aceptar="text/turtle").text, media_type="text/turtle")


# --- Catálogos para el formulario de miembros (corte 5b) ----------------------------------------

@app.get("/catalogo")
def catalogo_formulario():
    """Variedades, naturalezas y objetos equipables, con id local y nombre."""
    def lista(clase: str) -> list[dict]:
        q = PREFIJOS + f"SELECT ?x ?n WHERE {{ ?x a :{clase} ; :nombre ?n }} ORDER BY ?n"
        return [{"id": local(f["x"]), "nombre": f["n"]} for f in filas(q)]
    return {"variedades": lista("Variedad"), "naturalezas": lista("Naturaleza"), "objetos": lista("ObjetoEquipable")}


_DETALLE_VARIEDAD = PREFIJOS + """SELECT ?nombre ?pid ?altura ?peso ?espId ?espNom ?psBase ?ataqueBase ?defensaBase
      ?ataqueEspBase ?defensaEspBase ?velocidadBase (GROUP_CONCAT(DISTINCT ?tn; separator="|") AS ?tipos)
    WHERE { VALUES ?v { :x } ?v a :Variedad ; :nombre ?nombre .
      ?esp :tieneVariedad ?v ; :idNacional ?espId ; :nombre ?espNom .
      OPTIONAL { ?v :idPokeApi ?pid } OPTIONAL { ?v :altura ?altura } OPTIONAL { ?v :peso ?peso }
      OPTIONAL { ?v :psBase ?psBase ; :ataqueBase ?ataqueBase ; :defensaBase ?defensaBase ;
                    :ataqueEspBase ?ataqueEspBase ; :defensaEspBase ?defensaEspBase ; :velocidadBase ?velocidadBase }
      OPTIONAL { ?v :esDeTipo ?t . ?t :nombre ?tn } }
    GROUP BY ?nombre ?pid ?altura ?peso ?espId ?espNom ?psBase ?ataqueBase ?defensaBase ?ataqueEspBase ?defensaEspBase ?velocidadBase"""


@app.get("/variedades/{id}")
def variedad(id: str = Path(pattern=r"^variedad-[a-z0-9_-]{1,70}$", description="p. ej. variedad-charizard-mega-x")):
    """Cuadro de una variedad o forma: tipos, estadísticas base y habilidades con descripción."""
    v = URIRef(NS + id)
    f = filas(PREFIJOS + parametrizar(_DETALLE_VARIEDAD, v=v))
    if not f:
        raise HTTPException(404, f"No existe la variedad «{id}»")
    f = f[0]
    stats = ("psBase", "ataqueBase", "defensaBase", "ataqueEspBase", "defensaEspBase", "velocidadBase")
    return {"id": id, "nombre": f["nombre"], "idPokeApi": f.get("pid"), "especie": {"id": f["espId"], "nombre": f["espNom"]},
            "altura": f.get("altura"), "peso": f.get("peso"), "tipos": partir(f.get("tipos")),
            **{k: f.get(k) for k in stats}, "habilidades": habilidades_de(v)}


@app.get("/variedades/{id}/opciones")
def opciones_variedad(id: str = Path(pattern=r"^variedad-[a-z0-9_-]{1,70}$", description="p. ej. variedad-charizard")):
    """Habilidades (normales y ocultas) y movimientos aprendibles de una variedad."""
    v = URIRef(NS + id)
    if not filas(PREFIJOS + parametrizar("SELECT ?v WHERE { VALUES ?v { :x } ?v a :Variedad }", v=v)):
        raise HTTPException(404, f"No existe la variedad «{id}»")
    hab = filas(PREFIJOS + parametrizar(
        "SELECT ?h ?n ?o WHERE { VALUES ?v { :x } { ?v :tieneHabilidad ?h BIND(false AS ?o) } "
        "UNION { ?v :tieneHabilidadOculta ?h BIND(true AS ?o) } ?h :nombre ?n } ORDER BY ?o ?n", v=v))
    movs = escritura.movimientos_aprendibles(id)
    nombres = {local(f["m"]): f["n"] for f in filas(PREFIJOS + parametrizar(
        "SELECT ?m ?n WHERE { VALUES ?v { :x } { ?v :aprendeMovimiento ?m } UNION "
        "{ FILTER NOT EXISTS { ?v :aprendeMovimiento ?y } ?e :tieneVariedad ?v ; :variedadPorDefecto ?d . ?d :aprendeMovimiento ?m } "
        "?m :nombre ?n }", v=v))}
    return {"variedad": id,
            "habilidades": [{"id": local(f["h"]), "nombre": f["n"], "oculta": bool(f["o"])} for f in hab],
            "movimientos": sorted(({"id": m, "nombre": nombres.get(m, m)} for m in movs), key=lambda x: x["nombre"])}


# --- Escritura de equipos de usuario (corte 5a) -------------------------------------------------
# Las reglas de §3.1 las aplica escritura.py (422); los equipos de ejemplo responden 409.

class MiembroIn(BaseModel):
    variedad: str = Field(description="IRI local de la variedad, p. ej. variedad-charizard")
    mote: str | None = None
    nivel: int = 50
    naturaleza: str | None = Field(None, description="p. ej. naturaleza-adamant")
    habilidad: str | None = Field(None, description="p. ej. habilidad-blaze")
    objeto: str | None = Field(None, description="p. ej. objeto-leftovers")
    movimientos: list[str] = []
    iv: dict[str, int] = Field({}, description="por estadística (ps, ataque, defensa, ataqueEsp, defensaEsp, velocidad); por defecto 31")
    ev: dict[str, int] = Field({}, description="por estadística; por defecto 0")


class EquipoIn(BaseModel):
    nombre: str
    id: str | None = Field(None, description="opcional; si falta se genera a partir del nombre")
    miembros: list[MiembroIn] = []


class EquipoRenombrar(BaseModel):
    nombre: str


class Duplicar(BaseModel):
    nombre: str | None = None


def equipo_editable(id_: str) -> str:
    equipo_existente(id_)
    escritura.comprobar_editable(id_)
    return id_


def miembro_existente(id_: str, mid: str) -> str:
    if not escritura.existe_miembro(id_, mid):
        raise HTTPException(404, f"El equipo «{id_}» no tiene el miembro «{mid}»")
    return mid


MiembroPath = Path(pattern=r"^[a-z0-9][a-z0-9_-]{0,79}$", description="id del miembro, p. ej. miembro-mi-equipo-1")


def _detalle(id_: str) -> dict:
    return equipo(id_)


@app.post("/equipos", status_code=201)
def crear_equipo(cuerpo: EquipoIn):
    id_ = escritura.crear_equipo(cuerpo.nombre, [m.model_dump() for m in cuerpo.miembros], cuerpo.id, equipos.existe)
    return _detalle(id_)


@app.put("/equipos/{id}")
def renombrar_equipo(cuerpo: EquipoRenombrar, id: str = EquipoPath):
    escritura.renombrar_equipo(equipo_editable(id), cuerpo.nombre)
    return _detalle(id)


@app.delete("/equipos/{id}", status_code=204)
def borrar_equipo(id: str = EquipoPath):
    escritura.borrar_equipo(equipo_editable(id))


@app.post("/equipos/{id}/duplicar", status_code=201)
def duplicar_equipo(cuerpo: Duplicar | None = None, id: str = EquipoPath):
    return _detalle(escritura.duplicar(equipo_existente(id), cuerpo.nombre if cuerpo else None))


@app.post("/equipos/{id}/miembros", status_code=201)
def anadir_miembro(cuerpo: MiembroIn, id: str = EquipoPath):
    mid = escritura.anadir_miembro(equipo_editable(id), cuerpo.model_dump())
    return {"id": mid, "equipo": _detalle(id)}


@app.put("/equipos/{id}/miembros/{mid}")
def reemplazar_miembro(cuerpo: MiembroIn, id: str = EquipoPath, mid: str = MiembroPath):
    equipo_editable(id)
    escritura.reemplazar_miembro(id, miembro_existente(id, mid), cuerpo.model_dump())
    return _detalle(id)


@app.delete("/equipos/{id}/miembros/{mid}", status_code=204)
def borrar_miembro(id: str = EquipoPath, mid: str = MiembroPath):
    equipo_editable(id)
    escritura.borrar_miembro(id, miembro_existente(id, mid))


# --- Razonamiento y procedencia -----------------------------------------------------------------

_EJEMPLOS = {
    "EspecieLegendaria (clase definida)": "?s a :EspecieLegendaria",
    "EspecieMitica (clase definida)": "?s a :EspecieMitica",
    "MovimientoEspecial (clase definida)": "?s a :MovimientoEspecial",
    "evolucionaA (cadena transitiva)": "?s :evolucionaA ?o",
    "schema:Person (alineación)": "?s a schema:Person",
    "schema:name (equivalentProperty)": "?s schema:name ?o",
}


@app.get("/razonamiento")
def razonamiento():
    por_grafo = {local(f["g"].removeprefix(GRAFO)): f["n"] for f in filas(
        "SELECT ?g (COUNT(*) AS ?n) WHERE { GRAPH ?g { ?s ?p ?o } } GROUP BY ?g")}
    ejemplos = []
    for nombre, patron in _EJEMPLOS.items():
        r = {"afirmado": {"triples": 0}, "inferido": {"triples": 0}}
        for f in filas(PREFIJOS + f"""SELECT ?inf (COUNT(*) AS ?n) (SAMPLE(?s) AS ?ejemplo)
                WHERE {{ GRAPH ?g {{ {patron} }} BIND(?g = <{GRAFO}inferido> AS ?inf) }} GROUP BY ?inf"""):
            r["inferido" if f["inf"] else "afirmado"] = {"triples": f["n"], "ejemplo": local(f["ejemplo"])}
        ejemplos.append({"deduccion": nombre, **r})
    return {"triplesPorGrafo": por_grafo, "ejemplos": ejemplos}


@app.get("/procedencia/{id}")
def procedencia(id: int = EspeciePath):
    q = PREFIJOS + """SELECT ?g ?s ?p ?o WHERE { VALUES ?id { 1 }
        { ?s :idNacional ?id } UNION { ?e :idNacional ?id ; :tieneVariedad ?s }
        GRAPH ?g { ?s ?p ?o } } ORDER BY ?g ?s ?p ?o LIMIT 1000"""
    grafos: dict[str, list] = {}
    for f in filas(parametrizar(q, id=Lit(id))):
        grafos.setdefault(f["g"].removeprefix(GRAFO), []).append(
            {"s": local(f["s"]), "p": local(f["p"]), "o": local(str(f["o"]))})
    if not grafos:
        raise HTTPException(404, f"No existe la especie {id}")
    return {"id": id, "grafos": grafos}


# --- Catálogo de consultas ----------------------------------------------------------------------

@app.get("/consultas")
def listar_consultas():
    return [{"nombre": c.nombre, "cabecera": c.cabecera, "codigo": c.codigo, "tipo": c.tipo,
             "ejecutable": c.ejecutable, "usaEquipo": c.usa_equipo} for c in catalogo().values()]


@app.post("/consultas/{nombre:path}")
def ejecutar_consulta(nombre: str, equipo: str | None = Query(None, pattern=equipos.ID_EQUIPO)):
    c = catalogo().get(nombre)
    if c is None:
        raise HTTPException(404, "Consulta fuera del catálogo")
    if not c.ejecutable:
        raise HTTPException(405, "Esta consulta (SPARQL Update) solo se muestra; la ejecuta la vista Equipos")
    if equipo is not None and not c.usa_equipo:
        raise HTTPException(400, "Esta consulta no admite el parámetro equipo")
    q, eq = c.codigo, None
    if c.usa_equipo:
        eq = equipo_existente(equipo or "equipo-demo")
        q = parametrizar(q, equipo=equipos.iri(eq))
    salida = {"nombre": c.nombre, "tipo": c.tipo, "equipo": eq}
    try:
        if c.tipo == "construct":
            salida["turtle"] = consultar(q, aceptar="text/turtle").text
        elif c.tipo == "ask":
            salida["resultado"] = consultar(q).json()["boolean"]
        else:
            datos = consultar(q, timeout=20).json()
            salida["columnas"] = datos["head"]["vars"]
            salida["filas"] = filas_de(datos)
            salida["total"] = len(salida["filas"])
    except ConsultaFallida:
        if not c.nombre.startswith("10-"):
            raise
        salida.update(columnas=[], filas=[], total=0, aviso="Wikidata no disponible")
    return salida


# --- Web compilada (corte 4+): si no existe, no se monta ---------------------------------------
_dist = RAIZ / "web" / "dist"
if _dist.is_dir():
    app.mount("/", StaticFiles(directory=_dist, html=True), name="web")
