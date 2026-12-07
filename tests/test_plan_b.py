"""El plan B de etl/razonar.py (spec §8) produce las inferencias de C4 sin owlrl."""
import sys
from pathlib import Path

from rdflib import Graph, Namespace, RDF

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "etl"))
import razonar  # noqa: E402

P = Namespace("http://ejemplo.org/pokedex#")
SCHEMA = Namespace("http://schema.org/")


def test_plan_b_cubre_c4():
    g = Graph()
    g.parse(RAIZ / "ontologia" / "pokedex.owl", format="xml")
    g.parse(RAIZ / "ontologia" / "alineamiento.ttl")
    g.parse(RAIZ / "tests" / "fixtures" / "mini.ttl")
    razonar.plan_b(g)
    assert (P.mewtwo, RDF.type, P.EspecieLegendaria) in g
    assert (P["mov-flamethrower"], RDF.type, P.MovimientoEspecial) in g
    assert (P.charmander, P.evolucionaA, P.charizard) in g
    assert (P["entrenador-cynthia"], RDF.type, SCHEMA.Person) in g
