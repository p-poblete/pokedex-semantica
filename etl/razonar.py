#!/usr/bin/env python3
"""Razonamiento OWL RL sobre el núcleo -> datos/inferido.ttl (spec §3.5).

Núcleo = ontología + alineamiento + propio + pokeapi + equipos-ejemplo.
Quedan fuera pokeapi-movimientos y wikidata (ver spec). Se guarda solo la
diferencia (cierre menos lo afirmado). Si el cierre tarda más de 120 s, el
plan B (§8) sustituye a owlrl por reglas SPARQL INSERT equivalentes; ver
`plan_b`.
"""
import sys
import time
from pathlib import Path

import owlrl
from rdflib import BNode, Graph, Literal, Namespace, OWL, RDF, RDFS

RAIZ = Path(__file__).resolve().parent.parent
LOG = RAIZ / "etl" / "logs" / "razonar.log"
LIMITE = 120  # s
PKM = "http://ejemplo.org/pokedex#"
NUCLEO = ["ontologia/pokedex.owl", "ontologia/alineamiento.ttl", "datos/propio.ttl",
          "datos/pokeapi.ttl", "datos/equipos-ejemplo.ttl"]

# Plan B: equivalentes, para este modelo, de las reglas OWL RL que usa la
# ontología (clases definidas, cadena de propiedades, transitividad,
# inversa, subclases, dominios y rangos).
PLAN_B = [
    "INSERT { ?d :evolucionaA ?h } WHERE { ?e a :Evolucion ; :desde ?d ; :hacia ?h }",
    "INSERT { ?a :evolucionaA ?c } WHERE { ?a :evolucionaA/:evolucionaA+ ?c }",
    "INSERT { ?s a :EspecieLegendaria } WHERE { ?s :esLegendaria true }",
    "INSERT { ?s a :EspecieMitica } WHERE { ?s :esMitica true }",
    "INSERT { ?s a :EspecieBebe } WHERE { ?s :esBebe true }",
    "INSERT { ?m a :MovimientoFisico } WHERE { ?m :claseDeDanio :danio-physical }",
    "INSERT { ?m a :MovimientoEspecial } WHERE { ?m :claseDeDanio :danio-special }",
    "INSERT { ?m a :MovimientoEstado } WHERE { ?m :claseDeDanio :danio-status }",
    "INSERT { ?m a :MovimientoDeCuracion } WHERE { ?m :esCurativo true }",
]


def cargar_nucleo() -> Graph:
    g = Graph()
    for r in NUCLEO:
        g.parse(RAIZ / r, format="xml" if r.endswith(".owl") else "turtle")
    # Los owl:sameAs hacia IRIs externos (DBpedia en alineamiento.ttl) quedan fuera del
    # razonamiento por el mismo motivo que wikidata.ttl (spec §3.5): la regla de igualdad
    # copiaría cada triple de la especie en el IRI externo.
    for s, o in list(g.subject_objects(OWL.sameAs)):
        if not str(o).startswith(PKM):
            g.remove((s, OWL.sameAs, o))
    return g


def cierre_owlrl(g: Graph) -> None:
    owlrl.DeductiveClosure(owlrl.OWLRL_Semantics, axiomatic_triples=False, datatype_axioms=False,
                           rdfs_closure=False).expand(g)


def plan_b(g: Graph) -> None:
    g.bind("", Namespace("http://ejemplo.org/pokedex#"))
    # rdfs:subClassOf / dominios y rangos que importan en el modelo: tipos de equivalencia de alineamiento
    g.update("PREFIX : <http://ejemplo.org/pokedex#> INSERT { ?x a ?sup } WHERE { ?x a ?c . ?c "
             "<http://www.w3.org/2000/01/rdf-schema#subClassOf>+ ?sup }")
    for q in PLAN_B:
        g.update("PREFIX : <http://ejemplo.org/pokedex#>\n" + q)
    g.update("PREFIX : <http://ejemplo.org/pokedex#> INSERT { ?s a <http://schema.org/Person> } "
             "WHERE { ?s a :Entrenador }")


def main() -> int:
    base = cargar_nucleo()
    entrada = len(base)
    cierre = Graph()
    for t in base:
        cierre.add(t)
    t0 = time.time()
    cierre_owlrl(cierre)
    seg = time.time() - t0
    usado = "owlrl"
    if seg > LIMITE:
        usado = "plan B (SPARQL INSERT)"
        cierre = Graph()
        for t in base:
            cierre.add(t)
        t0 = time.time()
        plan_b(cierre)
        seg = time.time() - t0
    extra = Graph()
    extra.bind("", Namespace("http://ejemplo.org/pokedex#"))
    extra.bind("owl", OWL)
    extra.bind("rdfs", RDFS)
    for t in cierre:
        s_, p_, o_ = t
        if t in base or isinstance(s_, Literal):  # sujeto literal: owlrl lo genera, pero no es RDF válido
            continue
        if p_ == OWL.sameAs and s_ == o_:  # x sameAs x: ruido sin información
            continue
        # Ruido de owlrl sin valor para el dominio: «x a owl:Thing», nodos en blanco
        # (expresiones de clase) y triples sobre el vocabulario OWL/RDF(S).
        if (p_ == RDF.type and o_ == OWL.Thing) or isinstance(s_, BNode) or isinstance(o_, BNode):
            continue
        if not str(s_).startswith(PKM):
            continue
        extra.add(t)
    extra.serialize(RAIZ / "datos" / "inferido.ttl", format="turtle")
    msg = (f"método={usado} entrada={entrada} cierre={len(cierre)} inferido={len(extra)} "
           f"tiempo={seg:.1f}s (límite {LIMITE}s)")
    LOG.parent.mkdir(parents=True, exist_ok=True)
    LOG.write_text(msg + "\n")
    print(msg)
    return 0


if __name__ == "__main__":
    sys.exit(main())
