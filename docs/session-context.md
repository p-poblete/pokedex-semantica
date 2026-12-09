# Contexto de sesión — proyecto final WSO

**Estado (2026-12-09):**
- Corte 6 completo: `e50d5ed` (6a-6b: README completo, arreglos menores y evidencias del informe), `43068ca` (integrantes en README y captura de HermiT en Protégé) y `a10ae4e` (6c: informe PDF, guion del video y rúbrica respondida). Repo local, sin remoto.
- Revisión final de minos 1/2: sin bloqueantes.
- Entrega: jueves 2026-12-10.

**Pendientes de Piero:**
- Crear el repositorio público en GitHub y sustituir los marcadores `[[PENDIENTE: …]]` (README «Repositorio de avances», portada, §2, §12 y §13.1 del informe; rúbrica: URL del video).
- Regenerar el informe con `make informe`.
- Grabar el video con Davis siguiendo `docs/guion-video.md`.

**Menores de minos sin arreglar:**
- `api/main.py` `_DETALLE_VARIEDAD` agrupa por `?espNom` (nombre es/en arbitrario); lo mismo `?on` en `api/equipos.py` y `SAMPLE(?n)` en `habilidades_de`.
- Prefijo `ns1:name` en `datos/inferido.ttl`, citado en §8 del informe.

**Pendientes menores heredados del corte 5 (sin revalidar tras el corte 6):**
- `api/escritura.py`: conteo e inserción de miembros no atómicos; `_ocupado` no reserva el prefijo `miembro-u-`.
- Duplicar copia triples de la unión; sin cota de equipos ni de duplicar.
- `api/main.py` ~149: `StopIteration` si un equipo no tiene `:nombre`.
- `web/src/App.tsx:14`: `ultimoEquipo` puede apuntar a un equipo borrado.
- `web/src/vistas/Equipos.tsx:7`: `EJEMPLOS` fijo.
- IV/EV vacío se convierte en 0 sin aviso; `.marca` tiñe `tr.marca` en Razonamiento.
- Export Turtle (consulta 8) solo incluye nombre/motes/miembros en schema.org; equipos-usuario conserva 2 triples del entrenador-local sin equipos.
- Surrogates en texto probablemente dan 500.
- Heredados de cortes 3–4: leyenda de fuentes fija en `web/src/vistas/Consultas.tsx`; aviso «Wikidata no disponible» ante cualquier fallo de la consulta 10; búsqueda por nombre descarga las 1025 especies; foco visible y comparación con maqueta sin capturas.

**Decisiones:**
- `docs/maquetas/` no se versiona (Piero, 2026-12-09).
- Protégé usa HermiT como razonador por defecto (preferencia de Java cambiada).
- Grafos con IRI `http://ejemplo.org/pokedex/grafo/<n>`, porque `urn:g` no es un URN válido.
- Los `sameAs` externos (Wikidata) quedan fuera del razonamiento (owlrl selectivo).
- `nombre` y `descripcion` usan `rdf:PlainLiteral`, para que HermiT sea consistente.
- Exclusión de variedades: sufijos `-gmax`, `-totem`, `-starter`, `-eternamax`, `-cap`.
- Consulta 9 (escritura) responde 405 en `POST /consultas`; errores de Fuseki solo se registran en log.
- Desviaciones aceptadas de la maqueta: selector de equipo en Consultas; una columna en ≤860 px.

**Verificaciones:**
- 114 tests en verde (con `docker compose --profile dev up -d`).
- `make informe` reproducible (46 págs.).
- Tras cambiar código de la API, `docker compose restart api` (uvicorn sin recarga).

**Siguiente paso:** crear el repositorio público, sustituir los marcadores, regenerar con `make informe` y grabar el video.
