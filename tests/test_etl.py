"""Corte 2: tests sin red sobre los .ttl generados por el ETL (C3, C4, C5 y coherencia)."""
from collections import defaultdict

import pytest
from rdflib import Graph, Literal, Namespace, OWL, RDF, RDFS, URIRef

import verificar_ontologia as v

P = v.P
SCHEMA = Namespace("http://schema.org/")
DATOS = v.RAIZ / "datos"


@pytest.fixture(scope="module")
def pokeapi():
    return v.cargar(DATOS / "pokeapi.ttl")


@pytest.fixture(scope="module")
def movimientos():
    return v.cargar(DATOS / "pokeapi-movimientos.ttl")


@pytest.fixture(scope="module")
def propio():
    return v.cargar(v.PROPIO)


@pytest.fixture(scope="module")
def completo():
    """Núcleo afirmado + lo inferido (lo que verá Fuseki en la unión)."""
    return v.cargar(v.ONTOLOGIA, v.ALINEAMIENTO, v.PROPIO, DATOS / "pokeapi.ttl", v.EQUIPOS,
                    DATOS / "inferido.ttl")


# --- C3 ------------------------------------------------------------------

def test_c3_1025_especies_con_variedad_completa(pokeapi):
    especies = set(pokeapi.subjects(RDF.type, P.EspeciePokemon))
    assert len(especies) == 1025
    assert len({pokeapi.value(e, P.idNacional) for e in especies}) == 1025
    for e in especies:
        vd = pokeapi.value(e, P.variedadPorDefecto)
        assert vd is not None, e
        assert (e, P.tieneVariedad, vd) in pokeapi
        assert list(pokeapi.objects(vd, P.esDeTipo)), vd
        for prop in ("psBase", "ataqueBase", "defensaBase", "ataqueEspBase", "defensaEspBase", "velocidadBase"):
            assert pokeapi.value(vd, P[prop]) is not None, (vd, prop)
        assert list(pokeapi.objects(vd, P.tieneHabilidad)), vd
        assert (e, RDFS.seeAlso, None) in pokeapi


def test_variedades_con_movimientos_o_registradas(pokeapi, movimientos):
    con = set(movimientos.subjects(P.aprendeMovimiento, None))
    sin = [vd for vd in pokeapi.subjects(RDF.type, P.Variedad) if vd not in con]
    assert len(sin) < 0.15 * len(list(pokeapi.subjects(RDF.type, P.Variedad)))
    assert not set(pokeapi.predicates()) & {P.aprendeMovimiento}  # van en pokeapi-movimientos
    assert set(movimientos.predicates()) == {P.aprendeMovimiento}


# --- C4 (grafo real) ---------------------------------------------------------

def test_c4_deducciones(completo, pokeapi):
    assert (P.mewtwo, RDF.type, P.EspecieLegendaria) in completo
    assert (P.mewtwo, RDF.type, P.EspecieLegendaria) not in pokeapi  # se deduce
    assert (P["mov-flamethrower"], RDF.type, P.MovimientoEspecial) in completo
    assert (P["mov-flamethrower"], RDF.type, P.MovimientoEspecial) not in pokeapi
    assert (P.charmander, P.evolucionaA, P.charizard) in completo
    assert (P.charmander, P.evolucionaA, P.charizard) not in pokeapi
    assert (P["entrenador-cynthia"], RDF.type, SCHEMA.Person) in completo


# --- C5 -------------------------------------------------------------------------

def test_c5_wikidata():
    w = v.cargar(DATOS / "wikidata.ttl")
    por_especie = defaultdict(list)
    for s, o in w.subject_objects(OWL.sameAs):
        por_especie[s].append(o)
        assert str(o).startswith("http://www.wikidata.org/entity/Q"), o
        assert "pokeapi.co" not in str(o)
    assert len(w) == len(por_especie)  # solo owl:sameAs, uno por especie
    assert all(len(o) == 1 for o in por_especie.values())
    assert len(por_especie) >= 0.95 * 1025
    assert len({o[0] for o in por_especie.values()}) == len(por_especie)  # ítems distintos


# --- coherencia entre fuentes ---------------------------------------------------------

TABLA = (P.debilContra, P.resistenteContra, P.inmuneContra)


def test_tabla_de_tipos_igual(propio, pokeapi):
    for t in set(propio.subjects(RDF.type, P.Tipo)):
        for rel in TABLA:
            assert set(propio.objects(t, rel)) == set(pokeapi.objects(t, rel)), (t, rel)
    assert len(set(pokeapi.subjects(RDF.type, P.Tipo))) == 18


def test_naturalezas(pokeapi, propio):
    nat = set(pokeapi.subjects(RDF.type, P.Naturaleza))
    assert len(nat) == 25
    neutras = [n for n in nat if (n, P.aumenta, None) not in pokeapi]
    assert len(neutras) == 5
    for n in neutras:
        assert (n, P.disminuye, None) not in pokeapi and (n, P.disminuye, None) not in propio
    for n in nat - set(neutras):
        assert (n, P.disminuye, None) in pokeapi


def _valor(o):
    return o.toPython() if isinstance(o, Literal) else o


def test_propiedades_funcionales_sin_dos_valores(onto_funcionales):
    g, funcionales = onto_funcionales
    conflictos = []
    for prop in funcionales:
        vals = defaultdict(set)
        for s, o in g.subject_objects(prop):
            vals[s].add(_valor(o))
        conflictos += [(prop, s, x) for s, x in vals.items() if len(x) > 1]
    assert not conflictos, conflictos[:5]


@pytest.fixture(scope="module")
def onto_funcionales():
    o = v.cargar(v.ONTOLOGIA)
    f = set(o.subjects(RDF.type, OWL.FunctionalProperty))
    g = v.cargar(v.PROPIO, DATOS / "pokeapi.ttl", v.EQUIPOS)
    return g, f


def test_id_nacional_unico(pokeapi, propio):
    g = pokeapi + propio
    for s in set(g.subjects(P.idNacional, None)):
        assert len({_valor(o) for o in g.objects(s, P.idNacional)}) == 1, s


def test_politica_de_iris_en_pokeapi(pokeapi):
    assert v.violaciones_politica(pokeapi, v.cargar(v.ONTOLOGIA)) == []


def test_equipos_ejemplo_siguen_siendo_validos(propio, pokeapi, movimientos):
    g = v.cargar(v.PROPIO, DATOS / "pokeapi.ttl", DATOS / "pokeapi-movimientos.ttl", v.EQUIPOS)
    miembros = list(g.subjects(RDF.type, P.MiembroDeEquipo))
    assert len(miembros) >= 5
    por_especie = {vd: e for e in g.subjects(RDF.type, P.EspeciePokemon) for vd in g.objects(e, P.tieneVariedad)}
    for m in miembros:
        vd = g.value(m, P.esDeVariedad)
        assert (vd, RDF.type, P.Variedad) in g, vd
        aprende = set(g.objects(vd, P.aprendeMovimiento))
        if not aprende:  # sin movimientos propios: los de la variedad por defecto de su especie
            aprende = set(g.objects(g.value(por_especie[vd], P.variedadPorDefecto), P.aprendeMovimiento))
        for mov in g.objects(m, P.usaMovimiento):
            assert mov in aprende, (m, mov)
        hab = g.value(m, P.habilidadElegida)
        assert hab in set(g.objects(vd, P.tieneHabilidad)) | set(g.objects(vd, P.tieneHabilidadOculta)), (m, hab)
        assert (g.value(m, P.llevaObjeto), RDF.type, P.ObjetoEquipable) in g
        assert (g.value(m, P.tieneNaturaleza), RDF.type, P.Naturaleza) in g
