"""Datos en vivo de PokeAPI para la ficha (sprite y texto de la Pokédex), con caché en memoria."""
import httpx

BASE = "https://pokeapi.co/api/v2"
_cache: dict[int, dict] = {}


def en_vivo(id_: int) -> tuple[dict | None, str | None]:
    """Devuelve (datos, aviso). Los fallos no se cachean y nunca lanzan excepción."""
    if id_ in _cache:
        return _cache[id_], None
    try:
        with httpx.Client(timeout=5, headers={"User-Agent": "pokedex-semantica-wso/1.0"}) as c:
            esp = c.get(f"{BASE}/pokemon-species/{id_}")
            esp.raise_for_status()
            pok = c.get(f"{BASE}/pokemon/{id_}")
            pok.raise_for_status()
        esp, pok = esp.json(), pok.json()
        texto = next((e["flavor_text"] for e in esp["flavor_text_entries"] if e["language"]["name"] == "es"), None)
        datos = {
            "fuente": f"PokeAPI (en vivo): {BASE}/pokemon/{id_}",
            "sprite": pok["sprites"]["front_default"],
            "artwork": pok["sprites"]["other"]["official-artwork"]["front_default"],
            "textoPokedex": " ".join(texto.split()) if texto else None,
        }
    except (httpx.HTTPError, ValueError, KeyError) as e:
        return None, f"PokeAPI no disponible ({type(e).__name__}); se muestra solo el grafo."
    _cache[id_] = datos
    return datos, None
