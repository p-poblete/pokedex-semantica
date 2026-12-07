#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Avance 2 - Prueba con Python y RDFLib
Requisitos:  pip install rdflib owlrl
Ejecucion:   python3 prueba_rdflib.py   (desde esta carpeta)
"""
import os
import sys

from rdflib import Graph, Namespace, RDF, URIRef, Literal, OWL
from rdflib.namespace import RDFS

BASE = Namespace("http://ejemplo.org/pokedex#")
SCHEMA = Namespace("http://schema.org/")
CARPETA = os.path.dirname(os.path.abspath(__file__))

DATOS = os.path.join(CARPETA, "datos_pokemon.ttl")
ONTOLOGIA = os.path.join(CARPETA, "ontologia_pokedex.owl")
ALINEAMIENTO = os.path.join(CARPETA, "alineamiento_pokemon.ttl")

LINEA = "=" * 68


def titulo(n, texto):
    print(f"\n{LINEA}\n  {n}. {texto}\n{LINEA}")


def local(uri):
    """Reduce un URI a su parte legible (pkm:nombre, schema:name, ...)."""
    s = str(uri)
    if s.startswith(str(BASE)):
        return "pkm:" + s[len(str(BASE)):]
    if s.startswith(str(SCHEMA)):
        return "schema:" + s[len(str(SCHEMA)):]
    if s.startswith(str(RDFS)):
        return "rdfs:" + s[len(str(RDFS)):]
    return s.rsplit("/", 1)[-1]


def main():
    # ------------------------------------------------------------------
    g = Graph()
    g.parse(DATOS, format="turtle")
    g.bind("pkm", BASE)

    titulo(1, "Carga del archivo Turtle y resumen del grafo")
    clases = set(g.subjects(RDF.type, None))
    print(f"Archivo        : datos_pokemon.ttl")
    print(f"Triples        : {len(g)}")
    print(f"Recursos con rdf:type declarado : {len(clases)}")
    for c in sorted(set(g.objects(None, RDF.type)), key=str):
        if not str(c).startswith(str(OWL)):
            n = len(set(g.subjects(RDF.type, c)))
            print(f"   {local(c):<22} {n:>3} individuos")

    # ------------------------------------------------------------------
    titulo(2, "Recorrido del grafo con RDFLib (sin SPARQL)")
    print("--- Ficha de :garchomp (iterando predicados del recurso) ---")
    for pred, obj in sorted(g.predicate_objects(BASE.garchomp), key=str):
        if pred != RDF.type:
            valor = str(obj) if isinstance(obj, Literal) else local(obj)
            print(f"   {local(pred):<16} {valor}")

    print("\n--- Cadena evolutiva desde :charmander (recorrido evolucionaA) ---")
    actual, ruta = BASE.charmander, []
    while True:
        ruta.append(local(actual))
        siguientes = list(g.objects(actual, BASE.evolucionaA))
        if not siguientes:
            break
        actual = siguientes[0]
    print("   " + "  ->  ".join(ruta))

    # ------------------------------------------------------------------
    titulo(3, "Consultas SPARQL sobre el grafo")
    print("--- Consulta 1: especies de tipo Agua que aprenden un movimiento de estado ---\n")
    q1 = """
    SELECT ?esp ?nombre ?mov WHERE {
      ?esp :esDeTipo :tipo-agua ;
           :aprendeMovimiento ?mov ;
           :nombre ?nombre .
      ?mov :categoria "estado" .
    } ORDER BY ?nombre ?mov
    """
    for fila in g.query(q1, initNs={"": BASE}):
        print(f"   {fila.nombre:<12} ({local(fila.esp)}) aprende {local(fila.mov)}")

    print("\n--- Consulta 2: especies de la 4a generacion que aprenden un movimiento de curacion ---\n")
    q2 = """
    SELECT ?esp ?nombre ?mov WHERE {
      ?esp :debutaEn :generacion-4 ;
           :aprendeMovimiento ?mov ;
           :nombre ?nombre .
      ?mov :esCurativo true .
    } ORDER BY ?nombre
    """
    for fila in g.query(q2, initNs={"": BASE}):
        print(f"   {fila.nombre:<12} ({local(fila.esp)}) aprende {local(fila.mov)}")

    print("\n--- Consulta 3: especies de la 4a generacion con un tipo resistente al Electrico ---\n")
    q3 = """
    SELECT ?esp ?nombre ?tipo WHERE {
      ?esp :debutaEn :generacion-4 ;
           :esDeTipo ?tipo ;
           :nombre ?nombre .
      ?tipo :resistenteContra :tipo-electrico .
    } ORDER BY ?nombre
    """
    for fila in g.query(q3, initNs={"": BASE}):
        print(f"   {fila.nombre:<12} ({local(fila.esp)})  resistente via {local(fila.tipo)}")

    # ------------------------------------------------------------------
    titulo(4, "Validacion de la ontologia (ontologia_pokedex.owl)")
    onto = Graph()
    onto.parse(ONTOLOGIA, format="xml")
    n_clases = len(set(onto.subjects(RDF.type, OWL.Class)))
    n_obj = len(set(onto.subjects(RDF.type, OWL.ObjectProperty)))
    n_dat = len(set(onto.subjects(RDF.type, OWL.DatatypeProperty)))
    print(f"El archivo .owl (RDF/XML de Protege) se parsea correctamente con rdflib:")
    print(f"   triples={len(onto)}   clases={n_clases}   "
          f"propiedades de objeto={n_obj}   propiedades de datos={n_dat}")

    # ------------------------------------------------------------------
    titulo(5, "Razonamiento OWL RL sobre ontologia + datos")
    gowl = Graph()
    gowl.parse(ONTOLOGIA, format="xml")
    gowl.parse(DATOS, format="turtle")
    try:
        import owlrl
    except ImportError:
        print("Se requiere la libreria owlrl:  pip install owlrl")
        return 1
    owlrl.DeductiveClosure(owlrl.OWLRL_Semantics).expand(gowl)
    print(f"Triples despues del cierre OWL RL: {len(gowl)} "
          f"(el razonador agrego {len(gowl) - len(g) - len(onto)} triples deducidos)\n")

    print("--- Clase definida :MovimientoDeCuracion clasificada por el razonador ---\n")
    q4 = """
    SELECT ?mov ?nombre WHERE {
      ?mov rdf:type :MovimientoDeCuracion ; :nombre ?nombre .
    } ORDER BY ?nombre
    """
    for fila in gowl.query(q4, initNs={"": BASE, "rdf": RDF}):
        print(f"   {fila.nombre:<14} ({local(fila.mov)})")

    transitiva = (BASE.charmander, BASE.evolucionaA, BASE.charizard) in gowl
    print(f"\nTransitividad de :evolucionaA: charmander evolucionaA charizard "
          f"-> {'INFERIDO' if transitiva else 'no inferido'}")

    # ------------------------------------------------------------------
    titulo(6, "Alineacion de esquemas y enlaces RDF (alineamiento_pokemon.ttl)")
    gall = Graph()
    gall.parse(ONTOLOGIA, format="xml")
    gall.parse(DATOS, format="turtle")
    gall.parse(ALINEAMIENTO, format="turtle")

    # Las correspondencias se leen del grafo SIN razonamiento, para no
    # confundirlas con los axiomas reflexivos que agrega el cierre OWL RL.
    gal_raw = Graph()
    gal_raw.parse(ALINEAMIENTO, format="turtle")
    print("--- Correspondencias declaradas ---")
    for s, o in sorted(gal_raw.subject_objects(OWL.equivalentProperty), key=str):
        print(f"   equivalentProperty : {local(s):<14} = {local(o)}")
    for s, o in sorted(gal_raw.subject_objects(RDFS.subClassOf), key=str):
        if str(o).startswith("http://schema.org"):
            print(f"   subClassOf          : {local(s):<14} <= {local(o)}")
    for s, o in sorted(gal_raw.subject_objects(OWL.sameAs), key=str):
        print(f"   sameAs              : {local(s):<14} = {o}")

    # El razonamiento materializa las correspondencias: los axiomas
    # equivalentProperty y subClassOf pasan a ser consultables.
    owlrl.DeductiveClosure(owlrl.OWLRL_Semantics).expand(gall)

    print("\n--- La alineacion pasa a ser consultable (tras el cierre OWL RL) ---\n")
    q5 = """
    SELECT ?ent ?nombre WHERE {
      ?ent rdf:type schema:Person ; :nombre ?nombre .
    }
    """
    print("   Consulta A - '?ent rdf:type schema:Person' (inferido por subClassOf):")
    for fila in gall.query(q5, initNs={"": BASE, "rdf": RDF, "schema": SCHEMA}):
        print(f"      {fila.nombre} ({local(fila.ent)})")

    q6 = """
    SELECT ?esp ?alturaM WHERE {
      ?esp a :EspeciePokemon ; schema:height ?alturaM .
      FILTER(?alturaM >= 1.5)
    } ORDER BY DESC(?alturaM)
    """
    print("\n   Consulta B - especies con schema:height >= 1.5 m (equivalentProperty):")
    for fila in gall.query(q6, initNs={"": BASE, "schema": SCHEMA}):
        print(f"      {fila.esp.rsplit('#', 1)[-1]:<12} {fila.alturaM} m")

    print("\nTodo el grafo se cargo, recorrio y consulto correctamente.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
