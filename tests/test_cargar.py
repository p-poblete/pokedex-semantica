import cargar
import httpx
import pytest


def test_mapa_tiene_los_7_grafos_y_no_equipos_usuario():
    assert len(cargar.GRAFOS) == 7
    assert cargar.G + "equipos-usuario" not in cargar.GRAFOS


def test_omite_faltantes(tmp_path):
    (tmp_path / "a.ttl").write_text("")
    ok, faltan = cargar.archivos_existentes(["a.ttl", "b.ttl"], tmp_path)
    assert ok == [tmp_path / "a.ttl"]
    assert faltan == ["b.ttl"]


@pytest.mark.integracion
def test_fuseki_responde():
    try:
        r = httpx.get("http://127.0.0.1:3030/$/ping", timeout=2)
    except httpx.HTTPError:
        pytest.skip("Fuseki no responde (usa make dev)")
    assert r.is_success
    cuentas = cargar.contar(httpx.Client(), "http://127.0.0.1:3030/pokedex")
    assert isinstance(cuentas, dict)
