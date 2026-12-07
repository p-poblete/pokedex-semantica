# Contexto de sesión — proyecto final WSO

**Estado (2026-12-07):**
- Cortes 0–2 commiteados en `d13be87` («Cortes 0–2: Fuseki, ontología v2 y ETL PokeAPI/Wikidata»). Repo local, sin remoto.
- Siguiente corte: 3 (API FastAPI + catálogo de 10 consultas `.rq`).
- `docs/minerva-estado.md` está en `.gitignore`; no se versiona.

**Decisiones:**
- Grafos con IRI `http://ejemplo.org/pokedex/grafo/<n>`, porque `urn:g` no es un URN válido.
- Los `sameAs` externos (Wikidata) quedan fuera del razonamiento (owlrl selectivo).
- `nombre` y `descripcion` usan `rdf:PlainLiteral`, para que HermiT sea consistente.
- Exclusión de variedades: sufijos `-gmax`, `-totem`, `-starter`, `-eternamax`, `-cap`.

**Verificaciones:**
- 33 tests en verde.
- HermiT consistente con la ontología v2 (26 clases).
- Carga de 7 grafos en Fuseki: ~15 s.
- Razonador owlrl selectivo: ~40 s.
- ETL: 1025 especies, 1262 variedades, 1022 `sameAs` de Wikidata.

**Pendientes menores aceptados:**
- Plan B sin timeout real.
- El cargador no vacía un grafo si no hay archivos para él.
- Falta `.dockerignore`.
- El README no cita las fuentes.
- Captura de Protégé para C2: la debe hacer Piero.

**Siguiente paso:** corte 3 (API FastAPI + catálogo de 10 consultas `.rq`), según `docs/spec.md`.
