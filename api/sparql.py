"""Cliente de Fuseki, parametrización segura y catálogo de consultas (consultas/*.rq).

Regla de seguridad (C10, §7): ningún texto del usuario entra en SPARQL. Los valores se validan antes
y se inyectan como términos RDF (URIRef/Literal .n3()) sustituyendo un VALUES ?var { ... } existente.
"""
import os
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import httpx
from rdflib.term import Node

NS = "http://ejemplo.org/pokedex#"
GRAFO = "http://ejemplo.org/pokedex/grafo/"
G_USUARIO = GRAFO + "equipos-usuario"
G_EJEMPLO = GRAFO + "equipos-ejemplo"
RAIZ = Path(__file__).resolve().parent.parent
PREFIJOS = f"PREFIX : <{NS}>\nPREFIX schema: <http://schema.org/>\nPREFIX owl: <http://www.w3.org/2002/07/owl#>\n"


class FusekiNoDisponible(Exception):
    pass


class ConsultaFallida(Exception):
    pass


def fuseki_url() -> str:
    return os.environ.get("FUSEKI_URL", "http://localhost:3030/pokedex")


def consultar(q: str, aceptar: str = "application/sparql-results+json", timeout: float = 30) -> httpx.Response:
    try:
        r = httpx.post(f"{fuseki_url()}/query", data={"query": q}, headers={"Accept": aceptar}, timeout=timeout)
    except httpx.ConnectError as e:
        raise FusekiNoDisponible(str(e)) from e
    except httpx.HTTPError as e:
        raise ConsultaFallida(f"{type(e).__name__}: {e}") from e
    if r.status_code >= 400:
        raise ConsultaFallida(r.text[:300])
    return r


def actualizar(q: str, timeout: float = 30) -> None:
    """Ejecuta un SPARQL Update (las escrituras de equipos; siempre sobre grafo/equipos-usuario)."""
    try:
        r = httpx.post(f"{fuseki_url()}/update", data={"update": q}, timeout=timeout)
    except httpx.ConnectError as e:
        raise FusekiNoDisponible(str(e)) from e
    except httpx.HTTPError as e:
        raise ConsultaFallida(f"{type(e).__name__}: {e}") from e
    if r.status_code >= 400:
        raise ConsultaFallida(r.text[:300])


def partir(texto: str | None, sep: str = "|") -> list[str]:
    """Divide un GROUP_CONCAT; la cadena vacía (sin valores) da lista vacía, no ['']."""
    return [x for x in (texto or "").split(sep) if x]


def parametrizar(q: str, **terminos: Node) -> str:
    """Sustituye todos los `VALUES ?var { ... }` de la consulta por el término ya validado."""
    for var, t in terminos.items():
        q, n = re.subn(rf"VALUES \?{var} \{{[^}}]*\}}", lambda _m, n3=t.n3(): f"VALUES ?{var} {{ {n3} }}", q)
        if not n:
            raise ValueError(f"la consulta no tiene VALUES ?{var}")
    return q


_ENTEROS = {"integer", "int", "long", "nonNegativeInteger", "positiveInteger"}
_DECIMALES = {"decimal", "double", "float"}


def _valor(b: dict):
    v = b["value"]
    if b["type"] != "literal":
        return v
    dt = b.get("datatype", "").rsplit("#", 1)[-1]
    if dt in _ENTEROS:
        return int(v)
    if dt in _DECIMALES:
        f = float(v)
        return int(f) if f == int(f) else f
    if dt == "boolean":
        return v == "true"
    return v


def filas_de(datos: dict) -> list[dict]:
    return [{k: _valor(b) for k, b in fila.items()} for fila in datos["results"]["bindings"]]


def filas(q: str, timeout: float = 30) -> list[dict]:
    return filas_de(consultar(q, timeout=timeout).json())


def ask(q: str) -> bool:
    return consultar(q).json()["boolean"]


def local(iri: str) -> str:
    return iri.removeprefix(NS)


# --- Catálogo -----------------------------------------------------------------------------------

@dataclass(frozen=True)
class Consulta:
    nombre: str
    cabecera: str
    codigo: str
    tipo: str          # select | ask | construct | update
    usa_equipo: bool

    @property
    def ejecutable(self) -> bool:
        return self.tipo != "update"


def _tipo(codigo: str) -> str:
    cuerpo = "\n".join(l for l in codigo.splitlines() if not l.lstrip().startswith(("#", "PREFIX")))
    if re.search(r"^\s*(INSERT|DELETE|WITH)\b", cuerpo, re.M):
        return "update"
    return re.search(r"\b(SELECT|ASK|CONSTRUCT|DESCRIBE)\b", cuerpo).group(1).lower()


@lru_cache
def catalogo() -> dict[str, Consulta]:
    res = {}
    for f in sorted((RAIZ / "consultas").glob("[0-9][0-9]-*.rq")):
        codigo = f.read_text(encoding="utf-8")
        cab = "\n".join(l.lstrip("# ").rstrip() for l in codigo.splitlines() if l.startswith("#"))
        res[f.stem] = Consulta(f.stem, cab, codigo, _tipo(codigo), "VALUES ?equipo" in codigo)
    return res


def consulta_n(n: int) -> Consulta:
    return next(c for c in catalogo().values() if c.nombre.startswith(f"{n:02d}-"))
