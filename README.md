# Pokédex semántica y analizador de equipos

Proyecto final del curso Web Semántica y Ontologías (docente: Josue Miguel Flores Parra). Es una Pokédex y un constructor de equipos Pokémon sobre un grafo de conocimiento RDF/OWL en Apache Jena Fuseki. El grafo integra un catálogo propio, PokeAPI (REST) y Wikidata (SPARQL). Un razonador deduce lo implícito (clases derivadas, evolución transitiva, alineamientos). Una API en Python (FastAPI) y una web en React exponen búsqueda, fichas, edición y análisis de equipos, el catálogo de consultas SPARQL y la comparación entre lo afirmado y lo inferido.

![Vista Pokédex filtrada por tipo fuego y generación 1](docs/informe/capturas/pokedex.png)

![Vista Equipos con los seis miembros del equipo de ejemplo](docs/informe/capturas/equipos.png)

**Integrantes:** Davis Yovanny Arapa Chua · Piero Fabricio Poblete Andía

## Requisitos

- Docker con Compose v2
- Para tests y ETL (opcional): Python 3.12 y `make`
- Para recompilar la web (opcional): Node.js y npm. `web/dist` ya está versionado.

## Instalación y ejecución

```
docker compose up        # Fuseki + carga de los grafos .ttl + API y web
```

Abre http://localhost:8000. La primera vez construye las imágenes y carga los grafos; la web compilada la sirve la API. Fuseki no se publica (solo es accesible dentro de la red de Docker).

- **Perfil dev** (publica Fuseki en `127.0.0.1:3030` mediante un proxy `socat`): `make dev` o `docker compose --profile dev up -d`.
- **Recargar grafos** versionados (nunca toca `equipos-usuario`): `make cargar`.
- **ETL opcional** (regenera `datos/` desde PokeAPI y Wikidata y vuelve a razonar; tarda varios minutos): `make etl`.
- **Tests**:
  ```
  python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
  .venv/bin/python -m pytest -q    # o: make test
  ```
  Los tests de integración necesitan Fuseki en `127.0.0.1:3030`: levanta antes `docker compose --profile dev up -d`.
- **Web**: `cd web && npm install && npm run build` (regenera `web/dist`).

## Estructura

- `api/`: API FastAPI (`main.py`, lectura y análisis de equipos, escritura validada, cliente PokeAPI)
- `web/`: frontend React + Vite + TypeScript (`src/`); `web/dist/` compilado y versionado
- `consultas/`: catálogo de 10 consultas SPARQL (`.rq`)
- `datos/`: Turtle versionado, uno por grafo con nombre (`propio`, `pokeapi`, `pokeapi-movimientos`, `wikidata`, `inferido`, `equipos-ejemplo`); junto con la ontología se cargan 7 grafos, y `equipos-usuario` se crea en uso
- `ontologia/`: `pokedex.owl` y `alineamiento.ttl`
- `etl/`: generación de datos (PokeAPI, Wikidata, razonador)
- `fuseki/`: imagen de Fuseki y `config.ttl` (dataset TDB2 `pokedex`, grafo por defecto = unión)
- `scripts/`: `cargar.py` (cargador por Graph Store Protocol), `verificar_ontologia.py`, `capturas.mjs` (capturas y figuras del informe) e `informe.mjs` (PDF)
- `tests/`: pruebas pytest
- `docs/`: especificación, contexto de trabajo, informe (`docs/informe/informe.md` → `informe.pdf`), guion del video (`guion-video.md`) y rúbrica respondida (`rubrica.md`)
- `avance/`: archivos del Avance 2 (ontología, datos y prueba con rdflib)

Evidencias del informe (requieren `make dev` y la app en :8000): `make capturas`, `make figuras` y `make informe` (pandoc + Node).

## Vistas de la web

Pokédex (búsqueda y filtros), Ficha (datos del grafo, variedades, evoluciones, datos en vivo de PokeAPI, procedencia), Equipos (crear y editar, con tarjetas de cada miembro y, debajo, el análisis: balance y cobertura defensiva, cobertura ofensiva, sugerencias y exportación a Turtle), Razonamiento (afirmado frente a inferido) y Consultas (código SPARQL y resultados).

## API principal

- `GET /especies`, `GET /especies/{id}`
- `GET /equipos`, `GET /equipos/{id}`, `GET /equipos/{id}/analisis`, `/sugerencias`, `/export`
- `POST /equipos`, `PUT` y `DELETE /equipos/{id}`, `POST /equipos/{id}/duplicar`
- `POST /equipos/{id}/miembros`, `PUT` y `DELETE /equipos/{id}/miembros/{mid}`
- `GET /catalogo`, `GET /variedades/{id}/opciones`
- `GET /razonamiento`, `GET /procedencia/{id}`
- `GET /consultas`, `POST /consultas/{nombre}`

Documentación interactiva de FastAPI en http://localhost:8000/docs.

## Fuentes de datos

No hay claves ni secretos: ninguna fuente los necesita.

- **PokeAPI** (https://pokeapi.co, REST): se usa bajo su política de uso razonable; el ETL y la ficha limitan las peticiones y cachean. Los nombres, imágenes y datos de Pokémon pertenecen a sus titulares (Nintendo, Game Freak, The Pokémon Company); este proyecto es académico y sin fines comerciales.
- **Wikidata** (https://query.wikidata.org, SPARQL): datos bajo CC0. El ETL hace una sola consulta y las excluidas quedan en `etl/logs/wikidata.log`.

## Repositorio de avances

https://github.com/p-poblete/pokedex-semantica (los archivos del Avance 2 están en [`avance/`](avance/)).
