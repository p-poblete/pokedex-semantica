# Contexto de sesión — proyecto final WSO

**Estado (2026-12-07):**
- Cortes 0–5 commiteados. Corte 5 cerrado en `d64d475` («Corte 5: escritura de equipos, vistas Equipos, Análisis y Razonamiento»). Repo local, sin remoto.
- Corte 5: rutas POST/PUT/DELETE `/equipos`, `/equipos/{id}/miembros[/{mid}]` y `POST /equipos/{id}/duplicar` (PUT de equipo solo renombra). Validación 422 según §3.1; conflictos 409 con ids ocupados. Miembros de usuario con IRI `miembro-u-…`. `GET /catalogo` y `GET /variedades/{id}/opciones`. Vistas `#/equipos`, `#/analisis`, `#/razonamiento` (Razonamiento ya en la nav).
- `docs/maquetas/` y `docs/minerva-estado.md` sin versionar (decide el usuario; `minerva-estado.md` en `.gitignore`).

**Decisiones:**
- Grafos con IRI `http://ejemplo.org/pokedex/grafo/<n>`, porque `urn:g` no es un URN válido.
- Los `sameAs` externos (Wikidata) quedan fuera del razonamiento (owlrl selectivo).
- `nombre` y `descripcion` usan `rdf:PlainLiteral`, para que HermiT sea consistente.
- Exclusión de variedades: sufijos `-gmax`, `-totem`, `-starter`, `-eternamax`, `-cap`.
- Consulta 9 (escritura) responde 405 en `POST /consultas`.
- Errores de Fuseki solo se registran en log.
- Desviaciones aceptadas de la maqueta: selector de equipo en Consultas; una columna en ≤860 px.

**Verificaciones:**
- Corte 5: 112 tests en verde (incluye integración, que requiere `docker compose --profile dev up -d`).
- Tras cambiar código de la API, `docker compose restart api` (uvicorn sin recarga).

**Pendientes menores (para el corte 6 o descartar):**
- `api/escritura.py`: conteo + inserción de miembros no atómico; `_ocupado` no reserva el prefijo `miembro-u-`.
- Duplicar copia triples de la unión.
- `api/main.py` ~149: `StopIteration` si un equipo no tiene `:nombre`.
- `web/src/App.tsx:14`: `ultimoEquipo` apunta a un equipo borrado.
- `web/src/vistas/Equipos.tsx:7`: `EJEMPLOS` fijo.
- IV/EV vacío se convierte en 0 sin aviso.
- `.marca` tiñe `tr.marca` en Razonamiento.
- Export Turtle (consulta 8) solo incluye nombre/motes/miembros en schema.org.
- equipos-usuario conserva 2 triples del entrenador-local sin equipos.
- Sin cota de equipos ni de duplicar; surrogates en texto probablemente dan 500.
- Heredados de cortes 3–4 sin verificar tras el corte 5: leyenda de fuentes fija en `web/src/vistas/Consultas.tsx`; aviso «Wikidata no disponible» ante cualquier fallo de la consulta 10; búsqueda por nombre descarga las 1025 especies; foco visible y comparación con maqueta sin capturas.

**Siguiente paso:** corte 6 (código congelado, capturas, informe PDF, guion; C11, C12).
