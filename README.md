# Pokédex semántica y analizador de equipos

Proyecto final de Web y Sistemas Ontológicos: una Pokédex sobre un grafo RDF/OWL (Apache Jena Fuseki) con una API en Python y una web. Estado actual: esqueleto (corte 0), con Fuseki y el cargador de grafos.

## Requisitos

- Docker con Compose v2
- Python 3.12 (solo para tests y ETL) y `make`

## Arranque

```
make up      # docker compose up -d --build: Fuseki + carga de los .ttl versionados
make dev     # igual, más el perfil dev: Fuseki en http://127.0.0.1:3030
make cargar  # recarga los grafos versionados (nunca toca el grafo equipos-usuario)
make test    # pytest (usa .venv)
make etl      # ETL de PokeAPI y Wikidata + razonador (primera vez: varios minutos)
```

Normalmente el puerto 3030 no se publica: Fuseki solo es accesible dentro de la red de Docker. El perfil `dev` añade un proxy (`socat`) que lo expone únicamente en `127.0.0.1:3030`, para depurar o demostrar Fuseki.

Entorno Python: `python3 -m venv .venv && .venv/bin/pip install -r requirements.txt`.

## Estructura

- `ontologia/`, `datos/`: ontología y `.ttl` versionados
- `consultas/`: catálogo SPARQL
- `etl/`: generación de datos
- `api/`, `web/`: API y frontend
- `fuseki/`: imagen (Fuseki oficial de Apache) y `config.ttl` (dataset TDB2 `pokedex`, grafo por defecto = unión)
- `scripts/cargar.py`: cargador de grafos (Graph Store Protocol)
- `tests/`: pruebas

## Seguridad

No hay claves ni secretos: ninguna fuente los necesita.
