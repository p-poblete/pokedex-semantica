#!/usr/bin/env python3
"""Carga los grafos versionados en Fuseki con Graph Store Protocol.

Reemplaza cada grafo: PUT del primer archivo y POST de los demás.
Nunca toca el grafo equipos-usuario.
"""
import os
import sys
import time
from pathlib import Path

import httpx

RAIZ = Path(__file__).resolve().parent.parent
FUSEKI_URL = os.environ.get("FUSEKI_URL", "http://localhost:3030/pokedex")
G = "http://ejemplo.org/pokedex/grafo/"

GRAFOS: dict[str, list[str]] = {
    G + "ontologia": ["ontologia/pokedex.owl", "ontologia/alineamiento.ttl"],
    G + "propio": ["datos/propio.ttl"],
    G + "pokeapi": ["datos/pokeapi.ttl"],
    G + "pokeapi-movimientos": ["datos/pokeapi-movimientos.ttl"],
    G + "wikidata": ["datos/wikidata.ttl"],
    G + "equipos-ejemplo": ["datos/equipos-ejemplo.ttl"],
    G + "inferido": ["datos/inferido.ttl"],
}

TIPOS = {".ttl": "text/turtle", ".owl": "application/rdf+xml", ".rdf": "application/rdf+xml"}


def archivos_existentes(rutas: list[str], raiz: Path = RAIZ) -> tuple[list[Path], list[str]]:
    """Devuelve (existentes, faltantes)."""
    ok, faltan = [], []
    for r in rutas:
        if (raiz / r).is_file():
            ok.append(raiz / r)
        else:
            faltan.append(r)
    return ok, faltan


def esperar_fuseki(cliente: httpx.Client, base: str, segundos: int = 120) -> None:
    servidor = base.rsplit("/", 1)[0]
    fin = time.time() + segundos
    while time.time() < fin:
        try:
            if cliente.get(f"{servidor}/$/ping").is_success:
                return
        except httpx.HTTPError:
            pass
        time.sleep(2)
    raise SystemExit(f"Fuseki no responde en {servidor}")


def cargar_grafo(cliente: httpx.Client, base: str, grafo: str, archivos: list[Path]) -> None:
    for i, ruta in enumerate(archivos):
        r = cliente.request(
            "PUT" if i == 0 else "POST",
            f"{base}/data",
            params={"graph": grafo},
            content=ruta.read_bytes(),
            headers={"Content-Type": TIPOS.get(ruta.suffix, "text/turtle")},
        )
        r.raise_for_status()


def contar(cliente: httpx.Client, base: str) -> dict[str, int]:
    q = "SELECT ?g (COUNT(*) AS ?n) WHERE { GRAPH ?g { ?s ?p ?o } } GROUP BY ?g"
    r = cliente.post(f"{base}/query", data={"query": q}, headers={"Accept": "application/sparql-results+json"})
    r.raise_for_status()
    return {b["g"]["value"]: int(b["n"]["value"]) for b in r.json()["results"]["bindings"]}


def main() -> int:
    with httpx.Client(timeout=300) as c:
        esperar_fuseki(c, FUSEKI_URL)
        for grafo, rutas in GRAFOS.items():
            ok, faltan = archivos_existentes(rutas)
            for f in faltan:
                print(f"AVISO: falta {f}; se omite", file=sys.stderr)
            if not ok:
                continue
            cargar_grafo(c, FUSEKI_URL, grafo, ok)
            print(f"cargado {grafo} <- {', '.join(p.name for p in ok)}")
        print("Triples por grafo:")
        for g, n in sorted(contar(c, FUSEKI_URL).items()):
            print(f"  {g}: {n}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
