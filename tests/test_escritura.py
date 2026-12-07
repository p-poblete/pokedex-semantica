"""Corte 5a: escritura de equipos. Unitarios sin red; integración contra Fuseki (marcados `integracion`)."""
import copy

import httpx
import pytest
from fastapi.testclient import TestClient
from rdflib import Graph, URIRef
from rdflib import Literal as Lit

from api import equipos, escritura
from api.escritura import ErrorValidacion, validar_basico
from api.main import app
from api.sparql import NS, actualizar, partir

cliente = TestClient(app)

BUENO = {"variedad": "variedad-charizard", "mote": "Dracaña", "nivel": 50, "naturaleza": "naturaleza-adamant",
         "habilidad": "habilidad-blaze", "objeto": "objeto-leftovers",
         "movimientos": ["mov-flamethrower", "mov-roost"], "iv": {"ps": 31}, "ev": {"ataque": 252, "velocidad": 252}}


def con(**cambios):
    m = copy.deepcopy(BUENO)
    m.update(cambios)
    return m


# --- Unitarios ----------------------------------------------------------------------------------

def test_miembro_valido_se_normaliza():
    m = validar_basico(BUENO)
    assert m["iv"]["ps"] == 31 and m["iv"]["ataque"] == 31 and m["ev"]["ps"] == 0 and m["ev"]["ataque"] == 252


@pytest.mark.parametrize("cambios,texto", [
    ({"movimientos": ["mov-a", "mov-b", "mov-c", "mov-d", "mov-e"]}, "máximo 4"),
    ({"movimientos": ["mov-surf", "mov-surf"]}, "repetidos"),
    ({"nivel": 0}, "nivel"), ({"nivel": 101}, "nivel"), ({"nivel": "50"}, "entero"),
    ({"iv": {"ps": 32}}, "IV"), ({"iv": {"ps": -1}}, "IV"),
    ({"ev": {"ps": 253}}, "EV"),
    ({"ev": {"ps": 252, "ataque": 252, "defensa": 8}}, "510"),
    ({"ev": {"coraje": 1}}, "desconocidas"),
    ({"variedad": 'variedad-x"> } ; DROP ALL #'}, "no válido"),
    ({"movimientos": ["surf"]}, "mov-"),
    ({"mote": "x" * 31}, "mote"),
])
def test_reglas_basicas(cambios, texto):
    with pytest.raises(ErrorValidacion, match=texto):
        validar_basico(con(**cambios))


def test_ev_justo_en_510_es_valido():
    validar_basico(con(ev={"ps": 252, "ataque": 252, "defensa": 6}))


def test_nombre_de_equipo():
    for malo in ("", "   ", "x" * 61, None):
        with pytest.raises(ErrorValidacion):
            escritura.validar_nombre(malo)


def test_mas_de_6_miembros(monkeypatch):
    monkeypatch.setattr(escritura, "validar_miembro", lambda m: m)
    with pytest.raises(ErrorValidacion, match="máximo 6"):
        escritura.crear_equipo("x", [{}] * 7, None, lambda i: False)


def test_id_de_equipo_validado():
    for malo in ("Mayus", "a b", "x" * 41, "a;b", ""):
        with pytest.raises(equipos.IdInvalido):
            equipos.iri(malo)
    assert equipos.iri("mi-equipo-1") == URIRef(NS + "mi-equipo-1")


def test_texto_libre_va_escapado_como_literal():
    """C10: un mote hostil queda como un único literal; al reparsear el N-Triples no hay otras tripletas."""
    hostil = 'a" . } ; DROP ALL ; INSERT DATA { <x:s> <x:p> "z\n\\'
    m = validar_basico(con(mote=hostil[:30]))
    g = Graph()
    escritura.tripletas_miembro(g, URIRef(NS + "miembro-t-1"), m)
    g2 = Graph().parse(data=g.serialize(format="nt"), format="nt")
    assert len(g2) == len(g)
    assert Lit(m["mote"]) in set(g2.objects(URIRef(NS + "miembro-t-1"), URIRef(NS + "mote")))
    assert all(str(s).startswith(NS) for s in g2.subjects())


def test_partir_group_concat_vacio():
    assert partir("") == [] and partir(None) == [] and partir("a|b") == ["a", "b"]


# --- Integración (requiere Fuseki: docker compose --profile dev up -d) ---------------------------

@pytest.fixture(scope="module")
def fuseki():
    import os
    os.environ.setdefault("FUSEKI_URL", "http://127.0.0.1:3030/pokedex")
    try:
        httpx.get(os.environ["FUSEKI_URL"].rsplit("/", 1)[0] + "/$/ping", timeout=2)
    except httpx.HTTPError:
        pytest.skip("Fuseki no responde (usa make dev)")


@pytest.fixture
def creados(fuseki):
    """Ids de equipos creados por el test; se borran al terminar."""
    ids: list[str] = []
    yield ids
    for i in ids:
        cliente.delete(f"/equipos/{i}")


def nuevo(creados, nombre="Equipo de prueba", miembros=None):
    r = cliente.post("/equipos", json={"nombre": nombre, "miembros": miembros if miembros is not None else [BUENO]})
    assert r.status_code == 201, r.text
    creados.append(r.json()["id"])
    return r.json()


@pytest.mark.integracion
def test_crear_leer_renombrar_borrar(creados):
    e = nuevo(creados, 'Mi "equipo" \\ ; DROP ALL')
    assert e["nombre"] == 'Mi "equipo" \\ ; DROP ALL'
    m = e["miembros"][0]
    assert m["mote"] == "Dracaña" and m["ev"]["ataque"] == 252 and m["movimientos"] == ["mov-flamethrower", "mov-roost"]
    assert {x["id"] for x in cliente.get("/equipos").json()} >= {e["id"], "equipo-demo"}
    assert cliente.put(f"/equipos/{e['id']}", json={"nombre": "Otro"}).json()["nombre"] == "Otro"
    assert cliente.delete(f"/equipos/{e['id']}").status_code == 204
    assert cliente.get(f"/equipos/{e['id']}").status_code == 404
    assert cliente.delete(f"/equipos/{e['id']}").status_code == 404


@pytest.mark.integracion
def test_alta_edicion_y_baja_de_miembros(creados):
    e = nuevo(creados, miembros=[])
    r = cliente.post(f"/equipos/{e['id']}/miembros", json=BUENO)
    assert r.status_code == 201, r.text
    mid = r.json()["id"]
    r = cliente.put(f"/equipos/{e['id']}/miembros/{mid}", json=con(mote="Nuevo", nivel=80, movimientos=["mov-roost"]))
    assert r.status_code == 200, r.text
    m = r.json()["miembros"][0]
    assert (m["id"], m["mote"], m["nivel"], m["movimientos"]) == (mid, "Nuevo", 80, ["mov-roost"])
    assert cliente.delete(f"/equipos/{e['id']}/miembros/{mid}").status_code == 204
    assert cliente.get(f"/equipos/{e['id']}").json()["miembros"] == []
    assert cliente.delete(f"/equipos/{e['id']}/miembros/{mid}").status_code == 404


@pytest.mark.integracion
@pytest.mark.parametrize("cambios,texto", [
    ({"movimientos": ["mov-surf"]}, "no puede aprender"),                  # Charizard no aprende Surf
    ({"habilidad": "habilidad-intimidate"}, "no pertenece"),
    ({"naturaleza": "naturaleza-inventada"}, "naturaleza"),
    ({"objeto": "objeto-thunder-stone"}, "equipable"),
    ({"variedad": "variedad-no-existe"}, "no existe"),
    ({"movimientos": ["mov-surf", "mov-surf"]}, "repetidos"),
    ({"nivel": 101}, "nivel"), ({"iv": {"ps": 32}}, "IV"), ({"ev": {"ps": 253}}, "EV"),
    ({"ev": {"ps": 252, "ataque": 252, "defensa": 8}}, "510"),
    ({"movimientos": ["mov-flamethrower"] * 5}, "máximo 4"),
])
def test_reglas_de_validacion_api(creados, cambios, texto):
    e = nuevo(creados, miembros=[])
    r = cliente.post(f"/equipos/{e['id']}/miembros", json=con(**cambios))
    assert r.status_code == 422 and texto in r.json()["detail"], r.text
    assert cliente.get(f"/equipos/{e['id']}").json()["miembros"] == []     # nada se escribió
    assert cliente.post("/equipos", json={"nombre": "x", "miembros": [con(**cambios)]}).status_code == 422


@pytest.mark.integracion
def test_mas_de_6_miembros_api(creados):
    r = cliente.post("/equipos", json={"nombre": "Siete", "miembros": [BUENO] * 7})
    assert r.status_code == 422 and "máximo 6" in r.json()["detail"]
    e = nuevo(creados, miembros=[BUENO] * 6)
    r = cliente.post(f"/equipos/{e['id']}/miembros", json=BUENO)
    assert r.status_code == 422 and "6" in r.json()["detail"]


@pytest.mark.integracion
def test_variedad_sin_movimientos_usa_los_de_la_por_defecto(creados):
    """Mega-Charizard X sin movimientos propios en el grafo: vale lo que aprende Charizard."""
    g = f"<{escritura.G_USUARIO}>"
    ttl = (f"PREFIX : <{NS}> INSERT DATA {{ GRAPH {g} {{ :especie-test :tieneVariedad :variedad-test-mega ; "
           ":variedadPorDefecto :variedad-charizard . :variedad-test-mega a :Variedad ; :tieneHabilidad :habilidad-blaze . } }")
    actualizar(ttl)
    try:
        e = nuevo(creados, miembros=[])
        ok = con(variedad="variedad-test-mega", movimientos=["mov-flamethrower"])
        assert cliente.post(f"/equipos/{e['id']}/miembros", json=ok).status_code == 201
        r = cliente.post(f"/equipos/{e['id']}/miembros", json=con(variedad="variedad-test-mega", movimientos=["mov-surf"]))
        assert r.status_code == 422
    finally:
        actualizar(f"PREFIX : <{NS}> WITH {g} DELETE {{ ?s ?p ?o }} "
                   "WHERE { VALUES ?s { :especie-test :variedad-test-mega } ?s ?p ?o }")


@pytest.mark.integracion
def test_equipos_de_ejemplo_son_409_y_no_cambian(fuseki):
    antes = cliente.get("/equipos/equipo-demo").json()
    m = antes["miembros"][0]["id"]
    for metodo, url, cuerpo in [
        ("put", "/equipos/equipo-demo", {"nombre": "x"}), ("delete", "/equipos/equipo-demo", None),
        ("post", "/equipos/equipo-demo/miembros", BUENO), ("put", f"/equipos/equipo-demo/miembros/{m}", BUENO),
        ("delete", f"/equipos/equipo-demo/miembros/{m}", None),
        ("put", "/equipos/equipo-cynthia", {"nombre": "x"}), ("delete", "/equipos/equipo-cynthia", None),
    ]:
        r = getattr(cliente, metodo)(url, **({"json": cuerpo} if cuerpo else {}))
        assert r.status_code == 409, (metodo, url, r.text)
    assert cliente.get("/equipos/equipo-demo").json() == antes
    assert cliente.put("/equipos/no-existe-nunca", json={"nombre": "x"}).status_code == 404


@pytest.mark.integracion
def test_duplicar_y_editar_se_refleja_en_el_analisis(creados):
    base = cliente.get("/equipos/equipo-demo/analisis").json()
    r = cliente.post("/equipos/equipo-demo/duplicar", json={"nombre": "Mi demo"})
    assert r.status_code == 201, r.text
    copia = r.json()
    creados.append(copia["id"])
    assert copia["nombre"] == "Mi demo" and len(copia["miembros"]) == 6 and copia["id"] != "equipo-demo"
    an = cliente.get(f"/equipos/{copia['id']}/analisis").json()
    assert an["debilidadesCompartidas"] == base["debilidadesCompartidas"]
    # la copia es editable: quito a Gyarados y el análisis cambia; el demo no
    gyarados = next(m["id"] for m in copia["miembros"] if m["variedadId"] == "variedad-gyarados")
    assert cliente.delete(f"/equipos/{copia['id']}/miembros/{gyarados}").status_code == 204
    an2 = cliente.get(f"/equipos/{copia['id']}/analisis").json()
    assert len(an2["miembros"]) == 5 and "variedad-gyarados" not in [m["variedadId"] for m in an2["miembros"]]
    assert cliente.get("/equipos/equipo-demo/analisis").json() == base
    assert cliente.get(f"/equipos/{copia['id']}/sugerencias").status_code == 200
    ttl = cliente.get(f"/equipos/{copia['id']}/export").text
    assert "Mi demo" in ttl and ":member" in ttl
    assert cliente.delete(f"/equipos/{copia['id']}").status_code == 204
    assert cliente.get(f"/equipos/{copia['id']}/analisis").status_code == 404


@pytest.mark.integracion
def test_los_equipos_de_usuario_viven_solo_en_su_grafo(creados):
    from api.sparql import ask
    e = nuevo(creados)
    en = lambda g: ask(f"ASK {{ GRAPH <{g}> {{ <{NS}{e['id']}> a <{NS}Equipo> }} }}")  # noqa: E731
    assert en(escritura.G_USUARIO) and not en(escritura.G_EJEMPLO)


@pytest.mark.integracion
def test_id_de_otro_recurso_no_se_reutiliza(creados):
    """Un equipo «demo» o «charizard» no debe pisar miembros de ejemplo ni especies (unionDefaultGraph)."""
    for id_ in ("charizard", "miembro-demo-1"):
        r = cliente.post("/equipos", json={"id": id_, "nombre": "Choque", "miembros": [BUENO]})
        assert r.status_code == 409, r.text
    r = cliente.post("/equipos", json={"id": "demo", "nombre": "Sin choque", "miembros": [BUENO]})
    assert r.status_code == 201, r.text
    creados.append("demo")
    demo = cliente.get("/equipos/equipo-demo").json()
    usuario = cliente.get("/equipos/demo").json()
    assert all(m["id"].startswith("miembro-u-") for m in usuario["miembros"]), usuario
    assert not any(m["id"].startswith("miembro-u-") for m in demo["miembros"]), demo
