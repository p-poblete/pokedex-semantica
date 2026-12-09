# Rúbrica respondida (una por equipo)

**Proyecto:** Pokédex semántica y analizador de equipos Pokémon · **Curso:** Web Semántica y Ontologías · **Docente:** Josue Miguel Flores Parra · **Integrantes:** Davis Yovanny Arapa Chua, Piero Fabricio Poblete Andía · **Repositorio:** [[PENDIENTE: URL del repositorio GitHub]] · **Video:** [[PENDIENTE: enlace al video]]

Las secciones citadas son las del informe `docs/informe/informe.pdf` (fuente `docs/informe/informe.md`). Cifras medidas el 9 de diciembre de 2026. La autoevaluación corresponde al nivel «Bueno» (5 puntos) de cada criterio; la evidencia de cada afirmación se indica a continuación.

## 1. Diseño de la ontología y representación RDF

**Nivel que declaramos:** Bueno (5). Pedido: clases, propiedades e individuos coherentes con el dominio; datos en RDF con URI y relaciones adecuadas.

| Afirmación | Evidencia |
|---|---|
| Ontología en OWL editada en Protégé, con 26 clases, 28 propiedades de objeto y 33 de datos | `ontologia/pokedex.owl`; informe §7 |
| Organización coherente: `Especie` frente a `Variedad`, `Tipo`, `Movimiento`, `Evolucion` reificada, `Equipo` y `MiembroDeEquipo` | Diagrama `docs/informe/figuras/ontologia.png`; informe §7 |
| Disjunciones (1 `AllDisjointClasses` y 3 `disjointWith`), 7 clases definidas y 1 cadena de propiedades | `ontologia/pokedex.owl`; informe §7 |
| Consistencia comprobada con HermiT | `docs/informe/capturas/protege-hermit.png`; `scripts/verificar_ontologia.py` (imprime «HermiT: consistente») |
| Individuos: 18 tipos, 1025 especies, 1262 variedades, 823 movimientos, 314 habilidades, equipos de ejemplo | `datos/*.ttl`; informe §8 |
| RDF en Turtle con URIs y política de IRIs común; 151 439 triples en 8 grafos con nombre | `datos/*.ttl`; informe §6 y §8; `docs/informe/figuras/grafo.png` |
| Coherencia con la ontología y deducciones del razonador (8 979 triples inferidos) | `datos/inferido.ttl`; informe §13; `tests/test_ontologia.py` |

## 2. Consultas SPARQL y análisis de correspondencias

**Nivel que declaramos:** Bueno (5). Pedido: al menos cuatro consultas funcionales y pertinentes; análisis y justificación de correspondencias con otros vocabularios o fuentes.

| Afirmación | Evidencia |
|---|---|
| 10 consultas (mínimo exigido: 4): SELECT, FILTER NOT EXISTS, OPTIONAL, GROUP BY y HAVING, ASK, CONSTRUCT, Update, SERVICE | `consultas/*.rq`; informe §10 |
| Cada consulta con código, propósito, resultado real y captura | Informe §10.1 a §10.10; `docs/informe/capturas/consulta-01.png` a `consulta-10.png` |
| Pertinencia: la consulta 1 responde la pregunta de la propuesta inicial (incluye Quagsire, excluye Gyarados) | Informe §3 y §10.1 |
| `owl:equivalentProperty` con schema.org (`nombre`, `descripcion`, `altura`, `peso`) | `ontologia/alineamiento.ttl`; informe §9 |
| `rdfs:subClassOf` deliberado (no equivalencia) con `schema:Person`, `schema:Place` y `schema:Collection`, con la razón escrita | `ontologia/alineamiento.ttl`; informe §9 |
| `owl:sameAs` con Wikidata: 1022 de 1025 especies, exactamente uno por especie, 3 excluidas por ambigüedad; 0 `sameAs` hacia `pokeapi.co` | `datos/wikidata.ttl`; `etl/wikidata.py`; `etl/logs/wikidata.log`; informe §9 |
| Equivalencias descartadas por no ser justificables | Informe §9 («Equivalencias que no se establecen») |
| Tabla de alineación consigna y rúbrica frente a la evidencia | Informe §13.1 |

## 3. Consumo e integración de información externa

**Nivel que declaramos:** Bueno (5). Pedido: consumir al menos una fuente externa por API REST o endpoint SPARQL, procesar los resultados y relacionarlos con el proyecto.

| Afirmación | Evidencia |
|---|---|
| PokeAPI (REST): ETL con caché y reintentos, y consulta en vivo en la ficha, con fuente indicada y degradación controlada | `etl/pokeapi.py`; `api/pokeapi.py`; informe §11.1; `docs/informe/capturas/ficha.png` |
| Wikidata (endpoint SPARQL): consulta del ETL y consulta federada con `SERVICE` | `etl/wikidata.py`; `consultas/10-consulta-federada-wikidata.rq`; informe §11.2; `consulta-10.png` |
| Procesamiento: transformación de JSON y resultados SPARQL a triples con la política de IRIs | Informe §8 y §11 |
| Relación con los datos propios: IRIs comunes con PokeAPI y `owl:sameAs` con Wikidata | Informe §9 y §11 |
| La información externa se usa dentro de la solución (ficha, grafo, consulta 10) | Informe §12; vista Ficha |
| Sin claves ni secretos | `README.md` («Fuentes de datos») |

## 4. Aplicación funcional y documentación

**Nivel que declaramos:** Bueno (5). Pedido: la aplicación demuestra las funcionalidades, consulta y muestra los resultados de la integración; informe y video claros.

| Afirmación | Evidencia |
|---|---|
| Aplicación web con 5 vistas (Pokédex, Ficha, Equipos con Análisis, Razonamiento, Consultas) y API REST propia | `web/`, `api/`; informe §12; capturas `pokedex.png`, `ficha.png`, `equipos.png`, `analisis.png`, `razonamiento.png` |
| Se ejecuta con `docker compose up` en `http://localhost:8000` | `README.md`; `docker-compose.yml` |
| Escritura validada (409 sobre ejemplos, 422 en reglas incumplidas) | Informe §12 y §13; `tests/test_escritura.py` |
| Pruebas: 114 pytest en verde | Informe §13; `make test` |
| Informe con las 15 secciones de la consigna, diagramas, código, resultados y capturas | `docs/informe/informe.pdf` |
| Video de 5 a 8 minutos con ambos integrantes y demo real | Guion en `docs/guion-video.md`; enlace al video: [[PENDIENTE: enlace al video]] |
| Integración de los avances | Informe §2; carpeta `avance/`; `final/*.pdf` de la propuesta inicial y del Avance 2 |
| Repositorio GitHub público y exclusivo para este examen (evita el descuento de 2 puntos) | [[PENDIENTE: URL del repositorio GitHub]] |

## Puntos que el equipo debe completar antes de entregar

1. La URL del repositorio GitHub (público y exclusivo del examen), en `docs/informe/informe.md` (se regenera el PDF con `make informe`) y en esta rúbrica.
2. El enlace al video.
