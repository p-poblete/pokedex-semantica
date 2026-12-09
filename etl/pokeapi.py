#!/usr/bin/env python3
"""ETL de PokeAPI -> datos/pokeapi.ttl y datos/pokeapi-movimientos.ttl (spec §3.3).

- httpx asíncrono, como máximo 5 peticiones concurrentes, User-Agent genérico.
- Caché en disco (.cache/pokeapi/, no versionada): reanudable; una URL ya
  descargada nunca se vuelve a pedir.
- Registro (etl/logs/pokeapi.log): variedades sin movimientos y huecos.

Reglas de variedades (VARIEDADES, ver `incluir_variedad`):
  * se incluye la variedad por defecto de cada especie;
  * se incluyen las regionales (-alola, -galar, -hisui, -paldea...) y las
    megaevoluciones / regresiones primigenias (-mega, -mega-x, -mega-y, -primal);
  * el resto de formas se incluye solo si cambia tipos, estadísticas base o
    habilidades respecto a la variedad por defecto (una forma idéntica es
    cosmética) y su nombre no termina en -gmax, -totem, -starter ni
    -eternamax (formas solo de combate o exclusivas de un evento).
Criterio de objetos: ObjetoEvolutivo = objeto que exigen las cadenas evolutivas
(item o held_item); ObjetoEquipable = atributo PokeAPI «holdable-active»
(objeto con efecto útil en combate al llevarlo).
"""
import asyncio
import json
import re
import sys
import time
from decimal import Decimal
from pathlib import Path

import httpx
from rdflib import Graph, Literal, Namespace, RDF, RDFS, URIRef, XSD

RAIZ = Path(__file__).resolve().parent.parent
CACHE = RAIZ / ".cache" / "pokeapi"
LOG = RAIZ / "etl" / "logs" / "pokeapi.log"
API = "https://pokeapi.co/api/v2"
UA = "pokedex-semantica-wso/1.0 (proyecto academico de Web Semantica)"
CONCURRENCIA = 5
ESPECIES_ESPERADAS = 1025

P = Namespace("http://ejemplo.org/pokedex#")

TIPOS = {  # slug PokeAPI -> (slug IRI, nombre es); fijo: los 18 tipos del juego
    "normal": ("normal", "Normal"), "fire": ("fuego", "Fuego"), "water": ("agua", "Agua"),
    "electric": ("electrico", "Eléctrico"), "grass": ("planta", "Planta"), "ice": ("hielo", "Hielo"),
    "fighting": ("lucha", "Lucha"), "poison": ("veneno", "Veneno"), "ground": ("tierra", "Tierra"),
    "flying": ("volador", "Volador"), "psychic": ("psiquico", "Psíquico"), "bug": ("bicho", "Bicho"),
    "rock": ("roca", "Roca"), "ghost": ("fantasma", "Fantasma"), "dragon": ("dragon", "Dragón"),
    "dark": ("siniestro", "Siniestro"), "steel": ("acero", "Acero"), "fairy": ("hada", "Hada"),
}
ESTADISTICAS = {  # slug PokeAPI -> (propiedad, nombre es)
    "hp": ("psBase", "PS"), "attack": ("ataqueBase", "Ataque"), "defense": ("defensaBase", "Defensa"),
    "special-attack": ("ataqueEspBase", "Ataque Especial"),
    "special-defense": ("defensaEspBase", "Defensa Especial"), "speed": ("velocidadBase", "Velocidad"),
}
ORDINALES = ["Primera", "Segunda", "Tercera", "Cuarta", "Quinta", "Sexta", "Séptima", "Octava", "Novena"]
ROMANOS = {"i": 1, "ii": 2, "iii": 3, "iv": 4, "v": 5, "vi": 6, "vii": 7, "viii": 8, "ix": 9}
REGIONAL = re.compile(r"-(alola|galar|hisui|paldea)(-|$)")
MEGA = re.compile(r"-(mega|mega-x|mega-y|primal)$")
EXCLUIDAS = re.compile(r"-(gmax|totem|starter|eternamax|cap)$|-totem-")  # -cap: Pikachu con gorra (cosmético)


class Cliente:
    def __init__(self) -> None:
        CACHE.mkdir(parents=True, exist_ok=True)
        self.sem = asyncio.Semaphore(CONCURRENCIA)
        self.http = httpx.AsyncClient(headers={"User-Agent": UA}, timeout=60,
                                      limits=httpx.Limits(max_connections=CONCURRENCIA))
        self.huecos: list[str] = []
        self.red = 0

    async def get(self, ruta: str) -> dict | None:
        """GET /api/v2/<ruta> con caché; None si no existe (404)."""
        f = CACHE / (re.sub(r"[^a-zA-Z0-9._-]", "_", ruta.strip("/")) + ".json")
        if f.exists():
            return json.loads(f.read_text())
        url = ruta if ruta.startswith("http") else f"{API}/{ruta.strip('/')}"
        for intento in range(6):
            try:
                async with self.sem:
                    r = await self.http.get(url)
                if r.status_code == 404:
                    self.huecos.append(f"404 {url}")
                    return None
                r.raise_for_status()
                self.red += 1
                tmp = f.with_suffix(".tmp")
                tmp.write_text(r.text)
                tmp.replace(f)
                return r.json()
            except (httpx.HTTPError, json.JSONDecodeError) as e:
                if intento == 5:
                    self.huecos.append(f"fallo {url}: {e!r}")
                    return None
                await asyncio.sleep(2 ** intento)
        return None

    async def muchos(self, rutas: list[str]) -> dict[str, dict | None]:
        res = await asyncio.gather(*(self.get(r) for r in rutas))
        return dict(zip(rutas, res))

    async def cerrar(self) -> None:
        await self.http.aclose()


def nombre(names: list[dict], fallback: str) -> Literal:
    """Nombre en español con respaldo en inglés (y, en último caso, el slug)."""
    por_idioma = {n["language"]["name"]: n["name"] for n in names}
    for lang in ("es", "en"):
        if por_idioma.get(lang):
            return Literal(por_idioma[lang], lang=lang)
    return Literal(fallback.replace("-", " ").title(), lang="en")


def dec(valor: int) -> Literal:  # dm -> m y hg -> kg, siempre con un decimal (como propio.ttl)
    return Literal(f"{Decimal(valor) / 10:.1f}", datatype=XSD.decimal)


def slug_de(url: str) -> str:
    return url.rstrip("/").rsplit("/", 1)[1]


def incluir_variedad(p: dict, defecto: dict) -> bool:
    n = p["name"]
    if p["is_default"]:
        return True
    if EXCLUIDAS.search(n):
        return False
    if REGIONAL.search(n) or MEGA.search(n):
        return True
    return firma(p) != firma(defecto)


def firma(p: dict):
    return (
        frozenset(t["type"]["name"] for t in p["types"]),
        tuple(sorted((s["stat"]["name"], s["base_stat"]) for s in p["stats"])),
        frozenset((a["ability"]["name"], a["is_hidden"]) for a in p["abilities"]),
    )


async def main() -> int:
    t0 = time.time()
    c = Cliente()
    log: list[str] = []
    g = Graph()
    gm = Graph()
    for gr in (g, gm):
        gr.bind("", P)
        gr.bind("rdfs", RDFS)
        gr.bind("xsd", XSD)

    # --- especies, variedades y cadenas --------------------------------
    lista = (await c.get("pokemon-species?limit=2000"))["results"]
    print(f"{len(lista)} especies en PokeAPI", flush=True)
    especies = await c.muchos([f"pokemon-species/{s['name']}" for s in lista])
    especies = {k.split("/")[1]: v for k, v in especies.items() if v}
    print("especies descargadas", len(especies), flush=True)

    nombres_pokemon = sorted({v["pokemon"]["name"] for e in especies.values() for v in e["varieties"]})
    pokemon = await c.muchos([f"pokemon/{n}" for n in nombres_pokemon])
    pokemon = {k.split("/")[1]: v for k, v in pokemon.items() if v}
    print("pokémon descargados", len(pokemon), flush=True)

    cadenas = await c.muchos(sorted({e["evolution_chain"]["url"] for e in especies.values() if e["evolution_chain"]}))
    pokedex_lista = (await c.get("pokedex?limit=200"))["results"]
    pokedex = await c.muchos([f"pokedex/{p['name']}" for p in pokedex_lista])
    region_de_pokedex = {v["name"]: v["region"]["name"] for v in pokedex.values() if v and v.get("region")}

    # --- tipos ------------------------------------------------------------
    for slug, (iri, es) in TIPOS.items():
        t = P[f"tipo-{iri}"]
        g.add((t, RDF.type, P.Tipo))
        g.add((t, P.nombre, Literal(es, lang="es")))
    tipos = await c.muchos([f"type/{s}" for s in TIPOS])
    for k, d in tipos.items():
        t = P[f"tipo-{TIPOS[k.split('/')[1]][0]}"]
        rel = d["damage_relations"]
        for clave, prop in (("double_damage_from", P.debilContra), ("half_damage_from", P.resistenteContra),
                            ("no_damage_from", P.inmuneContra)):
            for o in rel[clave]:
                if o["name"] in TIPOS:
                    g.add((t, prop, P[f"tipo-{TIPOS[o['name']][0]}"]))

    # --- estadísticas -----------------------------------------------------
    for slug, (_, es) in ESTADISTICAS.items():
        g.add((P[f"stat-{slug}"], RDF.type, P.Estadistica))
        g.add((P[f"stat-{slug}"], P.nombre, Literal(es, lang="es")))

    # --- generaciones, regiones, juegos ------------------------------------
    gens = await c.muchos([f"generation/{n}" for n in range(1, 10)])
    for k, d in gens.items():
        if not d:
            continue
        n = int(k.split("/")[1])
        g.add((P[f"generacion-{n}"], RDF.type, P.Generacion))
        g.add((P[f"generacion-{n}"], P.nombre, Literal(f"{ORDINALES[n - 1]} generación", lang="es")))
    reg_lista = (await c.get("region?limit=100"))["results"]
    regiones = await c.muchos([f"region/{r['name']}" for r in reg_lista])
    for d in regiones.values():
        if d:
            g.add((P[f"region-{d['name']}"], RDF.type, P.Region))
            g.add((P[f"region-{d['name']}"], P.nombre, nombre(d["names"], d["name"])))
    ver_lista = (await c.get("version?limit=200"))["results"]
    versiones = await c.muchos([f"version/{v['name']}" for v in ver_lista])
    for d in versiones.values():
        if d:
            g.add((P[f"juego-{d['name']}"], RDF.type, P.Juego))
            g.add((P[f"juego-{d['name']}"], P.nombre, nombre(d["names"], d["name"])))

    # --- naturalezas ---------------------------------------------------------
    nat_lista = (await c.get("nature?limit=100"))["results"]
    naturalezas = await c.muchos([f"nature/{n['name']}" for n in nat_lista])
    for d in naturalezas.values():
        n = P[f"naturaleza-{d['name']}"]
        g.add((n, RDF.type, P.Naturaleza))
        g.add((n, P.nombre, nombre(d["names"], d["name"])))
        if d["increased_stat"] and d["decreased_stat"]:  # las 5 neutras no llevan ninguna
            g.add((n, P.aumenta, P[f"stat-{d['increased_stat']['name']}"]))
            g.add((n, P.disminuye, P[f"stat-{d['decreased_stat']['name']}"]))

    # --- disparadores y clases de daño ---------------------------------------------
    trig_lista = (await c.get("evolution-trigger?limit=100"))["results"]
    for d in (await c.muchos([f"evolution-trigger/{t['name']}" for t in trig_lista])).values():
        g.add((P[f"disparador-{d['name']}"], RDF.type, P.Disparador))
        g.add((P[f"disparador-{d['name']}"], P.nombre, nombre(d["names"], d["name"])))
    for slug, es in (("physical", "Físico"), ("special", "Especial"), ("status", "Estado")):
        g.add((P[f"danio-{slug}"], RDF.type, P.ClaseDeDanio))
        g.add((P[f"danio-{slug}"], P.nombre, Literal(es, lang="es")))

    # --- especies y variedades ------------------------------------------------------
    habilidades: set[str] = set()
    movimientos: set[str] = set()
    sin_mov: list[str] = []
    excluidas: list[str] = []
    n_var = 0
    for slug in sorted(especies, key=lambda s: especies[s]["id"]):
        e = especies[slug]
        s = P[slug]
        g.add((s, RDF.type, P.EspeciePokemon))
        g.add((s, P.nombre, nombre(e["names"], slug)))
        g.add((s, P.idNacional, Literal(e["id"], datatype=XSD.integer)))
        g.add((s, P.esLegendaria, Literal(bool(e["is_legendary"]))))
        g.add((s, P.esMitica, Literal(bool(e["is_mythical"]))))
        g.add((s, P.esBebe, Literal(bool(e["is_baby"]))))
        g.add((s, P.debutaEn, P[f"generacion-{ROMANOS[e['generation']['name'].split('-')[1]]}"]))
        g.add((s, RDFS.seeAlso, URIRef(f"{API}/pokemon-species/{slug}")))
        for pn in e["pokedex_numbers"]:
            r = region_de_pokedex.get(pn["pokedex"]["name"])
            if r:
                g.add((s, P.apareceEn, P[f"region-{r}"]))
        defecto_n = next((v["pokemon"]["name"] for v in e["varieties"] if v["is_default"]), None)
        if defecto_n is None or defecto_n not in pokemon:
            c.huecos.append(f"{slug}: sin variedad por defecto")
            continue
        defecto = pokemon[defecto_n]
        for v in e["varieties"]:
            p = pokemon.get(v["pokemon"]["name"])
            if p is None:
                continue
            if not incluir_variedad(p, defecto):
                excluidas.append(p["name"])
                continue
            n_var += 1
            vi = P[f"variedad-{p['name']}"]
            g.add((s, P.tieneVariedad, vi))
            if p["is_default"]:
                g.add((s, P.variedadPorDefecto, vi))
                etiqueta = None
            else:
                etiqueta = p["name"][len(slug) + 1:] if p["name"].startswith(slug + "-") else p["name"]
            base = g.value(s, P.nombre)
            g.add((vi, RDF.type, P.Variedad))
            g.add((vi, P.idPokeApi, Literal(p["id"], datatype=XSD.integer)))  # nº de /pokemon: sprite de la forma
            g.add((vi, P.nombre, Literal(str(base) + (f" ({etiqueta.replace('-', ' ').title()})" if etiqueta else ""),
                                          lang=base.language)))
            g.add((vi, P.altura, dec(p["height"])))
            g.add((vi, P.peso, dec(p["weight"])))
            for t in p["types"]:
                if t["type"]["name"] in TIPOS:
                    g.add((vi, P.esDeTipo, P[f"tipo-{TIPOS[t['type']['name']][0]}"]))
            for st in p["stats"]:
                g.add((vi, P[ESTADISTICAS[st["stat"]["name"]][0]], Literal(st["base_stat"], datatype=XSD.integer)))
            for a in p["abilities"]:
                habilidades.add(a["ability"]["name"])
                g.add((vi, P.tieneHabilidadOculta if a["is_hidden"] else P.tieneHabilidad,
                       P[f"habilidad-{a['ability']['name']}"]))
            movs = {m["move"]["name"] for m in p["moves"]}  # unión de todos los grupos de versiones
            if not movs:
                sin_mov.append(p["name"])
            for m in sorted(movs):
                movimientos.add(m)
                gm.add((vi, P.aprendeMovimiento, P[f"mov-{m}"]))

    # --- evoluciones reificadas -----------------------------------------------------------
    objetos_evo: set[str] = set()
    n_evo = 0

    def evoluciones(nodo: dict):
        desde = nodo["species"]["name"]
        for h in nodo["evolves_to"]:
            yield desde, h
            yield from evoluciones(h)

    for ch in cadenas.values():
        if not ch:
            continue
        for desde, h in evoluciones(ch["chain"]):
            hacia = h["species"]["name"]
            if desde not in especies or hacia not in especies:
                c.huecos.append(f"evolución con especie desconocida: {desde}->{hacia}")
                continue
            ev = P[f"evolucion-{desde}-{hacia}"]
            g.add((ev, RDF.type, P.Evolucion))
            g.add((ev, P.desde, P[desde]))
            g.add((ev, P.hacia, P[hacia]))
            n_evo += 1
            dets = h["evolution_details"]
            if not dets:
                continue
            disp = dets[0]["trigger"]["name"]  # disparador funcional: el del primer detalle
            g.add((ev, P.disparador, P[f"disparador-{disp}"]))
            mismos = [d for d in dets if d["trigger"]["name"] == disp]
            niveles = [d["min_level"] for d in mismos if d.get("min_level")]
            if niveles:
                g.add((ev, P.nivelMinimo, Literal(min(niveles), datatype=XSD.integer)))
            for d in mismos:
                for clave in ("item", "held_item"):
                    if d.get(clave):
                        objetos_evo.add(d[clave]["name"])
                        g.add((ev, P.requiereObjeto, P[f"objeto-{d[clave]['name']}"]))

    # --- objetos -----------------------------------------------------------------------------
    attr = await c.get("item-attribute/holdable-active")
    equipables = {i["name"] for i in attr["items"]}
    todos = sorted(objetos_evo | equipables)
    for k, d in (await c.muchos([f"item/{i}" for i in todos])).items():
        if not d:
            continue
        o = P[f"objeto-{d['name']}"]
        g.add((o, RDF.type, P.Objeto))
        g.add((o, P.nombre, nombre(d["names"], d["name"])))
        if d["name"] in objetos_evo:
            g.add((o, RDF.type, P.ObjetoEvolutivo))
        if d["name"] in equipables:
            g.add((o, RDF.type, P.ObjetoEquipable))

    # --- habilidades ---------------------------------------------------------------------------
    for d in (await c.muchos([f"ability/{a}" for a in sorted(habilidades)])).values():
        if d:
            g.add((P[f"habilidad-{d['name']}"], RDF.type, P.Habilidad))
            g.add((P[f"habilidad-{d['name']}"], P.nombre, nombre(d["names"], d["name"])))
            es = [e["flavor_text"] for e in d["flavor_text_entries"] if e["language"]["name"] == "es"]
            if es:  # el texto más reciente de la Pokédex en español
                g.add((P[f"habilidad-{d['name']}"], P.descripcion, Literal(" ".join(es[-1].split()), lang="es")))

    # --- movimientos ------------------------------------------------------------------------------
    for k, d in (await c.muchos([f"move/{m}" for m in sorted(movimientos)])).items():
        if not d:
            continue
        m = P[f"mov-{d['name']}"]
        g.add((m, RDF.type, P.Movimiento))
        g.add((m, P.nombre, nombre(d["names"], d["name"])))
        if d["type"]["name"] in TIPOS:
            g.add((m, P.tipoDeMovimiento, P[f"tipo-{TIPOS[d['type']['name']][0]}"]))
        else:
            c.huecos.append(f"movimiento {d['name']}: tipo fuera de los 18 ({d['type']['name']})")
        if d["power"] is not None:
            g.add((m, P.potencia, Literal(d["power"], datatype=XSD.integer)))
        g.add((m, P.claseDeDanio, P[f"danio-{d['damage_class']['name']}"]))
        if (d.get("meta") or {}).get("category", {}).get("name") == "heal":
            g.add((m, P.esCurativo, Literal(True)))

    # --- salida ---------------------------------------------------------------------------------------
    n_esp = len(list(g.subjects(RDF.type, P.EspeciePokemon)))
    (RAIZ / "datos").mkdir(exist_ok=True)
    g.serialize(RAIZ / "datos" / "pokeapi.ttl", format="turtle")
    gm.serialize(RAIZ / "datos" / "pokeapi-movimientos.ttl", format="turtle")
    LOG.parent.mkdir(parents=True, exist_ok=True)
    lineas = [
        f"especies={n_esp} variedades={n_var} evoluciones={n_evo} movimientos={len(movimientos)} "
        f"habilidades={len(habilidades)} objetos={len(todos)}",
        f"triples pokeapi={len(g)} pokeapi-movimientos={len(gm)}; peticiones de red={c.red}; {time.time() - t0:.0f} s",
        f"variedades excluidas por la regla ({len(excluidas)}): " + ", ".join(sorted(excluidas)),
        f"variedades sin movimientos en PokeAPI ({len(sin_mov)}): " + ", ".join(sin_mov),
        f"huecos ({len(c.huecos)}):", *c.huecos,
    ]
    LOG.write_text("\n".join(lineas) + "\n")
    print("\n".join(lineas[:2]), flush=True)
    await c.cerrar()
    if n_esp != ESPECIES_ESPERADAS:
        print(f"ERROR: {n_esp} especies, se esperaban {ESPECIES_ESPERADAS}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
