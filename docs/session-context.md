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

**Corte 4 (cerrado, commit `916f32d`):** web React+Vite+TS en `web/` servida por la API (8000); `web/dist` versionado; `GET /especies/{id}` con multiplicadores defensivos (test); `POST /consultas/{nombre:path}` da 404 para `..%2F`.
- Dirección visual **B integrada** con fuentes autoalojadas (Chakra Petch, IBM Plex Sans/Mono). Maqueta en `docs/maquetas/` (sin versionar; decide Piero).
- Desviaciones aceptadas de la maqueta: sin «Razonamiento» en la nav; selector de equipo en Consultas; una columna en ≤860 px.
- Tests: 72 en verde; 15 de integración requieren `docker compose --profile dev up -d`. Tras cambiar código de la API, `docker compose restart api` (uvicorn sin recarga).
- Pendientes menores para el corte 5: leyenda de fuentes fija en `web/src/vistas/Consultas.tsx:85`; aviso «Wikidata no disponible» ante cualquier fallo de la consulta 10 (`api/main.py` ~227); variable de módulo `ultima` mutada en render (`web/src/App.tsx` ~109); la búsqueda por nombre descarga las 1025 especies (`App.tsx` ~146); foco visible y comparación con maqueta sin verificar en capturas.

**Siguiente paso:** corte 5 (equipos con escritura, C8) con `/minerva`.
