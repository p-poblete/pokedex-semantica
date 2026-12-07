"""Verificación de la ontología v2 (corte 1).

- HermiT (vía owlready2) sobre ontología + propio + equipos-ejemplo.
- Utilidades compartidas con los tests: carga de grafos y política de IRIs.
Uso: .venv/bin/python scripts/verificar_ontologia.py
"""
import re
import sys
import tempfile
from pathlib import Path

from rdflib import Graph, Namespace, RDF, URIRef

RAIZ = Path(__file__).resolve().parent.parent
NS = "http://ejemplo.org/pokedex#"
P = Namespace(NS)
ONTOLOGIA = RAIZ / "ontologia" / "pokedex.owl"
ALINEAMIENTO = RAIZ / "ontologia" / "alineamiento.ttl"
PROPIO = RAIZ / "datos" / "propio.ttl"
EQUIPOS = RAIZ / "datos" / "equipos-ejemplo.ttl"

_SLUG = r"[a-z0-9]+(?:-[a-z0-9]+)*"
# Política de IRIs (spec §3.1) por clase del individuo.
POLITICA = {
    "EspeciePokemon": rf"(?!(?:variedad|tipo|mov|habilidad|naturaleza|objeto|stat|generacion|region|juego|evolucion|disparador|danio|entrenador|equipo|miembro)-){_SLUG}",
    "Variedad": rf"variedad-{_SLUG}",
    "Tipo": r"tipo-[a-z]+",
    "Movimiento": rf"mov-{_SLUG}",
    "Habilidad": rf"habilidad-{_SLUG}",
    "Naturaleza": rf"naturaleza-{_SLUG}",
    "Objeto": rf"objeto-{_SLUG}",
    "Estadistica": rf"stat-{_SLUG}",
    "Generacion": r"generacion-[0-9]+",
    "Region": rf"region-{_SLUG}",
    "Juego": rf"juego-{_SLUG}",
    "Evolucion": rf"evolucion-{_SLUG}",
    "Disparador": rf"disparador-{_SLUG}",
    "ClaseDeDanio": rf"danio-{_SLUG}",
    "Entrenador": rf"entrenador-{_SLUG}",
    "Equipo": r"equipo-[a-z0-9-]{1,33}",
    "MiembroDeEquipo": r"miembro-[a-z0-9]+(?:-[a-z0-9]+)*-[0-9]+",
}


def cargar(*rutas) -> Graph:
    g = Graph()
    for r in rutas:
        r = Path(r)
        g.parse(r, format="xml" if r.suffix == ".owl" else "turtle")
    return g


def violaciones_politica(datos: Graph, vocabulario: Graph) -> list[str]:
    """IRIs del espacio :  usados en `datos` que no siguen la política."""
    vocab = {s for s in vocabulario.subjects() if isinstance(s, URIRef)}
    clases_pol = {P[c]: re.compile(rx) for c, rx in POLITICA.items()}
    # subclases (ObjetoEquipable ⊑ Objeto...) para resolver el patrón
    padre = {s: o for s, o in vocabulario.subject_objects(
        URIRef("http://www.w3.org/2000/01/rdf-schema#subClassOf")) if o in clases_pol}
    errores = []
    nodos = {n for t in datos for n in t if isinstance(n, URIRef) and str(n).startswith(NS)}
    for n in sorted(nodos):
        if n in vocab:
            continue
        local = str(n)[len(NS):]
        tipos = set(datos.objects(n, RDF.type))
        patrones = [clases_pol[padre.get(t, t)] for t in tipos if padre.get(t, t) in clases_pol]
        if not patrones:
            errores.append(f"{local}: sin clase con política")
        elif not all(p.fullmatch(local) for p in patrones):
            errores.append(f"{local}: no cumple la política")
    # coherencia de los nodos Evolucion con desde/hacia
    for e in datos.subjects(RDF.type, P.Evolucion):
        d, h = datos.value(e, P.desde), datos.value(e, P.hacia)
        if str(e) != f"{NS}evolucion-{str(d)[len(NS):]}-{str(h)[len(NS):]}":
            errores.append(f"{str(e)[len(NS):]}: no coincide con desde/hacia")
    return errores


def verificar_hermit(extra: Graph | None = None) -> dict:
    """Devuelve {'consistente': bool, 'clases_inconsistentes': [...]}."""
    from owlready2 import World, sync_reasoner_hermit
    from owlready2.base import OwlReadyInconsistentOntologyError

    g = cargar(ONTOLOGIA, PROPIO, EQUIPOS)
    if extra is not None:
        g += extra
    with tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp) / "todo.owl"
        g.serialize(f, format="xml")
        w = World()
        w.get_ontology(f.as_uri()).load()
        try:
            sync_reasoner_hermit(w, infer_property_values=False)
        except OwlReadyInconsistentOntologyError:
            return {"consistente": False, "clases_inconsistentes": []}
        malas = [str(c) for c in w.inconsistent_classes()]
    return {"consistente": not malas, "clases_inconsistentes": malas}


def main() -> int:
    r = verificar_hermit()
    print("HermiT:", "consistente" if r["consistente"] else f"INCONSISTENTE {r['clases_inconsistentes']}")
    onto = cargar(ONTOLOGIA)
    errs = violaciones_politica(cargar(PROPIO, EQUIPOS), onto)
    print("Política de IRIs:", "ok" if not errs else errs)
    return 0 if r["consistente"] and not errs else 1


if __name__ == "__main__":
    sys.exit(main())
