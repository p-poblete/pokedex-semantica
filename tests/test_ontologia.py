import re

import owlrl
import pytest
from rdflib import Graph, Literal, Namespace, RDF, RDFS, OWL, URIRef

import verificar_ontologia as v

P = v.P
SCHEMA = Namespace("http://schema.org/")
FIXTURE = v.RAIZ / "tests" / "fixtures" / "mini.ttl"


@pytest.fixture(scope="module")
def onto():
    return v.cargar(v.ONTOLOGIA)


@pytest.fixture(scope="module")
def datos():
    return v.cargar(v.PROPIO, v.EQUIPOS)


# --- estructura de la ontología (C2) ---------------------------------

def test_conteos_minimos(onto):
    clases = {s for s in onto.subjects(RDF.type, OWL.Class) if isinstance(s, URIRef)}
    assert len(clases) >= 15
    assert len(set(onto.subjects(RDF.type, OWL.ObjectProperty))) >= 10
    assert len(set(onto.subjects(RDF.type, OWL.DatatypeProperty))) >= 10
    assert len(list(onto.subjects(OWL.equivalentClass, None))) >= 3
    assert (P.evolucionaA, OWL.propertyChainAxiom, None) in onto
    assert (P.esOrigenDe, OWL.inverseOf, P.desde) in onto
    assert (P.evolucionaA, RDF.type, OWL.TransitiveProperty) in onto
    assert (None, RDF.type, OWL.AllDisjointClasses) in onto


def test_12_propiedades_iv_ev_funcionales(onto):
    nombres = [f"{p}{k}" for p in ("iv", "ev") for k in ("Ps", "Ataque", "Defensa", "AtaqueEsp", "DefensaEsp", "Velocidad")]
    for n in nombres:
        assert (P[n], RDF.type, OWL.FunctionalProperty) in onto
        assert (P[n], RDFS.domain, P.MiembroDeEquipo) in onto


def test_dominios_en_variedad(onto):
    for n in ("esDeTipo", "tieneHabilidad", "tieneHabilidadOculta", "aprendeMovimiento", "psBase", "velocidadBase"):
        assert (P[n], RDFS.domain, P.Variedad) in onto
    assert (P.tipoDeMovimiento, RDFS.domain, P.Movimiento) in onto


def test_sin_cardinalidad_sobre_transitivas(onto):
    transitivas = set(onto.subjects(RDF.type, OWL.TransitiveProperty))
    for r in onto.subjects(RDF.type, OWL.Restriction):
        if onto.value(r, OWL.onProperty) in transitivas:
            assert not any(onto.value(r, p) is not None for p in (OWL.cardinality, OWL.maxCardinality, OWL.minCardinality))


# --- (a) HermiT -------------------------------------------------------

def test_hermit_consistente():
    r = v.verificar_hermit()
    assert r["consistente"], r


def test_hermit_detecta_inconsistencia():
    extra = Graph()
    extra.add((P["tipo-fuego"], RDF.type, P.Movimiento))  # Tipo y Movimiento son disjuntas
    assert not v.verificar_hermit(extra)["consistente"]


# --- (b) OWL RL sobre grafo mínimo (C4) ------------------------------

@pytest.fixture(scope="module")
def cierre():
    g = v.cargar(v.ONTOLOGIA, v.ALINEAMIENTO, FIXTURE)
    owlrl.DeductiveClosure(owlrl.OWLRL_Semantics).expand(g)
    return g


def test_mewtwo_legendaria(cierre):
    assert (P.mewtwo, RDF.type, P.EspecieLegendaria) in cierre
    assert (P.mewtwo, RDF.type, P.EspecieMitica) not in cierre


def test_lanzallamas_especial(cierre):
    assert (P["mov-flamethrower"], RDF.type, P.MovimientoEspecial) in cierre
    assert (P["mov-flamethrower"], RDF.type, P.MovimientoFisico) not in cierre


def test_evolucion_deducida_y_transitiva(cierre):
    mini = v.cargar(FIXTURE)
    assert (P.charmander, P.evolucionaA, None) not in mini
    assert (P.charmander, P.evolucionaA, P.charmeleon) in cierre
    assert (P.charmeleon, P.evolucionaA, P.charizard) in cierre
    assert (P.charmander, P.evolucionaA, P.charizard) in cierre
    assert (P.charizard, P.evolucionaA, P.charmander) not in cierre


def test_cynthia_person(cierre):
    assert (P["entrenador-cynthia"], RDF.type, SCHEMA.Person) in cierre


# --- (c) sameAs --------------------------------------------------------

def test_sameas_no_apunta_a_pokeapi():
    g = v.cargar(v.ONTOLOGIA, v.ALINEAMIENTO, v.PROPIO, v.EQUIPOS)
    objetos = [str(o) for o in g.objects(None, OWL.sameAs)]
    assert objetos, "se esperaban sameAs a DBpedia"
    assert not [o for o in objetos if "pokeapi.co" in o]
    assert any("pokeapi.co" in str(o) for o in g.objects(None, RDFS.seeAlso))


# --- (d) política de IRIs ---------------------------------------------

def test_politica_de_iris(datos, onto):
    assert v.violaciones_politica(datos, onto) == []


def test_politica_detecta_iri_antiguo(onto):
    g = Graph()
    g.add((P.energibola, RDF.type, P.Movimiento))
    g.add((P["habilidad-cura-natural-x_"], RDF.type, P.Habilidad))
    assert len(v.violaciones_politica(g, onto)) == 2


@pytest.mark.parametrize("iri,ok", [
    ("variedad-charizard-mega-x", True), ("mov-energy-ball", True), ("tipo-electrico", True),
    ("generacion-4", True), ("miembro-demo-1", True), ("Energibola", False),
])
def test_patrones_basicos(iri, ok):
    assert any(re.fullmatch(rx, iri) for rx in v.POLITICA.values()) is ok


def test_equipos_cumplen_reglas_de_validacion(datos):
    nat = {s for s in datos.subjects(RDF.type, P.Naturaleza)}
    assert len(nat) == 25
    for m in datos.subjects(RDF.type, P.MiembroDeEquipo):
        var = datos.value(m, P.esDeVariedad)
        assert 1 <= int(datos.value(m, P.nivel)) <= 100
        assert datos.value(m, P.tieneNaturaleza) in nat
        assert datos.value(m, P.habilidadElegida) in set(datos.objects(var, P.tieneHabilidad)) | set(datos.objects(var, P.tieneHabilidadOculta))
        assert (datos.value(m, P.llevaObjeto), RDF.type, P.ObjetoEquipable) in datos
        movs = list(datos.objects(m, P.usaMovimiento))
        assert 1 <= len(movs) <= 4 and set(movs) <= set(datos.objects(var, P.aprendeMovimiento))
        ivs = [int(o) for p in datos.predicates(m) if str(p).startswith(v.NS + "iv") for o in datos.objects(m, p)]
        evs = [int(o) for p in datos.predicates(m) if str(p).startswith(v.NS + "ev") for o in datos.objects(m, p)]
        assert len(ivs) == 6 and all(0 <= x <= 31 for x in ivs)
        assert len(evs) == 6 and all(0 <= x <= 252 for x in evs) and sum(evs) <= 510
    for e in datos.subjects(RDF.type, P.Equipo):
        assert len(list(datos.objects(e, P.tieneMiembro))) <= 6
