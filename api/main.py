"""API de lectura de la Pokédex semántica (corte 3). Las escrituras de equipos llegan en el corte 5."""
import logging
from typing import Literal

from fastapi import FastAPI, HTTPException, Path, Query
from fastapi.responses import JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from rdflib import Literal as Lit
from rdflib import URIRef

from . import calculo, equipos, pokeapi
from .sparql import (GRAFO, NS, PREFIJOS, RAIZ, ConsultaFallida, FusekiNoDisponible, catalogo, consulta_n,
                     consultar, filas, filas_de, local, parametrizar)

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
        f["tipos"] = f["tipos"].split("|")
    return {"total": len(todas), "desde": desde, "limite": limite, "items": todas[desde:desde + limite]}


_VARIEDAD = PREFIJOS + """SELECT ?nombre ?altura ?peso ?psBase ?ataqueBase ?defensaBase ?ataqueEspBase ?defensaEspBase ?velocidadBase
    (GROUP_CONCAT(DISTINCT ?tn; separator="|") AS ?tipos) (GROUP_CONCAT(DISTINCT ?hn; separator="|") AS ?habilidades)
    WHERE { VALUES ?id { 1 } ?esp :idNacional ?id ; :variedadPorDefecto ?var . ?var :nombre ?nombre ;
      :psBase ?psBase ; :ataqueBase ?ataqueBase ; :defensaBase ?defensaBase ;
      :ataqueEspBase ?ataqueEspBase ; :defensaEspBase ?defensaEspBase ; :velocidadBase ?velocidadBase .
      OPTIONAL { ?var :altura ?altura } OPTIONAL { ?var :peso ?peso }
      OPTIONAL { ?var :esDeTipo ?t . ?t :nombre ?tn } OPTIONAL { ?var :tieneHabilidad ?h . ?h :nombre ?hn } }
    GROUP BY ?nombre ?altura ?peso ?psBase ?ataqueBase ?defensaBase ?ataqueEspBase ?defensaEspBase ?velocidadBase"""


@app.get("/especies/{id}")
def ficha(id: int = EspeciePath):
    n = Lit(id)
    base = filas(parametrizar(consulta_n(2).codigo, id=n))
    if not base:
        raise HTTPException(404, f"No existe la especie {id}")
    ficha_ = base[0]
    for k in ("variedades", "habilidadOculta", "evolucionaA"):
        ficha_[k] = [x.strip() for x in ficha_.get(k, "").split("|") if x.strip()]
    var = filas(parametrizar(_VARIEDAD, id=n))
    for v in var[:1]:
        for k in ("tipos", "habilidades"):
            v[k] = v[k].split("|")
    defensa = []
    if var:
        tabla, nombres = equipos.tabla_tipos()
        slugs = [s for s in map(calculo.slug_tipo, var[0]["tipos"]) if s]
        defensa = [{"tipo": t, "nombre": nombres.get(t, t),
                    "multiplicador": calculo.multiplicador(slugs, t, tabla)} for t in calculo.TIPOS]
    vivo, aviso = pokeapi.en_vivo(id)
    return {
        "id": id,
        "grafo": {"fuente": "Grafo de conocimiento (Fuseki: grafos propio, pokeapi y wikidata)",
                  **ficha_, "variedadPorDefecto": var[0] if var else None, "defensa": defensa},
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
    nombre = next(e["nombre"] for e in equipos.listar() if e["id"] == id)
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
