# Contexto de sesión — proyecto final WSO

**Estado (2026-12-07):**
- Cortes 0–2 commiteados en `d13be87`. Repo local, sin remoto.
- Corte 3 commiteado en `74779d1` («Corte 3: API FastAPI de lectura y catálogo de 10 consultas SPARQL»): endpoints de lectura, `consultas/01–10.rq`, servicio `api` en 127.0.0.1:8000.
- `docs/minerva-estado.md` está en `.gitignore`; no se versiona.

**Decisiones:**
- Grafos con IRI `http://ejemplo.org/pokedex/grafo/<n>`, porque `urn:g` no es un URN válido.
- Los `sameAs` externos (Wikidata) quedan fuera del razonamiento (owlrl selectivo).
- `nombre` y `descripcion` usan `rdf:PlainLiteral`, para que HermiT sea consistente.
- Exclusión de variedades: sufijos `-gmax`, `-totem`, `-starter`, `-eternamax`, `-cap`.
- Escrituras de equipos y C8 (exportación) se hacen en el corte 5.
- Consulta 9 (escritura) responde 405 en `POST /consultas`.
- Errores de Fuseki solo se registran en log.

**Verificaciones:**
- Corte 3: 71 tests en verde.
- Consulta 1: 19 filas con Quagsire y sin Gyarados.
- Demo: Gyarados ×4 Eléctrico; Gastrodon y Garchomp ×0; compartidas Eléctrico y Roca; 20 sugerencias.
- Fuseki en 3030 cerrado; API solo en 127.0.0.1:8000.

**Pendientes menores para el corte 5:**
- IV/EV no OPTIONAL en `api/equipos.py`.
- `assert` usado como validación en `api/equipos.py:13`.
- Split de GROUP_CONCAT vacío en `api/main.py`.
- Indicadores obligatorios en `consultas/02-ficha-de-especie.rq`.
- Aceptados de cortes 0–2: plan B sin timeout real; el cargador no vacía un grafo sin archivos; falta `.dockerignore`; README sin fuentes; captura de Protégé para C2 (la hace Piero).

**Siguiente paso:** corte 4 (web React + Vite + TS: Pokédex, Ficha con PokeAPI en vivo, Consultas), según `docs/spec.md`.
