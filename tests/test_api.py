"""Corte 3: API de lectura. Unitarios sin red; integración contra Fuseki (se salta si no responde)."""
import httpx
import pytest
from fastapi.testclient import TestClient

from api import calculo as c
from api import pokeapi
from api.main import app
from api.sparql import catalogo, parametrizar

cliente = TestClient(app)

TABLA = {
    "agua": {"debil": {"planta", "electrico"}, "resiste": {"acero", "fuego", "agua", "hielo"}, "inmune": set()},
    "volador": {"debil": {"roca", "electrico", "hielo"}, "resiste": {"planta", "lucha", "bicho"}, "inmune": {"tierra"}},
    "tierra": {"debil": {"agua", "planta", "hielo"}, "resiste": {"veneno", "roca"}, "inmune": {"electrico"}},
    "acero": {"debil": {"fuego", "lucha", "tierra"}, "resiste": {"acero", "hielo"}, "inmune": {"veneno"}},
}


@pytest.mark.parametrize("tipos,atacante,esperado", [
    (["agua", "volador"], "electrico", 4),
    (["agua", "tierra"], "electrico", 0),       # la inmunidad anula la debilidad de Agua
    (["agua"], "electrico", 2),
    (["agua", "acero"], "hielo", 0.25),
    (["agua", "volador"], "planta", 1),         # +1 y -1 se compensan
    (["agua"], "normal", 1),                    # sin relación
])
def test_multiplicador(tipos, atacante, esperado):
    assert c.multiplicador(tipos, atacante, TABLA) == esperado


def test_estadisticas_reales():
    # Gyarados nivel 50, IV 31, EV 4/252: PS 171 y Ataque 194 con naturaleza Firme (+Ataque)
    assert c.estadistica_real("ps", 95, 31, 4, 50) == 171
    assert c.estadistica_real("ataque", 125, 31, 252, 50, 110) == 194
    assert c.estadistica_real("ataqueEsp", 60, 31, 0, 50, 90) == 72
    assert c.estadistica_real("ps", 1, 0, 0, 1) == 11


def test_slug_tipo():
    assert c.slug_tipo("Eléctrico") == "electrico"
    assert c.slug_tipo("agua") == "agua"
    assert c.slug_tipo("agua; DROP") is None


def test_parametrizar_solo_sustituye_values():
    from rdflib import URIRef
    q = parametrizar("VALUES ?equipo { :equipo-demo } ?x ?y ?z", equipo=URIRef("http://ejemplo.org/pokedex#equipo-x"))
    assert q == "VALUES ?equipo { <http://ejemplo.org/pokedex#equipo-x> } ?x ?y ?z"


def test_catalogo():
    cat = catalogo()
    assert len(cat) == 10
    assert [n[:2] for n in cat] == [f"{i:02d}" for i in range(1, 11)]
    assert not cat["09-crear-editar-borrar-equipos"].ejecutable
    assert {n[:2] for n, q in cat.items() if q.usa_equipo} == {"03", "04", "05", "07", "08"}
    assert all(q.cabecera for q in cat.values())


@pytest.mark.parametrize("url", [
    "/especies?tipo=zzz", "/especies?noDebilA=fuego%27", "/especies?clase=otra", "/especies?gen=10",
    "/especies/0", "/especies/1026", "/especies/abc", "/procedencia/2000",
    "/equipos/Mal_Id", "/equipos/a%20b/analisis", "/equipos/" + "a" * 41 + "/sugerencias",
])
def test_parametros_invalidos(url):
    assert cliente.get(url).status_code in (400, 422)


def test_consulta_inexistente_y_update():
    assert cliente.post("/consultas/no-existe").status_code == 404
    assert cliente.post("/consultas/..%2Fdatos").status_code == 404
    assert cliente.post("/consultas/09-crear-editar-borrar-equipos").status_code == 405
    assert cliente.post("/consultas/03-cobertura-defensiva-del-equipo?equipo=Mal_Id").status_code == 422


def test_consulta_10_aviso_si_falla(monkeypatch):
    def falla(*a, **k):
        raise __import__("api.sparql", fromlist=["x"]).ConsultaFallida("timeout")
    monkeypatch.setattr("api.main.consultar", falla)
    r = cliente.post("/consultas/10-consulta-federada-wikidata")
    assert r.status_code == 200 and r.json()["aviso"] == "Wikidata no disponible"


def test_pokeapi_sin_red_no_lanza(monkeypatch):
    def cae(*a, **k):
        raise httpx.ConnectError("sin red")
    monkeypatch.setattr(httpx.Client, "get", cae)
    pokeapi._cache.clear()
    datos, aviso = pokeapi.en_vivo(1)
    assert datos is None and "PokeAPI no disponible" in aviso


# --- Integración (requiere Fuseki: make dev) ---------------------------------------------------

@pytest.fixture(scope="module")
def fuseki():
    import os
    os.environ.setdefault("FUSEKI_URL", "http://127.0.0.1:3030/pokedex")
    try:
        httpx.get(os.environ["FUSEKI_URL"].rsplit("/", 1)[0] + "/$/ping", timeout=2)
    except httpx.HTTPError:
        pytest.skip("Fuseki no responde (usa make dev)")


@pytest.fixture
def sin_pokeapi(monkeypatch):
    monkeypatch.setattr(pokeapi, "en_vivo", lambda i: (None, "PokeAPI no disponible (test)"))


def ejecutar(nombre, equipo=None):
    r = cliente.post(f"/consultas/{nombre}", params={"equipo": equipo} if equipo else None)
    assert r.status_code == 200, r.text
    return r.json()


@pytest.mark.integracion
def test_consulta_1_quagsire_si_gyarados_no(fuseki):
    nombres = {f["nombre"] for f in ejecutar("01-especies-agua-estado-no-debiles-a-electrico")["filas"]}
    assert "Quagsire" in nombres and "Gyarados" not in nombres


@pytest.mark.integracion
@pytest.mark.parametrize("nombre", [n for n in sorted(catalogo()) if n[:2] not in ("09", "10")])
def test_consultas_de_lectura_no_vacias(fuseki, nombre):
    r = ejecutar(nombre)
    assert r.get("filas") or r.get("turtle") or r.get("resultado") is True


@pytest.mark.integracion
def test_consulta_10_resultado_o_aviso(fuseki):
    r = ejecutar("10-consulta-federada-wikidata")
    assert r["filas"] or r["aviso"] == "Wikidata no disponible"


@pytest.mark.integracion
def test_analisis_demo(fuseki):
    a = cliente.get("/equipos/equipo-demo/analisis").json()
    elec = next(d for d in a["defensiva"] if d["tipo"] == "electrico")
    por = {m["miembro"]: m["multiplicador"] for m in elec["multiplicadores"]}
    nombre = {m["id"]: m["nombre"] for m in a["miembros"]}
    assert {nombre[k]: v for k, v in por.items()} == {
        "Gyarados": 4, "Gastrodon": 0, "Charizard": 2, "Togekiss": 2, "Garchomp": 0, "Lucario": 1}
    assert "electrico" in a["debilidadesCompartidas"]
    assert all(len(m["estadisticas"]) == 6 for m in a["miembros"])


@pytest.mark.integracion
def test_sugerencias_demo(fuseki):
    s = cliente.get("/equipos/equipo-demo/sugerencias").json()["sugerencias"]
    equipo = {m["nombre"] for m in cliente.get("/equipos/equipo-demo").json()["miembros"]}
    assert 0 < len(s) <= 20
    assert not equipo & {x["nombre"] for x in s}
    assert [x["cubiertas"] for x in s] == sorted((x["cubiertas"] for x in s), reverse=True)


@pytest.mark.integracion
def test_ficha_defensa(fuseki, sin_pokeapi):
    def defensa(i):
        return {d["tipo"]: d["multiplicador"] for d in cliente.get(f"/especies/{i}").json()["grafo"]["defensa"]}
    assert len(defensa(130)) == 18 and defensa(130)["electrico"] == 4      # Gyarados
    assert defensa(445)["electrico"] == 0 and defensa(445)["hielo"] == 4   # Garchomp


@pytest.mark.integracion
def test_ficha_y_export(fuseki, sin_pokeapi):
    f = cliente.get("/especies/195").json()
    assert f["grafo"]["nombre"] == "Quagsire" and f["pokeapi"] is None and f["aviso"]
    assert cliente.get("/equipos/equipo-demo/export").headers["content-type"].startswith("text/turtle")
    assert cliente.get("/equipos/no-existe/analisis").status_code == 404


@pytest.mark.integracion
def test_catalogo_y_opciones_de_variedad(fuseki):
    c = cliente.get("/catalogo").json()
    assert len(c["naturalezas"]) == 25 and c["objetos"] and any(v["id"] == "variedad-charizard" for v in c["variedades"])
    o = cliente.get("/variedades/variedad-charizard/opciones").json()
    assert "habilidad-blaze" in {h["id"] for h in o["habilidades"]}
    assert "mov-flamethrower" in {m["id"] for m in o["movimientos"]}
    assert cliente.get("/variedades/variedad-no-existe/opciones").status_code == 404
    assert cliente.get("/variedades/x%20y/opciones").status_code == 422


@pytest.mark.integracion
def test_ficha_cadena_formas_y_habilidades(fuseki, sin_pokeapi):
    g = cliente.get("/especies/5").json()["grafo"]  # Charmeleon: la cadena es la de toda la familia
    assert {(p["desde"]["id"], p["hacia"]["id"]) for p in g["cadena"]} == {(4, 5), (5, 6)}
    assert any(p["nivel"] == 16 and p["disparador"] == "Subir de nivel" for p in g["cadena"])
    assert {m["id"] for m in g["megas"]} == {"variedad-charizard-mega-x", "variedad-charizard-mega-y"}
    assert [f["porDefecto"] for f in g["formas"]] == [True]
    assert {h["nombre"] for h in g["habilidadesInfo"]} >= {"Mar Llamas"} and all(h["descripcion"] for h in g["habilidadesInfo"])
    assert cliente.get("/especies/128").json()["grafo"]["cadena"] == []  # Tauros no evoluciona


@pytest.mark.integracion
def test_detalle_de_variedad(fuseki):
    v = cliente.get("/variedades/variedad-charizard-mega-x").json()
    assert v["idPokeApi"] == 10034 and v["especie"]["id"] == 6 and "Dragón" in v["tipos"] and v["ataqueBase"] == 130
    assert v["habilidades"][0]["descripcion"]
    assert cliente.get("/variedades/variedad-no-existe").status_code == 404
    assert cliente.get("/variedades/x%20y").status_code == 422
