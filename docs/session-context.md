# Contexto de sesión — proyecto final WSO

**Estado (2026-12-06):**
- `docs/spec.md` v0.3 pasó dos rondas del pez dorado. La primera dio NO LISTO y la segunda LISTO CON CAMBIOS; los cambios de ambas ya están aplicados. Falta la aprobación de Piero.
- Todavía no hay código.
- `avance/` tiene una copia de los archivos del repo de avances (`LenzG-alt/pokedex-semantica-avance`).

**Entrega:** jueves 2026-12-10.
- La consigna y la rúbrica están en `../final/`.
- Piero hace todo el trabajo restante; Davis solo participa en el video.

**Decisiones:**
- **Stack:** Fuseki + FastAPI + React/Vite. No se usa Streamlit.
- **Alcance:** herramienta general, con todas las generaciones. Se inspira en la idea del Pokemon Team Dashboard (BI), no en su código.
- **Repositorio:** `pokedex-semantica-final`, que crea el propio equipo.
- **Razonamiento:** selectivo. owlrl no procesa los movimientos aprendibles ni los `sameAs` a Wikidata. Medición del peor caso: 174 s y 266 MB.

**Verificaciones:**
- `prueba_rdflib.py` del avance funciona.
- owlrl deduce `evolucionaA` con la cadena de propiedades.
- Wikidata expone P1685 (unas 652 especies de las generaciones 1–5).

**Siguiente paso:** con la aprobación de Piero, corte 0 (esqueleto y `docker compose` con Fuseki). Cuando exista el repo remoto, conectarlo.
