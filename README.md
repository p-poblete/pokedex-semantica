# Pokédex semántica y analizador de equipos

Pokédex y constructor de equipos Pokémon sobre un grafo de conocimiento RDF/OWL. Proyecto final del curso Web Semántica y Ontologías (docente: Josue Miguel Flores Parra).

![Vistas Pokédex, con búsqueda y filtros, y Equipos, con los miembros de un equipo](docs/capturas/portada.png)

## Qué hace

- **Pokédex y fichas:** búsqueda, filtros, evoluciones y procedencia de cada dato.
- **Equipos:** crear, editar y analizar cobertura, con sugerencias y exportación a Turtle.
- **Razonamiento:** compara lo afirmado con lo inferido.
- **Consultas:** 10 consultas SPARQL con su código y resultados.
- **Integración:** catálogo propio, PokeAPI (REST) y Wikidata (SPARQL).

## Cómo está hecho

Apache Jena Fuseki guarda el grafo; la API es FastAPI y la web, React con TypeScript.

## Pruébalo en local

Con Docker y Compose v2:

```bash
git clone https://github.com/p-poblete/pokedex-semantica.git
cd pokedex-semantica
docker compose up
```

Abre http://localhost:8000.

## Estado

- Pendiente, sin empezar: quitar la parte de semántica para que quede como Pokédex y analizador de equipos. Falta decidir su alcance; ver [pendientes](docs/pendientes.md).

## Más detalle

[Tests, ETL, estructura y API](docs/OPERACION.md) · [Especificación](docs/spec.md) · [Informe](docs/informe/informe.pdf) · [Avance 2](avance/)

## Fuentes de datos

No hay claves ni secretos: ninguna fuente los necesita.

- **PokeAPI** (https://pokeapi.co, REST): se usa bajo su política de uso razonable; el ETL y la ficha limitan las peticiones y cachean. Los nombres, imágenes y datos de Pokémon pertenecen a sus titulares (Nintendo, Game Freak, The Pokémon Company); este proyecto es académico y sin fines comerciales.
- **Wikidata** (https://query.wikidata.org, SPARQL): datos bajo CC0. El ETL hace una sola consulta y las excluidas quedan en `etl/logs/wikidata.log`.

## Autoría

Davis Yovanny Arapa Chua · Piero Fabricio Poblete Andía
