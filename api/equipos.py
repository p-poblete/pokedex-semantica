"""Lectura y análisis de equipos. Los identificadores se validan antes de llegar aquí."""
import re

from rdflib import URIRef

from . import calculo as c
from .sparql import NS, PREFIJOS, ask, consulta_n, filas, local, parametrizar

ID_EQUIPO = r"^[a-z0-9-]{1,40}$"


def iri(id_: str) -> URIRef:
    assert re.fullmatch(ID_EQUIPO, id_)
    return URIRef(NS + id_)


def existe(id_: str) -> bool:
    return bool(re.fullmatch(ID_EQUIPO, id_)) and ask(PREFIJOS + parametrizar(
        "ASK { VALUES ?e { :equipo-demo } ?e a :Equipo }", e=iri(id_)))


def listar() -> list[dict]:
    q = PREFIJOS + """SELECT ?e ?nombre (COUNT(?m) AS ?miembros)
        WHERE { ?e a :Equipo ; :nombre ?nombre . OPTIONAL { ?e :tieneMiembro ?m } }
        GROUP BY ?e ?nombre ORDER BY ?nombre"""
    return [{"id": local(f["e"]), "nombre": f["nombre"], "miembros": f["miembros"]}
            for f in filas(q) if re.fullmatch(ID_EQUIPO, local(f["e"]))]


def tabla_tipos() -> tuple[dict, dict]:
    """(relaciones por tipo defensor, nombres) desde el grafo."""
    tabla = {t: {"debil": set(), "resiste": set(), "inmune": set()} for t in c.TIPOS}
    clave = {"debilContra": "debil", "resistenteContra": "resiste", "inmuneContra": "inmune"}
    for f in filas(PREFIJOS + "SELECT ?d ?r ?a WHERE { VALUES ?r { :debilContra :resistenteContra :inmuneContra } ?d ?r ?a }"):
        tabla[local(f["d"]).removeprefix("tipo-")][clave[local(f["r"])]].add(local(f["a"]).removeprefix("tipo-"))
    nombres = {local(f["t"]).removeprefix("tipo-"): f["n"]
               for f in filas(PREFIJOS + "SELECT ?t ?n WHERE { ?t a :Tipo ; :nombre ?n }")}
    return tabla, nombres


def miembros(id_: str) -> list[dict]:
    sel = " ".join(f"?iv{s} ?ev{s} ?b{s}" for s, _, _ in c.STATS.values())
    pat = " ".join(f"?mi :iv{s} ?iv{s} ; :ev{s} ?ev{s} . ?var :{b} ?b{s} ." for s, b, _ in c.STATS.values())
    q = PREFIJOS + f"""SELECT ?mi ?mote ?nivel ?var ?nomVar ?aumenta ?disminuye ?naturaleza {sel}
        WHERE {{ VALUES ?equipo {{ :equipo-demo }} ?equipo :tieneMiembro ?mi .
          ?mi :esDeVariedad ?var ; :nivel ?nivel . ?var :nombre ?nomVar . {pat}
          OPTIONAL {{ ?mi :mote ?mote }}
          OPTIONAL {{ ?mi :tieneNaturaleza ?nat . ?nat :nombre ?naturaleza
                     OPTIONAL {{ ?nat :aumenta ?aumenta ; :disminuye ?disminuye }} }} }}"""
    tipos: dict[str, list[str]] = {}
    for f in filas(PREFIJOS + parametrizar(
            "SELECT ?mi ?t WHERE { VALUES ?equipo { :equipo-demo } ?equipo :tieneMiembro ?mi . ?mi :esDeVariedad ?v . ?v :esDeTipo ?t }",
            equipo=iri(id_))):
        tipos.setdefault(f["mi"], []).append(local(f["t"]).removeprefix("tipo-"))
    por_iri = {v[2]: k for k, v in c.STATS.items()}
    res = []
    for f in filas(parametrizar(q, equipo=iri(id_))):
        ivs = {k: f[f"iv{v[0]}"] for k, v in c.STATS.items()}
        evs = {k: f[f"ev{v[0]}"] for k, v in c.STATS.items()}
        bases = {k: f[f"b{v[0]}"] for k, v in c.STATS.items()}
        res.append({
            "id": local(f["mi"]), "mote": f.get("mote"), "variedad": local(f["var"]), "nombre": f["nomVar"],
            "nivel": f["nivel"], "naturaleza": f.get("naturaleza"),
            "tipos": sorted(tipos.get(f["mi"], [])),
            "estadisticas": c.estadisticas_reales(
                bases, ivs, evs, f["nivel"],
                por_iri.get(local(f["aumenta"])) if "aumenta" in f else None,
                por_iri.get(local(f["disminuye"])) if "disminuye" in f else None),
        })
    return sorted(res, key=lambda m: (len(m["id"]), m["id"]))


def analisis(id_: str) -> dict:
    tabla, nombres = tabla_tipos()
    ms = miembros(id_)
    defensiva = []
    for atk in c.TIPOS:
        mults = [{"miembro": m["id"], "multiplicador": c.multiplicador(m["tipos"], atk, tabla)} for m in ms]
        valores = [x["multiplicador"] for x in mults]
        defensiva.append({
            "tipo": atk, "nombre": nombres.get(atk, atk), "multiplicadores": mults,
            "debiles": sum(v > 1 for v in valores), "resistentes": sum(0 < v < 1 for v in valores),
            "inmunes": sum(v == 0 for v in valores), "compartida": sum(v > 1 for v in valores) >= 3})
    return {
        "equipo": id_, "miembros": ms, "defensiva": defensiva,
        "debilidadesCompartidas": [d["tipo"] for d in defensiva if d["compartida"]],
        "ofensiva": filas(parametrizar(consulta_n(4).codigo, equipo=iri(id_))),
    }


def sugerencias(id_: str) -> dict:
    res = filas(parametrizar(consulta_n(5).codigo, equipo=iri(id_)))
    return {"equipo": id_, "sugerencias": res,
            "mensaje": None if res else "el equipo no tiene debilidades compartidas"}
