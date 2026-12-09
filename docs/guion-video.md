# Guion del video de demostración

**Duración objetivo:** 7 minutos 30 segundos (la consigna pide de 5 a 8). **Integrantes:** Davis Yovanny Arapa Chua (D) y Piero Fabricio Poblete Andía (P). Los dos hablan y manejan la pantalla. **Regla de la consigna:** se muestra la aplicación real, no diapositivas.

**Preparación (antes de grabar):** `make dev` (Fuseki en `127.0.0.1:3030`), app en `http://localhost:8000`, Protégé con `ontologia/pokedex.owl` abierto, editor con `datos/pokeapi.ttl` y `consultas/` a mano. Pantalla a 1280 px de ancho. Comprobar que hay conexión a Internet (ficha en vivo y consulta 10).

| Tiempo | Bloque | Quién | Qué se dice y se muestra |
|---|---|---|---|
| 0:00 – 0:40 | 1. Presentación y problema | D | Nombres, curso, docente. Problema: la información de Pokémon está repartida (PokeAPI en JSON, Wikidata, wikis) y el jugador cruza todo a mano. Pregunta guía: «¿qué Pokémon de tipo Agua aprenden movimientos de estado y no son débiles a Eléctrico?». Objetivo: una Pokédex semántica y un analizador de equipos. Pantalla: vista **Pokédex** en `localhost:8000`. |
| 0:40 – 1:50 | 2. Ontología | D | En Protégé: árbol de clases (`EspeciePokemon`, `Variedad`, `Tipo`, `Movimiento`, `Evolucion`, `Equipo`, `MiembroDeEquipo`…). Cifras: 26 clases, 28 propiedades de objeto, 33 de datos. Mostrar `EspecieLegendaria` como clase definida y la cadena de `evolucionaA`. Por qué `Especie` y `Variedad` van separadas (Charizard y Mega-Charizard X). Mostrar HermiT: ontología consistente (`protege-hermit.png` si no se ejecuta en directo). |
| 1:50 – 2:50 | 3. Representación RDF | D | Abrir `datos/pokeapi.ttl` en `:charizard` y `:variedad-charizard-mega-x` (tipos, estadísticas, habilidad). Explicar la política de IRIs y los 8 grafos con nombre (7 más equipos-usuario). Abrir la interfaz de Fuseki (`127.0.0.1:3030`) y ejecutar el recuento por grafo: 151 439 triples en total (`pokeapi-movimientos` 98 743, `pokeapi` 40 856, `inferido` 8 979…). |
| 2:50 | Cambio de turno | — | D cede el control a P. |
| 2:50 – 4:20 | 4. Consultas SPARQL | P | Vista **Consultas** (código junto al resultado). **Consulta 1**: 19 especies; señalar que **Quagsire** está y **Gyarados** no, y que usa `MovimientoEstado`, clase que deduce el razonador. **Consulta 2** (OPTIONAL) con Charizard. Con el equipo demo: **consulta 3** (Eléctrico: 3 débiles, 2 inmunes), **consulta 7** (ASK: `true`), **consulta 8** (CONSTRUCT a schema.org). Mostrar que la **consulta 9** (SPARQL Update) solo se muestra; se ejecuta desde Equipos. |
| 4:20 – 5:20 | 5. Razonamiento | P | Vista **Razonamiento**: afirmado 0 frente a inferido para Legendaria (71), Mítica (23), `MovimientoEspecial` (225), `evolucionaA` (606), `schema:Person` (2). Ejemplos: Mewtwo, Lanzallamas, Charmander → Charizard, Cynthia. Mencionar que `owlrl` añadió 8 979 triples y que `sameAs` externos quedan fuera del razonamiento. |
| 5:20 – 6:30 | 6. Fuentes externas e integración | D | Vista **Ficha** (Charizard o Pikachu): datos del grafo con su fuente y, al lado, datos **en vivo de PokeAPI** (sprite y texto de la Pokédex), indicando la fuente. Explicar el ETL con PokeAPI (REST) y `etl/wikidata.py` (1 consulta SPARQL, 1 022 `owl:sameAs` de 1 025 especies). Ejecutar la **consulta 10** (SERVICE a Wikidata: Charizard `Q844940`, Pikachu `Q9351`, Mewtwo `Q2141803`). Justificar la alineación con schema.org (`equivalentProperty` y `subClassOf`, sin equivalencias artificiales). |
| 6:30 – 7:20 | 7. Equipos y análisis | P | Vista **Equipos**: duplicar el equipo demo (`POST /equipos/equipo-demo/duplicar`), añadir un miembro, intentar un quinto movimiento y mostrar el rechazo con mensaje claro. Vista **Análisis**: se recalculan cobertura y sugerencias (consulta 5). |
| 7:20 – 7:30 | 8. Conclusiones | D y P | D: el razonador deduce lo que no escribimos y las dos fuentes se integran. P: repositorio con README y `docker compose up`; enlace en el informe. Cierre conjunto. |

## Notas para la grabación

- Si PokeAPI o Wikidata no responden durante la grabación, es válido mostrar el aviso controlado («PokeAPI no disponible» o «Wikidata no disponible») y explicar que la app sigue funcionando con el grafo.
- Cifras citadas: tomadas de la aplicación en marcha el 9 de diciembre de 2026 (véase el informe, secciones 6, 9, 10 y 13); repetirlas tal cual si se vuelve a ejecutar la carga.
- Participación: D cubre ontología, RDF y fuentes externas; P cubre consultas, razonamiento y equipos; ambos abren y cierran.
- Enlace al video: pendiente de que el equipo lo suba (no existe todavía).
