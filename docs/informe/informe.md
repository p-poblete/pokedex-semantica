<div class="portada">

<p class="univ">Facultad de Ingeniería y Arquitectura · Carrera Profesional de Ingeniería de Software</p>

<h1 class="titulo">Pokédex semántica y analizador de equipos Pokémon</h1>

<p class="sub">Informe técnico final del proyecto — Examen Final 2026-2</p>

<dl>
<dt>Curso</dt><dd>Web Semántica y Ontologías</dd>
<dt>Docente</dt><dd>Josue Miguel Flores Parra</dd>
<dt>Integrantes</dt><dd>Davis Yovanny Arapa Chua<br>Piero Fabricio Poblete Andía</dd>
<dt>Lugar y año</dt><dd>Arequipa, 2026</dd>
<dt>Repositorio</dt><dd><span class="pendiente">[[PENDIENTE: URL del repositorio GitHub]]</span></dd>
</dl>


# 1. Portada {.sin-salto}

</div>

**Contenido.** [1. Portada](#portada) · [2. Introducción](#introducción) · [3. Descripción del problema](#descripción-del-problema) · [4. Objetivo general y objetivos específicos](#objetivo-general-y-objetivos-específicos) · [5. Alcance del proyecto](#alcance-del-proyecto) · [6. Diseño de la solución y arquitectura](#diseño-de-la-solución-y-arquitectura) · [7. Diseño e implementación de la ontología](#diseño-e-implementación-de-la-ontología) · [8. Representación de datos mediante RDF](#representación-de-datos-mediante-rdf) · [9. Alineación de esquemas y vinculación de datos](#alineación-de-esquemas-y-vinculación-de-datos) · [10. Consultas SPARQL implementadas](#consultas-sparql-implementadas) · [11. Integración de la fuente externa](#integración-de-la-fuente-externa) · [12. Descripción y funcionamiento de la aplicación](#descripción-y-funcionamiento-de-la-aplicación) · [13. Pruebas y resultados obtenidos](#pruebas-y-resultados-obtenidos) · [14. Conclusiones](#conclusiones) · [15. Referencias bibliográficas](#referencias-bibliográficas)

# 2. Introducción

Este informe integra el trabajo de las tres entregas del proyecto final del curso: la propuesta inicial de solución, el Avance 2 (ontología y datos RDF) y la versión final de la aplicación, con las correcciones y mejoras posteriores. El dominio es el universo Pokémon de los videojuegos. La solución es una **Pokédex semántica** y un **constructor y analizador de equipos** que se apoya en un grafo de conocimiento: una ontología OWL, datos RDF en Turtle, consultas SPARQL, un razonador y dos fuentes externas (PokeAPI, por API REST, y Wikidata, por endpoint SPARQL).

El informe sigue la estructura sugerida en la consigna (sección 7.1 del examen). Todo el código, las cifras y las capturas que se muestran provienen del repositorio y de la aplicación en ejecución; las cifras se tomaron el 9 de diciembre de 2026 contra el Fuseki local de desarrollo.

**Continuidad con los avances.** Los documentos previos se conservan junto a la consigna:

- «Proyecto Final – Propuesta Inicial de Solución (Universo Pokémon)» (`final/Proyecto Final - Propuesta Inicial de Solución (Universo Pokémon).pdf`): dominio, problema y la pregunta guía.
- «Proyecto Final – Avance 2» (`final/Proyecto Final – Avance 2 (2).pdf`): ontología en Protégé 5, datos RDF y consultas iniciales.
- Archivos de ese avance, en la carpeta `avance/` del repositorio: `ontologia_pokedex.owl`, `datos_pokemon.ttl`, `alineamiento_pokemon.ttl` y `prueba_rdflib.py`.

La ontología final **amplía** la del Avance 2 sin romper sus IRIs (`http://ejemplo.org/pokedex#`). La sección 9 detalla las correcciones que se hicieron al alineamiento del avance.

**Repositorio del código:** <span class="pendiente">[[PENDIENTE: URL del repositorio GitHub]]</span>

# 3. Descripción del problema

La información de Pokémon está repartida. PokeAPI publica JSON sin semántica explícita; Wikidata guarda la identidad enciclopédica de cada especie; las wikis y las guías contienen las reglas del juego (efectividad entre tipos, métodos de evolución). Para armar un equipo, el jugador cruza todo esto a mano y se hace preguntas como:

- ¿Qué debilidades comparte mi equipo?
- ¿Qué especie cubre esas debilidades?
- ¿A qué tipos golpean con ventaja los movimientos que elegí?

El problema no es solo almacenar o mostrar registros. Hay conocimiento implícito (qué especie es legendaria, qué movimiento es especial, quién evoluciona a quién en una cadena) que un razonador puede deducir, y hay identidades que deben vincularse entre fuentes. La propuesta inicial planteó la pregunta guía: *¿qué Pokémon de tipo Agua pueden aprender movimientos de estado y no son débiles a los ataques Eléctricos?* La consulta 1 de este proyecto la responde (sección 10).

**Por qué la Web Semántica.** Una ontología común permite expresar una vez las reglas de dominio, dejar que el razonador derive lo implícito, enlazar con otras fuentes mediante `owl:sameAs` y responder cada pregunta del jugador con una consulta SPARQL.

**Usuarios.** Principal: el jugador que arma o revisa un equipo; también el aficionado que explora el catálogo. Secundario: el docente que evalúa la aplicación de los conceptos de Web Semántica.

# 4. Objetivo general y objetivos específicos

**Objetivo general.** Diseñar e implementar una aplicación que use ontologías y tecnologías de Web Semántica para representar, consultar e integrar información del dominio Pokémon, incorporando datos externos mediante mecanismos de interoperabilidad.

**Objetivos específicos** (con el lugar de este informe donde se cumple cada uno):

1. Identificar el problema de información dispersa en el dominio Pokémon (sección 3).
2. Diseñar una ontología OWL con clases, propiedades de objeto y de datos, individuos, disjunciones, clases definidas y una cadena de propiedades, y comprobar su consistencia con HermiT (sección 7).
3. Representar los datos en RDF/Turtle con IRIs coherentes con la ontología (sección 8).
4. Alinear la ontología con schema.org y enlazar las especies con Wikidata mediante `owl:sameAs` justificado (sección 9).
5. Implementar y documentar consultas SPARQL (10 en el catálogo; la consigna exige al menos 4) (sección 10).
6. Consumir una API REST (PokeAPI) y un endpoint SPARQL (Wikidata) y relacionarlos con los datos propios (sección 11).
7. Desarrollar una aplicación web que permita explorar, consultar, editar equipos y comparar lo afirmado con lo inferido (secciones 12 y 13).

# 5. Alcance del proyecto

**Incluye.**

- Ontología OWL v2 (`ontologia/pokedex.owl`) y alineamiento (`ontologia/alineamiento.ttl`).
- Un grafo de conocimiento con **1025 especies**, **1262 variedades** (formas por defecto, regionales y megaevoluciones), 823 movimientos, 314 habilidades, los 18 tipos y las cadenas evolutivas (485 nodos `Evolucion`).
- ETL reproducible desde PokeAPI y Wikidata, y razonamiento OWL RL con `owlrl`.
- Apache Jena Fuseki (TDB2) con 7 grafos versionados más el grafo de equipos del usuario.
- API REST propia (FastAPI) y web (React) con cinco vistas: Pokédex, Ficha, Equipos (con Análisis), Razonamiento y Consultas.
- Catálogo de 10 consultas SPARQL en `consultas/`.
- Puesta en marcha con `docker compose up`.

**No incluye** (fuera de alcance, decidido de antemano): formas cosméticas (Gigamax, totémicas) y juegos derivados; simulación de combates; recomendaciones con aprendizaje automático (las sugerencias son reglas SPARQL); importar o exportar formatos de terceros; autenticación, multiusuario y despliegue en Internet; almacenar imágenes (los sprites se muestran desde la URL de PokeAPI).

**Restricciones.** La aplicación es local. No hay claves ni secretos, porque ninguna de las dos fuentes los necesita.

# 6. Diseño de la solución y arquitectura

![Arquitectura: ETL, Fuseki con 7 grafos más equipos-usuario, API FastAPI y web React. Fuente: `docs/informe/figuras/arquitectura.png` (diagrama `diagramas/arquitectura.svg`).](figuras/arquitectura.png)

**Componentes.**

| Componente | Tecnología | Función | Ruta |
|---|---|---|---|
| ETL | Python, httpx, rdflib, owlrl | Descarga PokeAPI y Wikidata, escribe los `.ttl` y calcula lo inferido | `etl/` |
| Almacén | Apache Jena Fuseki, TDB2 | Un dataset `pokedex` con grafos con nombre; el grafo por defecto es la unión | `fuseki/config.ttl` |
| Cargador | Python (Graph Store Protocol) | Reemplaza los grafos versionados al arrancar sin tocar `equipos-usuario` | `scripts/cargar.py` |
| API | FastAPI | Lectura, análisis, escritura validada, consulta de PokeAPI en vivo | `api/` |
| Web | React, Vite, TypeScript | Cinco vistas; la API la sirve ya compilada | `web/` |

**Grafos con nombre** (IRI `http://ejemplo.org/pokedex/grafo/<nombre>`), con el número de triples medido en Fuseki:

| Grafo | Contenido | Triples |
|---|---|---:|
| `ontologia` | `pokedex.owl` + `alineamiento.ttl` | 586 |
| `propio` | Catálogo del Avance 2 migrado a la ontología v2; 18 tipos y su efectividad | 973 |
| `pokeapi` | Especies, variedades, estadísticas, tipos, habilidades, evoluciones, regiones | 40 856 |
| `pokeapi-movimientos` | Movimientos y movimientos aprendibles por variedad | 98 743 |
| `wikidata` | Un `owl:sameAs` por especie | 1 022 |
| `equipos-ejemplo` | Equipos de ejemplo, incluido el equipo demo y el de Cynthia | 278 |
| `inferido` | Solo lo deducido (la diferencia con lo afirmado) | 8 979 |
| `equipos-usuario` | Equipos creados en la app (solo en el volumen de Fuseki) | variable (2 al medir) |

**Decisiones de diseño.**

1. **Grafo por defecto = unión** (`tdb2:unionDefaultGraph true`): las consultas leen todo sin `GRAPH`. `GRAPH` solo se usa para la procedencia (vista Razonamiento) y para las escrituras.
2. **Razonamiento selectivo.** El cierre OWL RL se calcula sobre el núcleo (ontología, `propio`, `pokeapi`, `equipos-ejemplo`). Se excluyen los movimientos aprendibles (el cierre no añadiría nada) y los `owl:sameAs` externos (la regla de igualdad copiaría cada triple de la especie en la IRI de Wikidata y duplicaría resultados, el defecto del Avance 2).
3. **Política de IRIs común** para las fuentes, de modo que no haga falta `sameAs` interno: `:charizard`, `:variedad-charizard-mega-x`, `:tipo-agua`, `:mov-energy-ball`, `:habilidad-blaze`.
4. **Escritura confinada**: todo `INSERT/DELETE` va a `GRAPH <…/equipos-usuario>`; los equipos de ejemplo son de solo lectura (la API responde 409).

Fragmento real de la configuración del dataset:

```{.turtle incluir="fuseki/config.ttl" lineas="16-18"}
```

Orquestación (`docker-compose.yml`): `fuseki` (con comprobación de salud) → `cargador` (termina tras cargar) → `api` (único puerto publicado, `127.0.0.1:8000`). El perfil `dev` publica Fuseki en `127.0.0.1:3030` con un proxy `socat`.

# 7. Diseño e implementación de la ontología

La ontología se editó en Protégé y se guardó como `ontologia/pokedex.owl` (RDF/XML, 563 triples). Se midió con rdflib: **26 clases nombradas**, **28 propiedades de objeto**, **33 propiedades de datos**, 1 axioma `AllDisjointClasses` más 3 `owl:disjointWith`, **7 clases definidas** (`owl:equivalentClass`) y **1 cadena de propiedades** (`owl:propertyChainAxiom`). Los individuos (tipos, especies, movimientos, etc.) viven en los grafos de datos y comparten el espacio de nombres `:`.

![Diagrama de la ontología v2: clases, propiedades de objeto principales y clases definidas. Fuente: `docs/informe/figuras/ontologia.png`.](figuras/ontologia.png)

**Clases principales y finalidad.**

| Clase | Finalidad |
|---|---|
| `EspeciePokemon` | Especie (número nacional, indicadores de legendaria, mítica y bebé, generación, evolución) |
| `Variedad` | Forma jugable de una especie, con sus propios tipos, estadísticas base y habilidades (Charizard y Mega-Charizard X) |
| `Tipo` | Los 18 tipos y su tabla de efectividad (`debilContra`, `resistenteContra`, `inmuneContra`) |
| `Movimiento` y `ClaseDeDanio` | Movimiento con tipo, potencia y clase de daño |
| `Evolucion` | Nodo reificado de una evolución (`desde`, `hacia`, `disparador`, nivel u objeto) |
| `Equipo`, `MiembroDeEquipo`, `Entrenador` | Equipos de hasta 6 miembros con naturaleza, habilidad, objeto, movimientos, IV y EV |
| `Habilidad`, `Naturaleza`, `Objeto`, `Region`, `Generacion`, `Juego`, `Estadistica`, `Disparador` | Catálogos de apoyo |

**Qué pertenece a cada nivel.** `esDeTipo`, `tieneHabilidad`, `aprendeMovimiento` y las estadísticas base tienen como dominio `Variedad`; `idNacional`, los indicadores y la evolución pertenecen a `EspeciePokemon`. «Especie de tipo X» se entiende siempre sobre su `variedadPorDefecto`.

**Propiedades de objeto y de datos destacadas.** Objeto: `tieneVariedad`, `variedadPorDefecto`, `esDeTipo`, `aprendeMovimiento`, `tieneMiembro`, `esDeVariedad`, `usaMovimiento`, `esOrigenDe` (inversa de `desde`), `evolucionaA` (transitiva). Datos: `nombre`, `idNacional`, `esLegendaria`, `psBase`…`velocidadBase`, `ivPs`…`ivVelocidad`, `evPs`…`evVelocidad`, `nivel`, `potencia`.

**Clases definidas y razonamiento.** Estas clases no se afirman: el razonador las deduce.

- `EspecieLegendaria`, `EspecieMitica` y `EspecieBebe` se clasifican por el indicador booleano de PokeAPI.
- `MovimientoFisico`, `MovimientoEspecial`, `MovimientoEstado` por `claseDeDanio`; `MovimientoDeCuracion` por `esCurativo`.

Definición real de `EspecieLegendaria` (RDF/XML de `pokedex.owl`) y de la intersección que la define:

```{.xml incluir="ontologia/pokedex.owl" lineas="781-787"}
```

```{.xml incluir="ontologia/pokedex.owl" lineas="531-534"}
```

Cadena de propiedades y transitividad de `evolucionaA`: dos especies se relacionan si hay un nodo `Evolucion` que las une.

```{.xml incluir="ontologia/pokedex.owl" lineas="462-470"}
```

**Comprobación con HermiT.** HermiT en Protégé declara consistente la ontología; la captura es la siguiente. Además se repite sin interfaz con `scripts/verificar_ontologia.py` (HermiT vía owlready2 sobre ontología, `propio` y `equipos-ejemplo`); su última ejecución imprimió `HermiT: consistente` y `Política de IRIs: ok`.

![HermiT en Protégé: ontología consistente. Fuente: `docs/informe/capturas/protege-hermit.png`.](capturas/protege-hermit.png)

Nota técnica: `nombre` y `descripcion` usan `rdf:PlainLiteral` para que HermiT sea consistente con literales con etiqueta de idioma.

# 8. Representación de datos mediante RDF

**Estructura del grafo.** Cada recurso tiene una IRI con la política de §6 y un tipo (`rdf:type`); las relaciones usan las propiedades de la ontología. La especie conecta con sus variedades; la variedad, con tipos, habilidades, estadísticas y movimientos; los tipos, entre sí por efectividad; la evolución, mediante nodos `Evolucion`; un equipo, con sus miembros.

![Estructura del grafo RDF con ejemplos de triples por grafo. Fuente: `docs/informe/figuras/grafo.png`.](figuras/grafo.png)

**Ejemplos de triples reales.**

Especie (`datos/pokeapi.ttl`):

```{.turtle incluir="datos/pokeapi.ttl" lineas="12402-12418"}
```

Variedad con estadísticas, tipos y habilidad (`datos/pokeapi.ttl`):

```{.turtle incluir="datos/pokeapi.ttl" lineas="21696-21709"}
```

Tabla de efectividad de tipos (`datos/propio.ttl`). Sentido: `A :debilContra B` significa que A recibe ×2 del atacante B.

```{.turtle incluir="datos/propio.ttl" lineas="45-46"}
```

Evolución reificada (`datos/pokeapi.ttl`); `:evolucionaA` no se afirma, la deduce el razonador:

```{.turtle incluir="datos/pokeapi.ttl" lineas="981-985"}
```

Movimiento y su clasificación. El dato afirmado dice solo la clase de daño; la clase `MovimientoEspecial` aparece en `grafo/inferido`:

```{.turtle incluir="datos/pokeapi.ttl" lineas="5941-5945"}
```

```{.turtle incluir="datos/inferido.ttl" lineas="2915-2917"}
```

Miembro de equipo (`datos/equipos-ejemplo.ttl`, equipo demo):

```{.turtle incluir="datos/equipos-ejemplo.ttl" lineas="83-93"}
```

**Volumen y verificación.** Tras cargar, Fuseki contiene 151 439 triples en total (suma de los grafos de la tabla de §6). Las consultas de conteo sobre el grafo unión dan: 1025 especies, 1262 variedades, 823 movimientos, 314 habilidades, 18 tipos y 485 nodos `Evolucion`; las 1025 especies tienen al menos una variedad con tipo, estadística base y habilidad (criterio C3 de la especificación).

**Cómo se genera.** `etl/pokeapi.py` (httpx asíncrono, caché en disco y concurrencia moderada) escribe `datos/pokeapi.ttl` y `datos/pokeapi-movimientos.ttl`. Fragmento real que crea las variedades:

```{.python incluir="etl/pokeapi.py" lineas="262-284"}
```

# 9. Alineación de esquemas y vinculación de datos

El análisis separa tres cosas distintas y justifica cada correspondencia por su semántica, no por el parecido de los nombres.

**a) Propiedades equivalentes con schema.org (`owl:equivalentProperty`).** Se declaran cuando la función es la misma: `:nombre`, `:descripcion`, `:altura` y `:peso` con `schema:name`, `schema:description`, `schema:height` y `schema:weight`. Las unidades (metros, kilogramos) coinciden con la convención de schema.org.

**b) Clases con `rdfs:subClassOf` deliberado, no equivalencia.** `:Entrenador ⊑ schema:Person`, `:Region ⊑ schema:Place`, `:Equipo ⊑ schema:Collection`. La inclusión es estricta: `schema:Person` también cubre personas reales y de otros dominios. Declarar `owl:equivalentClass` inventaría una identidad que no existe.

**c) Vinculación de identidad (`owl:sameAs`).** Los individuos son **especies**, no ejemplares, así que el mismo referente existe en Wikidata (y en DBpedia para tres especies de muestra). `rdfs:seeAlso` se reserva para los documentos JSON de PokeAPI: no son la entidad.

```{.turtle incluir="ontologia/alineamiento.ttl" lineas="24-43"}
```

```{.turtle incluir="ontologia/alineamiento.ttl" lineas="45-61"}
```

**Enlace con Wikidata (`etl/wikidata.py`).** Una sola consulta SPARQL al Wikidata Query Service busca ítems que son instancia (con subclases) de «especie Pokémon» (Q3966183) y llevan P1685 (número de Pokédex) con el calificador P972 = Pokédex nacional (Q20005020). Solo se escribe un `owl:sameAs` cuando el número de Pokédex tiene **exactamente un** ítem.

```{.python incluir="etl/wikidata.py" lineas="25-32"}
```

```{.python incluir="etl/wikidata.py" lineas="46-65"}
```

**Resultado real.** La consulta devolvió 1028 filas; se escribieron **1022 `owl:sameAs` de 1025 especies (99,7 %)**. Las tres excluidas (números 26, 52 y 53) tienen dos ítems candidatos en Wikidata y quedaron registradas como ambiguas en `etl/logs/wikidata.log`, sin enlace. En Fuseki, ninguna URL de `pokeapi.co` aparece como objeto de `owl:sameAs` (0 resultados).

Ejemplo del archivo `datos/wikidata.ttl`:

```{.turtle incluir="datos/wikidata.ttl" lineas="1-9"}
```

**Correcciones al Avance 2.** (1) Los enlaces a `pokeapi.co/api/v2/...` dejaron de ser `owl:sameAs` y pasaron a `rdfs:seeAlso`. (2) Los `owl:sameAs` hacia DBpedia se conservan solo si se comprobó que el recurso existe (fecha de la comprobación en el archivo). (3) Los `sameAs` externos quedan fuera del razonamiento, lo que elimina las filas duplicadas que producía la regla de igualdad.

**Equivalencias que no se establecen.** No se declara `owl:equivalentClass` entre `:Movimiento` y ninguna clase externa, ni entre `:EspeciePokemon` y una clase de Wikidata: los modelos difieren (aquí una especie se separa de sus variedades jugables) y la equivalencia sería artificial.

# 10. Consultas SPARQL implementadas

El catálogo está en `consultas/` (10 archivos `.rq`). La consigna pide al menos 4. Cada archivo lleva en su cabecera propósito, parámetros y resultado esperado. La API las ejecuta con `POST /consultas/{nombre}` y la vista Consultas muestra el código junto al resultado. Los resultados que siguen se obtuvieron de la API en marcha, con el equipo demo (`:equipo-demo`) cuando la consulta lo necesita.

Resumen:

| N.º | Forma | Propósito | Filas |
|---:|---|---|---:|
| 1 | SELECT, FILTER NOT EXISTS, GROUP BY | Especies de Agua con movimientos de estado no débiles a Eléctrico | 19 |
| 2 | SELECT, OPTIONAL | Ficha de una especie | 1 |
| 3 | SELECT, GROUP BY, HAVING | Cobertura defensiva del equipo | 12 |
| 4 | SELECT, GROUP BY | Cobertura ofensiva del equipo | 16 |
| 5 | SELECT con subconsultas | Sugerencias por debilidades compartidas | 20 (máximo) |
| 6 | SELECT | Evoluciones que requieren objeto | 81 |
| 7 | ASK | ¿Hay una debilidad compartida por 3 o más miembros? | `true` |
| 8 | CONSTRUCT | Exportar el equipo con vocabulario schema.org | 1 grafo |
| 9 | INSERT/DELETE (Update) | Crear, editar y borrar equipos (se muestra; la ejecuta la vista Equipos) | — |
| 10 | SELECT con SERVICE | Consulta federada a Wikidata | 3 |

## 10.1 Consulta 1: búsqueda semántica (pregunta de la propuesta inicial)

**Propósito.** Especies de tipo Agua que aprenden algún movimiento de estado y no son débiles a Eléctrico. Usa la clase definida `MovimientoEstado`, que **solo existe tras el razonamiento**; `FILTER NOT EXISTS` descarta a quienes tienen un tipo débil al atacante sin otro tipo que resista o sea inmune.

```{.sparql incluir="consultas/01-especies-agua-estado-no-debiles-a-electrico.rq" desde="PREFIX"}
```

**Resultado real.** 19 especies; muestra: Chinchou (170, 30 movimientos de estado), Lanturn (171, 31), Wooper (194, 36), **Quagsire (195, 34)**, Kingdra (230, 25), Swampert (260, 31), Ludicolo (272, 27), Palkia (484, 26), Dracovish (882, 6) y Ondulagua (1009, 15). Quagsire (Agua/Tierra, inmune a Eléctrico) está incluido; Gyarados (Agua/Volador, ×4 a Eléctrico) no aparece.

![Consulta 1 en la vista Consultas. Fuente: `docs/informe/capturas/consulta-01.png`.](capturas/consulta-01.png)

## 10.2 Consulta 2: ficha de especie con datos opcionales (OPTIONAL)

**Propósito.** Reúne datos de la especie y los opcionales (variedades, habilidad oculta, evolución, enlace a Wikidata). Alimenta la vista Ficha.

```{.sparql incluir="consultas/02-ficha-de-especie.rq" desde="PREFIX"}
```

**Resultado real (especie 6).** Charizard, Primera generación, no legendaria, mítica ni bebé; variedades «Charizard | Charizard (Mega X) | Charizard (Mega Y)»; habilidad oculta Poder Solar; enlace `http://www.wikidata.org/entity/Q844940`.

![Consulta 2. Fuente: `docs/informe/capturas/consulta-02.png`.](capturas/consulta-02.png)

## 10.3 Consulta 3: cobertura defensiva del equipo (GROUP BY, HAVING)

**Propósito.** Para cada tipo atacante, cuántos miembros son débiles, neutros, resistentes o inmunes. El multiplicador de un miembro es 2 elevado a la suma de exponentes por tipo, con inmunidad (0).

```{.sparql incluir="consultas/03-cobertura-defensiva-del-equipo.rq" desde="PREFIX"}
```

**Resultado real (equipo demo).** 12 filas. Las primeras: Eléctrico (3 débiles, 1 neutro, 0 resistentes, 2 inmunes), Roca (3, 0, 3, 0), Hielo (2, 3, 1, 0) y Acero (1, 1, 4, 0).

![Consulta 3. Fuente: `docs/informe/capturas/consulta-03.png`.](capturas/consulta-03.png)

## 10.4 Consulta 4: cobertura ofensiva del equipo

**Propósito.** A qué tipos defensores golpean con ventaja (×2) los movimientos elegidos, según `tipoDeMovimiento`, sin contar movimientos de estado.

```{.sparql incluir="consultas/04-cobertura-ofensiva-del-equipo.rq" desde="PREFIX"}
```

**Resultado real (equipo demo).** 16 filas. Roca: 5 movimientos (Terremoto, Cascada, Tierra Viva, Escaldar, A Bocajarro); Acero: 4 (Terremoto, Tierra Viva, Lanzallamas, A Bocajarro); Dragón: 4 (Colmillo Hielo, Pulso Dragón, Brillo Mágico, Enfado); Fuego: 4.

![Consulta 4. Fuente: `docs/informe/capturas/consulta-04.png`.](capturas/consulta-04.png)

## 10.5 Consulta 5: sugerencias por debilidades compartidas (reglas, sin IA)

**Propósito.** Una debilidad es **compartida** si 3 o más miembros tienen multiplicador mayor que 1 frente al tipo atacante. Se sugieren especies cuya variedad por defecto resiste o es inmune a al menos una de esas debilidades, se excluyen las del equipo y se ordena por debilidades cubiertas y suma de estadísticas base. Fragmento (cabecera de la consulta y primera subconsulta; el archivo completo tiene 77 líneas):

```{.sparql incluir="consultas/05-sugerencias-por-debilidades-compartidas.rq" lineas="11-44"}
```

**Resultado real (equipo demo).** 20 filas (el máximo). Primeras: Dialga (2 cubiertas: Roca y Eléctrico, total 680), Groudon (2, total 670), Koraidon (2, total 670) y Zygarde (2, total 600).

![Consulta 5. Fuente: `docs/informe/capturas/consulta-05.png`.](capturas/consulta-05.png)

## 10.6 Consulta 6: evoluciones que requieren objeto

**Propósito.** Recorre los nodos `Evolucion` con `requiereObjeto`.

```{.sparql incluir="consultas/06-evoluciones-que-requieren-objeto.rq" desde="PREFIX"}
```

**Resultado real.** 81 filas; por ejemplo: Armadura Auspiciosa (Charcadet → Armarouge, «Usar objeto»), Bloque de Turba (Ursaring → Ursaluna) y Colmillo Agudo (Gligar → Gliscor, «Subir de nivel»).

![Consulta 6. Fuente: `docs/informe/capturas/consulta-06.png`.](capturas/consulta-06.png)

## 10.7 Consulta 7: ¿hay una debilidad compartida? (ASK)

**Propósito.** Comprueba si algún tipo atacante supera el ×1 en 3 o más miembros.

```{.sparql incluir="consultas/07-hay-debilidad-compartida.rq" desde="PREFIX"}
```

**Resultado real (equipo demo).** `true` (Eléctrico: 3 débiles, ver 10.3).

![Consulta 7. Fuente: `docs/informe/capturas/consulta-07.png`.](capturas/consulta-07.png)

## 10.8 Consulta 8: exportar el equipo con schema.org (CONSTRUCT)

**Propósito.** Genera un grafo nuevo con vocabulario schema.org: el equipo como `schema:Collection` y sus miembros con `schema:member` y `schema:name`.

```{.sparql incluir="consultas/08-exportar-equipo-schema.rq" desde="PREFIX"}
```

**Resultado real (extracto, Turtle devuelto por la API).**

```turtle
:equipo-demo  a     ns1:Collection;
        ns1:member  :miembro-demo-6 , :miembro-demo-5 , :miembro-demo-4 ,
                    :miembro-demo-3 , :miembro-demo-2 , :miembro-demo-1;
        ns1:name    "Equipo demo"@es .
:miembro-demo-1  ns1:name  "Leviatán" .
```

(`ns1:` es `http://schema.org/`.)

![Consulta 8. Fuente: `docs/informe/capturas/consulta-08.png`.](capturas/consulta-08.png)

## 10.9 Consulta 9: crear, editar y borrar equipos (SPARQL Update)

**Propósito.** Muestra las operaciones `INSERT DATA` y `DELETE/INSERT` que la app usa por dentro; siempre escriben en `GRAPH <…/equipos-usuario>`. La vista Consultas **solo la muestra**: `POST /consultas/09-…` responde 405. Su efecto se comprueba en la vista Equipos, donde el cambio persiste y el análisis se recalcula.

```{.sparql incluir="consultas/09-crear-editar-borrar-equipos.rq" lineas="7-28"}
```

![Consulta 9. Fuente: `docs/informe/capturas/consulta-09.png`.](capturas/consulta-09.png)

## 10.10 Consulta 10: consulta federada a Wikidata (SERVICE)

**Propósito.** Une datos locales con etiquetas y número de Pokédex de Wikidata. Se detalla en la sección 11.

```{.sparql incluir="consultas/10-consulta-federada-wikidata.rq" desde="PREFIX"}
```

**Resultado real.** 3 filas: Charizard (6, `Q844940`, número en Wikidata «0006»), Pikachu (25, `Q9351`, «025») y Mewtwo (150, `Q2141803`, «150»). Si Wikidata no responde, la vista muestra un aviso controlado en lugar de un error.

![Consulta 10. Fuente: `docs/informe/capturas/consulta-10.png`.](capturas/consulta-10.png)

# 11. Integración de la fuente externa

Se integran **dos** fuentes externas, una por cada alternativa de la consigna.

## 11.1 Alternativa A: PokeAPI (API REST)

- **Qué es y qué aporta.** `https://pokeapi.co/api/v2`: JSON con especies, variedades, estadísticas, tipos, movimientos y evoluciones, y los sprites.
- **Cómo se solicita.** En dos momentos. (1) El ETL (`etl/pokeapi.py`) descarga el catálogo con `httpx` asíncrono, concurrencia moderada, reintentos con espera exponencial y caché en disco (`etl/logs/pokeapi.log`: 0 huecos y 0 peticiones de red en la última ejecución, porque usó la caché). (2) La ficha de una especie consulta PokeAPI **en vivo**.
- **Cómo se procesan los resultados.** El ETL transforma el JSON a triples con la política de IRIs de §6 (fragmento en §8). La API de la ficha extrae sprite, arte oficial y texto de la Pokédex en español, con caché en memoria.
- **Relación con los datos propios.** Las IRIs coinciden por construcción (`:charizard`, `:variedad-charizard`), así que el catálogo propio y PokeAPI se funden en el mismo grafo sin enlaces intermedios. El grafo aporta lo estructural y el razonamiento; la API aporta lo visual y de lectura actualizada.

Fragmento real del cliente en vivo (`api/pokeapi.py`): los fallos devuelven un aviso y la ficha sigue funcionando con el grafo.

```{.python incluir="api/pokeapi.py" lineas="8-29"}
```

Ejemplo real: `GET /especies/25` devuelve `pokeapi.fuente = "PokeAPI (en vivo): https://pokeapi.co/api/v2/pokemon/25"`, la URL del sprite y el texto de la Pokédex («Cuando varios de estos POKéMON se juntan, su energía puede causar fuertes tormentas»), junto a los datos del grafo con su propia fuente.

## 11.2 Alternativa B: Wikidata (endpoint SPARQL)

- **Qué aporta.** La identidad enciclopédica de cada especie (QID) y su número de Pokédex.
- **Cómo se consulta.** El ETL (`etl/wikidata.py`, sección 9) hace una consulta al Query Service y escribe `datos/wikidata.ttl`. Además, la consulta 10 usa `SERVICE <https://query.wikidata.org/sparql>` para federar en tiempo de ejecución.
- **Cómo se procesan los resultados.** Se agrupan por número nacional y solo se admiten ítems únicos (1022 de 1025). La consulta federada recupera etiqueta en español y P1685.
- **Relación con los datos propios.** `owl:sameAs` une `:charizard` con `wd:Q844940`; la consulta 10 cruza ambos lados y muestra el número de Pokédex local junto al de Wikidata.

Fragmento real de la consulta federada:

```{.sparql incluir="consultas/10-consulta-federada-wikidata.rq" lineas="12-22"}
```

**Procedencia visible.** El endpoint `GET /procedencia/{id}` y la vista Razonamiento indican de qué grafo viene cada triple (por ejemplo `pokeapi`, `inferido`), de modo que se ve qué es propio, qué viene de PokeAPI, qué de Wikidata y qué dedujo el razonador.

# 12. Descripción y funcionamiento de la aplicación

**Puesta en marcha.**

```
docker compose up        # Fuseki + carga de los grafos + API y web
# abrir http://localhost:8000
```

Los equipos del usuario persisten en el volumen de Fuseki entre arranques. Instrucciones completas en `README.md`. **Repositorio:** <span class="pendiente">[[PENDIENTE: URL del repositorio GitHub]]</span>

**Vistas.**

1. **Pokédex.** Búsqueda por nombre y filtros por tipo y generación sobre las 1025 especies.

![Vista Pokédex. Fuente: `docs/informe/capturas/pokedex.png`.](capturas/pokedex.png)

2. **Ficha.** Datos del grafo (variedades, tipos, estadísticas base, habilidades, evoluciones y enlace a Wikidata) y datos en vivo de PokeAPI, con la fuente indicada. Si PokeAPI no responde, muestra un aviso y sigue con el grafo.

![Vista Ficha. Fuente: `docs/informe/capturas/ficha.png`.](capturas/ficha.png)

3. **Equipos.** Crear, editar y borrar equipos y miembros (nivel, naturaleza, habilidad, objeto, hasta 4 movimientos, IV y EV). Cada cambio se escribe en `grafo/equipos-usuario` por SPARQL Update y el análisis se recalcula.

![Vista Equipos. Fuente: `docs/informe/capturas/equipos.png`.](capturas/equipos.png)

4. **Análisis.** Balance de estadísticas, cobertura defensiva y ofensiva, sugerencias por reglas y exportación a Turtle (consultas 3, 4, 5, 7 y 8).

![Vista Análisis. Fuente: `docs/informe/capturas/analisis.png`.](capturas/analisis.png)

5. **Razonamiento.** Compara lo afirmado con lo inferido, con conteos de triples (§13).

![Vista Razonamiento. Fuente: `docs/informe/capturas/razonamiento.png`.](capturas/razonamiento.png)

6. **Consultas.** El catálogo de 10 consultas, con el código SPARQL junto al resultado (capturas en §10).

**Fuseki.** Interfaz del almacén, accesible en desarrollo con `make dev` (`127.0.0.1:3030`).

![Interfaz de Apache Jena Fuseki con el dataset `pokedex`. Fuente: `docs/informe/capturas/fuseki.png`.](capturas/fuseki.png)

**API REST propia** (documentación interactiva en `/docs`). Lectura: `GET /especies`, `/especies/{id}`, `/equipos`, `/equipos/{id}/analisis`, `/sugerencias`, `/export`, `/razonamiento`, `/procedencia/{id}`, `/consultas`. Escritura: `POST/PUT/DELETE /equipos`, `/equipos/{id}/miembros`, `POST /equipos/{id}/duplicar`.

**Reglas de validación (escritura).** La API rechaza con un mensaje claro: más de 6 miembros, más de 4 movimientos, movimientos repetidos o no aprendibles, habilidad ajena a la variedad, nivel, IV o EV fuera de rango, y EV totales mayores que 510. Fragmento real:

```{.python incluir="api/escritura.py" lineas="54-77"}
```

**Efectividad de tipos.** El multiplicador de un tipo doble es la suma de exponentes con bandera de inmunidad; es la misma regla que aplican las consultas 3, 5 y 7:

```{.python incluir="api/calculo.py" lineas="24-32"}
```

**Acceso a Fuseki** (`api/sparql.py`). Las lecturas y escrituras van por HTTP a los endpoints `/query` y `/update`:

```{.python incluir="api/sparql.py" lineas="35-45"}
```

# 13. Pruebas y resultados obtenidos

**Pruebas automáticas.** `make test` ejecuta pytest: **114 pruebas, todas en verde** (ejecución del 9 de diciembre de 2026, con Fuseki de desarrollo activo; las de integración lo necesitan). Cubren la ontología y la política de IRIs (`test_ontologia.py`), el ETL (`test_etl.py`), el cargador (`test_cargar.py`), la API de lectura (`test_api.py`) y la escritura con sus validaciones (`test_escritura.py`). HermiT se comprobó aparte (sección 7).

**Razonamiento: afirmado frente a inferido.** Resultado real de `GET /razonamiento` (triples en cada caso):

| Deducción | Afirmado | Inferido | Ejemplo |
|---|---:|---:|---|
| `EspecieLegendaria` (clase definida) | 0 | 71 | Articuno |
| `EspecieMitica` (clase definida) | 0 | 23 | Arceus |
| `MovimientoEspecial` (clase definida) | 0 | 225 | Air Slash |
| `evolucionaA` (cadena transitiva) | 0 | 606 | Charmander |
| `schema:Person` (alineación) | 0 | 2 | Cynthia |
| `schema:name` (equivalentProperty) | 0 | 3 758 | Tipo Normal |

![Vista Razonamiento: afirmado frente a inferido. Fuente: `docs/informe/capturas/razonamiento.png`.](capturas/razonamiento.png)

El razonador `owlrl` (OWL RL) partió de 41 799 triples, produjo un cierre de 73 882 y se guardaron **8 979** triples nuevos en `grafo/inferido`, en 32,6 s (`etl/logs/razonar.log`). Fragmento real del cierre:

```{.python incluir="etl/razonar.py" lineas="53-55"}
```

**Comprobaciones puntuales hechas contra Fuseki en marcha:**

- Mewtwo es `:EspecieLegendaria` sin haberlo afirmado: `true`.
- `:charmander :evolucionaA :charizard` se deduce de los nodos `Evolucion`: `true`.
- `entrenador-cynthia` es `schema:Person`: `true`.
- 1022 de 1025 especies (99,7 %) tienen exactamente un `owl:sameAs` hacia Wikidata; 0 `sameAs` hacia `pokeapi.co`.
- Consulta 1 incluye a Quagsire y no a Gyarados; las consultas 1 a 8 y 10 devuelven resultados no vacíos.

**Pruebas de las reglas de escritura (respuestas reales de la API).**

| Petición | Respuesta |
|---|---|
| `PUT /equipos/equipo-demo` (equipo de ejemplo) | 409: «“equipo-demo” es un equipo de ejemplo (solo lectura): duplíquelo con POST /equipos/equipo-demo/duplicar» |
| `POST /equipos` con un miembro de 5 movimientos | 422: «Un miembro lleva como máximo 4 movimientos (recibidos 5)» |

**Limitaciones conocidas.** Las 3 especies sin `sameAs` por ambigüedad en Wikidata (§9). La consulta 10 depende de la red; si falla se muestra un aviso controlado. La web pasa a una sola columna en pantallas de 860 px o menos. La exportación Turtle de la consulta 8 incluye solo nombre, motes y miembros en vocabulario schema.org.

**Cómo reproducir.** `docker compose up` (puesta en marcha), `make dev` (Fuseki publicado en local), `make test` (pruebas), `make etl` (regenera los `.ttl`, varios minutos), `make capturas` y `make figuras` (evidencias), `make informe` (este PDF).

## 13.1 Tabla de alineación: consigna y rúbrica frente a la evidencia

| Consigna o criterio de la rúbrica | Qué se pide | Cómo se cumple | Evidencia |
|---|---|---|---|
| 5.1 Ontología | ≥5 clases, propiedades de objeto y de datos, ≥5 individuos, organización coherente, explicar finalidad | 26 clases, 28 propiedades de objeto, 33 de datos, disjunciones, 7 clases definidas, cadena de propiedades; individuos por miles en los grafos | §7; `ontologia/pokedex.owl`; `protege-hermit.png` |
| 5.2 RDF | URIs, tipos, relaciones, coherencia, datos suficientes, explicar el grafo | 151 439 triples en 8 grafos; IRIs con política común; ejemplos Turtle | §6 y §8; `datos/*.ttl` |
| 5.3 Alineación | `equivalentProperty`, subclases, `sameAs` justificado; sin equivalencias artificiales | `schema.org`, `rdfs:subClassOf` deliberado, 1022 `owl:sameAs` con Wikidata y razones de lo que no se enlaza | §9; `ontologia/alineamiento.ttl`; `etl/wikidata.py` |
| 5.4 SPARQL | ≥4 consultas con código, propósito, resultado y evidencia | 10 consultas: SELECT, FILTER, OPTIONAL, GROUP BY, ASK, CONSTRUCT, Update, SERVICE | §10; `consultas/*.rq`; capturas `consulta-01…10.png` |
| 5.5 Fuente externa | Fuente, información, solicitud, procesamiento, relación | PokeAPI (REST, ETL y en vivo) y Wikidata (SPARQL, ETL y federada) | §11; `etl/`, `api/pokeapi.py` |
| 5.6 Aplicación | Visualizar, recuperar con SPARQL, mostrar la fuente externa, integración | Web con 5 vistas y API; la ficha mezcla grafo y PokeAPI; el razonamiento muestra la procedencia | §12; capturas de vistas |
| 7.1 Informe | 15 secciones, diagramas, código, ejemplos, capturas | Este documento | Secciones 1 a 15 |
| 7.2 Código | `.owl`, `.ttl`, código, consultas, configuración, instrucciones, sin claves | Repositorio con `README.md`; sin secretos | §12; <span class="pendiente">[[PENDIENTE: URL del repositorio GitHub]]</span> |
| 7.3 Video | 5-8 min, ambos integrantes, demo real | Guion con tiempos y reparto | `docs/guion-video.md` |
| Rúbrica 1: Ontología y RDF | Coherencia con el dominio, URIs, relaciones | Ver 5.1 y 5.2 | `docs/rubrica.md` |
| Rúbrica 2: SPARQL y correspondencias | ≥4 consultas, análisis y justificación | Ver 5.3 y 5.4 | `docs/rubrica.md` |
| Rúbrica 3: Fuente externa | Consumo, procesamiento, relación | Ver 5.5 | `docs/rubrica.md` |
| Rúbrica 4: Aplicación y documentación | App funcional, informe y video claros | Ver 5.6, 7.1 y 7.3 | `docs/rubrica.md` |
| 9 Consideraciones: avances integrados | Integrar los avances y corregir según la retroalimentación | Referencias a los dos avances; correcciones en §9 | §2 y §9; carpeta `avance/` |

# 14. Conclusiones

1. La ontología deja de ser un esquema decorativo: las clases definidas hacen que el razonador deduzca que Mewtwo es legendaria, que Lanzallamas es un movimiento especial y que Charmander evoluciona a Charizard, con 8 979 triples nuevos que nadie escribió a mano.
2. La política común de IRIs permitió fundir el catálogo propio y PokeAPI sin enlaces internos; los `owl:sameAs` se reservaron para lo que sí es la misma entidad en otra fuente (Wikidata), con exactamente un enlace por especie en 1022 de 1025 casos.
3. Distinguir `Especie` de `Variedad` fue una decisión de modelado que corrigió una limitación del Avance 2 y permitió analizar formas como Mega-Charizard X.
4. Las consultas, incluida la pregunta guía de la propuesta inicial, responden problemas reales de armado de equipos mediante SPARQL; la federación con Wikidata demuestra la interoperabilidad entre endpoints.
5. Separar lo afirmado de lo inferido (grafo `inferido` y vista Razonamiento) hace visible el valor del razonador y la procedencia de cada dato.
6. **Limitaciones y trabajo futuro:** resolver a mano las tres especies ambiguas en Wikidata, importar y exportar formatos de terceros y simular combates quedaron fuera de alcance.

# 15. Referencias bibliográficas

1. W3C. *OWL 2 Web Ontology Language Document Overview (Second Edition)*. https://www.w3.org/TR/owl2-overview/
2. W3C. *RDF 1.1 Concepts and Abstract Syntax*. https://www.w3.org/TR/rdf11-concepts/
3. W3C. *RDF 1.1 Turtle*. https://www.w3.org/TR/turtle/
4. W3C. *SPARQL 1.1 Query Language*, *SPARQL 1.1 Update* y *SPARQL 1.1 Federated Query*. https://www.w3.org/TR/sparql11-query/
5. W3C. *SPARQL 1.1 Graph Store HTTP Protocol*. https://www.w3.org/TR/sparql11-http-rdf-update/
6. Apache Software Foundation. *Apache Jena Fuseki*. https://jena.apache.org/documentation/fuseki2/
7. PokeAPI. *PokéAPI: RESTful Pokémon API*. https://pokeapi.co/docs/v2
8. Wikimedia Foundation. *Wikidata Query Service*. https://query.wikidata.org/ y propiedad P1685 (número de Pokédex).
9. schema.org. *Vocabulario schema.org*. https://schema.org/
10. Glimm, B., Horrocks, I., Motik, B., Stoilos, G. y Wang, Z. (2014). HermiT: An OWL 2 Reasoner. *Journal of Automated Reasoning*, 53(3), 245-269.
11. Protégé. *Protégé Desktop*. Universidad de Stanford. https://protege.stanford.edu/
12. RDFLib. *RDFLib: Python library for RDF*. https://rdflib.readthedocs.io/ y `owlrl`: https://owl-rl.readthedocs.io/
13. FastAPI. *FastAPI documentation*. https://fastapi.tiangolo.com/
14. Flores Parra, J. M. *Material del curso Web Semántica y Ontologías* y *Examen Final 2026-2*. Arequipa, 2026.
15. Arapa Chua, D. Y. y Poblete Andía, P. F. (2026). *Propuesta inicial de solución (Universo Pokémon)* y *Avance 2: Ontología y datos RDF del dominio Pokémon*. Entregas del curso, Arequipa.

Los nombres, imágenes y datos de Pokémon pertenecen a sus titulares (Nintendo, Game Freak, The Pokémon Company). Este proyecto es académico y sin fines comerciales.
