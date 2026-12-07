#!/usr/bin/env python3
"""ETL de Wikidata -> datos/wikidata.ttl (spec §3.4).

Una sola consulta SPARQL al Wikidata Query Service: ítems que son instancia
(P31, con subclases) de «especie Pokémon» (Q3966183) y llevan P1685
(número de Pokédex) con calificador P972 = Pokédex nacional (Q20005020).
QIDs comprobados el 2026-12-06. Se escribe un único owl:sameAs por especie;
los números sin ítem, con varios ítems o ya repetidos van a etl/logs/wikidata.log.
"""
import re
import sys
from collections import defaultdict
from pathlib import Path

import httpx
from rdflib import Graph, Namespace, OWL, URIRef

RAIZ = Path(__file__).resolve().parent.parent
LOG = RAIZ / "etl" / "logs" / "wikidata.log"
ENDPOINT = "https://query.wikidata.org/sparql"
UA = "pokedex-semantica-wso/1.0 (proyecto academico de Web Semantica)"
P = Namespace("http://ejemplo.org/pokedex#")
ESPECIES = 1025

QUERY = """
SELECT DISTINCT ?item ?n WHERE {
  ?item wdt:P31/wdt:P279* wd:Q3966183 ;
        p:P1685 ?st .
  ?st ps:P1685 ?n ;
      pq:P972 wd:Q20005020 .
}
"""


def numero(texto: str) -> int | None:
    return int(texto) if re.fullmatch(r"[0-9]{1,4}", texto) else None


def consultar() -> list[dict]:
    r = httpx.post(ENDPOINT, data={"query": QUERY},
                   headers={"User-Agent": UA, "Accept": "application/sparql-results+json"}, timeout=120)
    r.raise_for_status()
    return r.json()["results"]["bindings"]


def enlazar(filas: list[dict]) -> tuple[dict[int, str], list[str]]:
    """número nacional -> IRI de Wikidata (solo los que tienen exactamente un ítem)."""
    por_n: dict[int, set[str]] = defaultdict(set)
    log: list[str] = []
    for f in filas:
        n = numero(f["n"]["value"])
        if n is None:
            log.append(f"valor no numérico ignorado: {f['n']['value']} ({f['item']['value']})")
        elif 1 <= n <= ESPECIES:
            por_n[n].add(f["item"]["value"])
    unico: dict[int, str] = {}
    for n in range(1, ESPECIES + 1):
        items = por_n.get(n, set())
        if len(items) == 1:
            unico[n] = next(iter(items))
        elif not items:
            log.append(f"#{n}: sin coincidencia")
        else:
            log.append(f"#{n}: ambiguo, {sorted(items)}")
    return unico, log


def main() -> int:
    filas = consultar()
    unico, log = enlazar(filas)
    api = Graph().parse(RAIZ / "datos" / "pokeapi.ttl", format="turtle")
    esp = {int(o): s for s, o in api.subject_objects(P.idNacional)}
    salida = Graph()
    salida.bind("", P)
    salida.bind("owl", OWL)
    usados: dict[str, int] = {}
    for n, item in sorted(unico.items()):
        if n not in esp:
            log.append(f"#{n}: la especie no existe en pokeapi.ttl")
        elif item in usados:
            log.append(f"#{n}: el ítem {item} ya enlaza con #{usados[item]}; sin enlace")
        else:
            usados[item] = n
            salida.add((esp[n], OWL.sameAs, URIRef(item)))
    salida.serialize(RAIZ / "datos" / "wikidata.ttl", format="turtle")
    LOG.parent.mkdir(parents=True, exist_ok=True)
    LOG.write_text(f"filas={len(filas)} sameAs={len(salida)} de {ESPECIES}\n" + "\n".join(log) + "\n")
    print(f"wikidata: {len(salida)} sameAs de {ESPECIES} ({len(log)} entradas en el log)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
