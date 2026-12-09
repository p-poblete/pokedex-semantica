"""Lectura y análisis de equipos. Los identificadores se validan antes de llegar aquí."""
import re

from rdflib import URIRef

from . import calculo as c
from .sparql import NS, PREFIJOS, ask, consulta_n, filas, local, parametrizar

ID_EQUIPO = r"^[a-z0-9-]{1,40}$"


class IdInvalido(ValueError):
    pass


def iri(id_: str) -> URIRef:
    if not isinstance(id_, str) or not re.fullmatch(ID_EQUIPO, id_):
        raise IdInvalido(f"Identificador no válido «{id_}»: use 1-40 caracteres de a-z, 0-9 y guion")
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
    pat = " ".join(f"?var :{b} ?b{s} . OPTIONAL {{ ?mi :iv{s} ?iv{s} }} OPTIONAL {{ ?mi :ev{s} ?ev{s} }}"
                   for s, b, _ in c.STATS.values())
    q = PREFIJOS + f"""SELECT ?mi ?mote ?nivel ?var ?nomVar ?numero ?aumenta ?disminuye ?naturaleza {sel}
        WHERE {{ VALUES ?equipo {{ :equipo-demo }} ?equipo :tieneMiembro ?mi .
          ?mi :esDeVariedad ?var ; :nivel ?nivel . ?var :nombre ?nomVar . {pat}
          OPTIONAL {{ ?mi :mote ?mote }}
          OPTIONAL {{ ?esp :tieneVariedad ?var ; :idNacional ?numero }}
          OPTIONAL {{ ?mi :tieneNaturaleza ?nat . ?nat :nombre ?naturaleza
                     OPTIONAL {{ ?nat :aumenta ?aumenta ; :disminuye ?disminuye }} }} }}"""
    tipos: dict[str, list[str]] = {}
    for f in filas(PREFIJOS + parametrizar(
            "SELECT ?mi ?t WHERE { VALUES ?equipo { :equipo-demo } ?equipo :tieneMiembro ?mi . ?mi :esDeVariedad ?v . ?v :esDeTipo ?t }",
            equipo=iri(id_))):
        tipos.setdefault(f["mi"], []).append(local(f["t"]).removeprefix("tipo-"))
    por_iri = {v[2]: k for k, v in c.STATS.items()}
    config: dict[str, dict] = {}
    for f in filas(PREFIJOS + parametrizar(
            "SELECT ?mi ?p ?o ?on WHERE { VALUES ?equipo { :equipo-demo } ?equipo :tieneMiembro ?mi . "
            "VALUES ?p { :habilidadElegida :llevaObjeto :usaMovimiento :tieneNaturaleza } ?mi ?p ?o "
            "OPTIONAL { ?o :nombre ?on } }", equipo=iri(id_))):
        d = config.setdefault(f["mi"], {"movimientos": [], "nombres": {}})
        if "on" in f:
            d["nombres"][local(f["o"])] = f["on"]
        if local(f["p"]) == "usaMovimiento":
            if local(f["o"]) not in d["movimientos"]:
                d["movimientos"].append(local(f["o"]))
        else:
            d[{"habilidadElegida": "habilidad", "llevaObjeto": "objeto", "tieneNaturaleza": "naturalezaId"}[local(f["p"])]] = local(f["o"])
    res = []
    for f in filas(parametrizar(q, equipo=iri(id_))):
        ivs = {k: f.get(f"iv{v[0]}", 31) for k, v in c.STATS.items()}
        evs = {k: f.get(f"ev{v[0]}", 0) for k, v in c.STATS.items()}
        bases = {k: f[f"b{v[0]}"] for k, v in c.STATS.items()}
        res.append({
            "id": local(f["mi"]), "mote": f.get("mote"), "variedad": local(f["var"]), "nombre": f["nomVar"], "numero": f.get("numero"),
            "nivel": f["nivel"], "naturaleza": f.get("naturaleza"),
            "tipos": sorted(tipos.get(f["mi"], [])),
            "variedadId": local(f["var"]), "iv": ivs, "ev": evs,
            "habilidad": config.get(f["mi"], {}).get("habilidad"), "objeto": config.get(f["mi"], {}).get("objeto"),
            "naturalezaId": config.get(f["mi"], {}).get("naturalezaId"),
            "movimientos": sorted(config.get(f["mi"], {}).get("movimientos", [])),
            "nombres": config.get(f["mi"], {}).get("nombres", {}),  # id → nombre en español, para mostrar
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
