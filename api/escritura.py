"""Escritura de equipos de usuario (corte 5a): validación de §3.1 y SPARQL Update sobre grafo/equipos-usuario.

C10 / §7: los textos libres (nombre, mote) van como Literal de rdflib, serializado en N-Triples (escapado
por rdflib) dentro de un INSERT DATA; los IRIs solo salen de identificadores validados con una lista
blanca (patrón + existencia/tipo en el grafo) y entran en las consultas con `parametrizar`.
"""
import re
import uuid

from rdflib import RDF, Graph, URIRef
from rdflib import Literal as Lit

from . import calculo as c
from .equipos import ID_EQUIPO, iri
from .sparql import (G_EJEMPLO, G_USUARIO, NS, PREFIJOS, actualizar, ask, consultar, filas, local,
                     parametrizar)

ID_REF = r"^[a-z0-9][a-z0-9_-]{0,79}$"   # variedad-…, mov-…, habilidad-…, objeto-…, naturaleza-…
MAX_MIEMBROS, MAX_MOVIMIENTOS, MAX_EV_TOTAL = 6, 4, 510
ENTRENADOR = URIRef(NS + "entrenador-local")
_G = f"<{G_USUARIO}>"


class ErrorValidacion(ValueError):
    """Violación de una regla de §3.1; se responde 422 con el mensaje."""


class Conflicto(Exception):
    """Operación incompatible con el estado actual; se responde 409."""


class EquipoDeEjemplo(Conflicto):
    """Intento de modificar un equipo de grafo/equipos-ejemplo."""


# --- Validación pura (sin grafo) ----------------------------------------------------------------

def _entero(valor, nombre: str, minimo: int, maximo: int) -> int:
    if isinstance(valor, bool) or not isinstance(valor, int):
        raise ErrorValidacion(f"{nombre} debe ser un entero")
    if not minimo <= valor <= maximo:
        raise ErrorValidacion(f"{nombre} fuera de rango: {valor} (permitido {minimo}-{maximo})")
    return valor


def _ref(valor, nombre: str, prefijo: str) -> str:
    if not isinstance(valor, str) or not re.fullmatch(ID_REF, valor):
        raise ErrorValidacion(f"{nombre} no válido: «{valor}»")
    if not valor.startswith(prefijo):
        raise ErrorValidacion(f"{nombre} debe empezar por «{prefijo}»: «{valor}»")
    return valor


def validar_basico(m: dict) -> dict:
    """Normaliza un miembro y aplica las reglas que no necesitan el grafo. Devuelve un dict limpio."""
    mote = m.get("mote")
    if mote is not None:
        if not isinstance(mote, str) or len(mote) > 30:
            raise ErrorValidacion("El mote debe ser texto de hasta 30 caracteres")
        mote = mote.strip() or None
    movs = list(m.get("movimientos") or [])
    if len(movs) > MAX_MOVIMIENTOS:
        raise ErrorValidacion(f"Un miembro lleva como máximo {MAX_MOVIMIENTOS} movimientos (recibidos {len(movs)})")
    movs = [_ref(x, "movimiento", "mov-") for x in movs]
    repetidos = sorted({x for x in movs if movs.count(x) > 1})
    if repetidos:
        raise ErrorValidacion(f"Movimientos repetidos: {', '.join(repetidos)}")
    stats = {}
    for campo, defecto, maximo in (("iv", 31, 31), ("ev", 0, 252)):
        dado = m.get(campo) or {}
        extra = set(dado) - set(c.STATS)
        if extra:
            raise ErrorValidacion(f"Estadísticas desconocidas en {campo}: {', '.join(sorted(extra))}")
        stats[campo] = {k: _entero(dado.get(k, defecto), f"{campo.upper()} de {k}", 0, maximo) for k in c.STATS}
    total = sum(stats["ev"].values())
    if total > MAX_EV_TOTAL:
        raise ErrorValidacion(f"EV totales {total}: el máximo es {MAX_EV_TOTAL}")
    return {
        "variedad": _ref(m.get("variedad"), "variedad", "variedad-"),
        "mote": mote,
        "nivel": _entero(m.get("nivel", 50), "nivel", 1, 100),
        "naturaleza": _ref(m["naturaleza"], "naturaleza", "naturaleza-") if m.get("naturaleza") else None,
        "habilidad": _ref(m["habilidad"], "habilidad", "habilidad-") if m.get("habilidad") else None,
        "objeto": _ref(m["objeto"], "objeto", "objeto-") if m.get("objeto") else None,
        "movimientos": movs, **stats,
    }


def validar_nombre(nombre) -> str:
    if not isinstance(nombre, str) or not 1 <= len(nombre.strip()) <= 60:
        raise ErrorValidacion("El nombre del equipo debe tener entre 1 y 60 caracteres")
    return nombre.strip()


# --- Validación contra el grafo (listas blancas) ------------------------------------------------

_MOVS = PREFIJOS + """SELECT ?m WHERE { VALUES ?v { :variedad-x }
  { ?v :aprendeMovimiento ?m }
  UNION { FILTER NOT EXISTS { ?v :aprendeMovimiento ?x } ?esp :tieneVariedad ?v ; :variedadPorDefecto ?d . ?d :aprendeMovimiento ?m } }"""


def movimientos_aprendibles(variedad: str) -> set[str]:
    """Movimientos de la variedad o, si no tiene ninguno, los de la variedad por defecto de su especie."""
    return {local(f["m"]) for f in filas(parametrizar(_MOVS, v=URIRef(NS + variedad)))}


def validar_contra_grafo(m: dict) -> None:
    v = URIRef(NS + m["variedad"])
    if not ask(PREFIJOS + parametrizar("ASK { VALUES ?v { :x } ?v a :Variedad }", v=v)):
        raise ErrorValidacion(f"La variedad «{m['variedad']}» no existe")
    if m["naturaleza"] and not ask(PREFIJOS + parametrizar(
            "ASK { VALUES ?n { :x } ?n a :Naturaleza }", n=URIRef(NS + m["naturaleza"]))):
        raise ErrorValidacion(f"La naturaleza «{m['naturaleza']}» no es una de las 25")
    if m["objeto"] and not ask(PREFIJOS + parametrizar(
            "ASK { VALUES ?o { :x } ?o a :ObjetoEquipable }", o=URIRef(NS + m["objeto"]))):
        raise ErrorValidacion(f"El objeto «{m['objeto']}» no existe o no es equipable")
    if m["habilidad"] and not ask(PREFIJOS + parametrizar(
            "ASK { VALUES ?v { :x } VALUES ?h { :y } { ?v :tieneHabilidad ?h } UNION { ?v :tieneHabilidadOculta ?h } }",
            v=v, h=URIRef(NS + m["habilidad"]))):
        raise ErrorValidacion(f"La habilidad «{m['habilidad']}» no pertenece a la variedad «{m['variedad']}»")
    if m["movimientos"]:
        ok = movimientos_aprendibles(m["variedad"])
        malos = [x for x in m["movimientos"] if x not in ok]
        if malos:
            raise ErrorValidacion(f"La variedad «{m['variedad']}» no puede aprender: {', '.join(malos)}")


def validar_miembro(m: dict) -> dict:
    limpio = validar_basico(m)
    validar_contra_grafo(limpio)
    return limpio


# --- Construcción de tripletas ------------------------------------------------------------------

def _nt(g: Graph) -> str:
    return g.serialize(format="nt")


def tripletas_miembro(g: Graph, mi: URIRef, m: dict) -> None:
    n = lambda x: URIRef(NS + x)  # noqa: E731  (los valores ya pasaron las listas blancas)
    g.add((mi, RDF.type, n("MiembroDeEquipo")))
    g.add((mi, n("esDeVariedad"), n(m["variedad"])))
    g.add((mi, n("nivel"), Lit(m["nivel"])))
    if m["mote"]:
        g.add((mi, n("mote"), Lit(m["mote"])))
    if m["naturaleza"]:
        g.add((mi, n("tieneNaturaleza"), n(m["naturaleza"])))
    if m["habilidad"]:
        g.add((mi, n("habilidadElegida"), n(m["habilidad"])))
    if m["objeto"]:
        g.add((mi, n("llevaObjeto"), n(m["objeto"])))
    for mov in m["movimientos"]:
        g.add((mi, n("usaMovimiento"), n(mov)))
    for k, (suf, _, _) in c.STATS.items():
        g.add((mi, n(f"iv{suf}"), Lit(m["iv"][k])))
        g.add((mi, n(f"ev{suf}"), Lit(m["ev"][k])))


def _insertar(g: Graph) -> None:
    actualizar(f"INSERT DATA {{ GRAPH {_G} {{\n{_nt(g)}}} }}")


def _borrar_miembros(e: URIRef, solo: URIRef | None = None) -> str:
    """Update que borra los miembros del equipo (o solo uno) y su enlace; los IRIs se parametrizan."""
    filtro = "VALUES ?m { :x } " if solo else ""
    partes = [
        f"WITH {_G} DELETE {{ ?m ?p ?o }} WHERE {{ VALUES ?e {{ :x }} {filtro}?e :tieneMiembro ?m . ?m ?p ?o }}",
        f"WITH {_G} DELETE {{ ?e :tieneMiembro ?m }} WHERE {{ VALUES ?e {{ :x }} {filtro}?e :tieneMiembro ?m }}",
    ]
    terminos = {"e": e, **({"m": solo} if solo else {})}
    return " ;\n".join(parametrizar(PREFIJOS + p, **terminos) for p in partes)


# --- Consultas de estado ------------------------------------------------------------------------

def es_ejemplo(id_: str) -> bool:
    return ask(PREFIJOS + parametrizar(
        f"ASK {{ GRAPH <{G_EJEMPLO}> {{ VALUES ?e {{ :x }} ?e a :Equipo }} }}", e=iri(id_)))


def comprobar_editable(id_: str) -> None:
    if es_ejemplo(id_):
        raise EquipoDeEjemplo(f"«{id_}» es un equipo de ejemplo (solo lectura): duplíquelo con POST /equipos/{id_}/duplicar")


def ids_miembros(id_: str) -> list[str]:
    return [local(f["m"]) for f in filas(PREFIJOS + parametrizar(
        "SELECT ?m WHERE { VALUES ?e { :x } ?e :tieneMiembro ?m }", e=iri(id_)))]


def existe_miembro(id_: str, mid: str) -> bool:
    return bool(re.fullmatch(ID_REF, mid)) and ask(PREFIJOS + parametrizar(
        "ASK { VALUES ?e { :x } VALUES ?m { :y } ?e :tieneMiembro ?m }", e=iri(id_), m=URIRef(NS + mid)))


def _nuevo_miembro_iri(id_: str) -> URIRef:
    usados = []
    for x in ids_miembros(id_):
        sufijo = x.rsplit("-", 1)[-1]
        if sufijo.isdigit():
            usados.append(int(sufijo))
    return URIRef(f"{NS}miembro-u-{id_}-{max(usados, default=0) + 1}")


def _ocupado(id_: str) -> bool:
    """El IRI ya aparece en algún grafo (especie, variedad, miembro…): no se reutiliza para un equipo."""
    return ask(PREFIJOS + parametrizar(
        "ASK { VALUES ?e { :x } { ?e ?p ?o } UNION { ?s ?p ?e } }", e=iri(id_)))


def _id_libre(base: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", base.lower()).strip("-")[:28].strip("-") or "equipo"
    return f"{slug}-{uuid.uuid4().hex[:6]}"


# --- Operaciones --------------------------------------------------------------------------------

def crear_equipo(nombre: str, miembros: list[dict], id_: str | None, existe) -> str:
    """`existe(id)` indica si ya hay un equipo con ese id (en cualquier grafo). Devuelve el id creado."""
    nombre = validar_nombre(nombre)
    if len(miembros) > MAX_MIEMBROS:
        raise ErrorValidacion(f"Un equipo tiene como máximo {MAX_MIEMBROS} miembros (recibidos {len(miembros)})")
    limpios = [validar_miembro(m) for m in miembros]
    if id_ is None:
        id_ = _id_libre(nombre)
    elif not re.fullmatch(ID_EQUIPO, id_):
        raise ErrorValidacion("El id de equipo debe cumplir ^[a-z0-9-]{1,40}$")
    if existe(id_):
        raise Conflicto(f"Ya existe un equipo «{id_}»")
    if _ocupado(id_):
        raise Conflicto(f"El id «{id_}» ya lo usa otro recurso del grafo")
    e = iri(id_)
    g = Graph()
    g.add((ENTRENADOR, RDF.type, URIRef(NS + "Entrenador")))
    g.add((ENTRENADOR, URIRef(NS + "nombre"), Lit("Entrenador local", lang="es")))
    g.add((ENTRENADOR, URIRef(NS + "tieneEquipo"), e))
    g.add((e, RDF.type, URIRef(NS + "Equipo")))
    g.add((e, URIRef(NS + "nombre"), Lit(nombre, lang="es")))
    for i, m in enumerate(limpios, 1):
        mi = URIRef(f"{NS}miembro-u-{id_}-{i}")
        g.add((e, URIRef(NS + "tieneMiembro"), mi))
        tripletas_miembro(g, mi, m)
    _insertar(g)
    return id_


def renombrar_equipo(id_: str, nombre: str) -> None:
    nombre = validar_nombre(nombre)
    g = Graph()
    g.add((iri(id_), URIRef(NS + "nombre"), Lit(nombre, lang="es")))
    borrar = parametrizar(PREFIJOS + f"WITH {_G} DELETE {{ ?e :nombre ?v }} WHERE {{ VALUES ?e {{ :x }} ?e :nombre ?v }}", e=iri(id_))
    actualizar(f"{borrar} ;\nINSERT DATA {{ GRAPH {_G} {{\n{_nt(g)}}} }}")


def borrar_equipo(id_: str) -> None:
    e = iri(id_)
    actualizar(" ;\n".join([
        _borrar_miembros(e),
        parametrizar(PREFIJOS + f"WITH {_G} DELETE {{ ?e ?p ?o }} WHERE {{ VALUES ?e {{ :x }} ?e ?p ?o }}", e=e),
        parametrizar(PREFIJOS + f"WITH {_G} DELETE {{ ?t :tieneEquipo ?e }} WHERE {{ VALUES ?e {{ :x }} ?t :tieneEquipo ?e }}", e=e),
    ]))


def anadir_miembro(id_: str, m: dict) -> str:
    if len(ids_miembros(id_)) >= MAX_MIEMBROS:
        raise ErrorValidacion(f"El equipo ya tiene {MAX_MIEMBROS} miembros")
    limpio = validar_miembro(m)
    mi = _nuevo_miembro_iri(id_)
    g = Graph()
    g.add((iri(id_), URIRef(NS + "tieneMiembro"), mi))
    tripletas_miembro(g, mi, limpio)
    _insertar(g)
    return local(str(mi))


def reemplazar_miembro(id_: str, mid: str, m: dict) -> None:
    limpio = validar_miembro(m)
    mi = URIRef(NS + mid)
    g = Graph()
    g.add((iri(id_), URIRef(NS + "tieneMiembro"), mi))
    tripletas_miembro(g, mi, limpio)
    actualizar(f"{_borrar_miembros(iri(id_), mi)} ;\nINSERT DATA {{ GRAPH {_G} {{\n{_nt(g)}}} }}")


def borrar_miembro(id_: str, mid: str) -> None:
    actualizar(_borrar_miembros(iri(id_), URIRef(NS + mid)))


def _termino(b: dict):
    if b["type"] == "uri":
        return URIRef(b["value"])
    if "xml:lang" in b:
        return Lit(b["value"], lang=b["xml:lang"])
    return Lit(b["value"], datatype=URIRef(b["datatype"])) if "datatype" in b else Lit(b["value"])


def duplicar(id_: str, nombre: str | None) -> str:
    """Copia cualquier equipo (de ejemplo o de usuario) a equipos-usuario con IRIs nuevas."""
    origen = iri(id_)
    datos = consultar(PREFIJOS + parametrizar(
        "SELECT ?e ?nombre ?m ?p ?o WHERE { VALUES ?e { :x } ?e :nombre ?nombre . "
        "OPTIONAL { ?e :tieneMiembro ?m . ?m ?p ?o } }", e=origen)).json()["results"]["bindings"]
    if not datos:
        raise ErrorValidacion(f"No existe el equipo «{id_}»")
    nuevo_nombre = validar_nombre(nombre or f"Copia de {datos[0]['nombre']['value']}"[:60])
    nuevo = _id_libre(nuevo_nombre)
    e = iri(nuevo)
    g = Graph()
    g.add((ENTRENADOR, RDF.type, URIRef(NS + "Entrenador")))
    g.add((ENTRENADOR, URIRef(NS + "nombre"), Lit("Entrenador local", lang="es")))
    g.add((ENTRENADOR, URIRef(NS + "tieneEquipo"), e))
    g.add((e, RDF.type, URIRef(NS + "Equipo")))
    g.add((e, URIRef(NS + "nombre"), Lit(nuevo_nombre, lang="es")))
    ids: dict[str, URIRef] = {}
    for f in datos:
        if "m" not in f:
            continue
        mi = ids.setdefault(f["m"]["value"], URIRef(f"{NS}miembro-u-{nuevo}-{len(ids) + 1}"))
        g.add((e, URIRef(NS + "tieneMiembro"), mi))
        g.add((mi, _termino(f["p"]), _termino(f["o"])))
    _insertar(g)
    return nuevo
