# Especificación — Pokédex semántica y constructor de equipos (proyecto final WSO)

Versión: 0.3 · Fecha: 2026-12-06 · Estado: aprobada (Piero, 2026-12-06; sin repo GitHub por ahora, solo git local)

## 1. Encuadre

- **Objetivo:** una aplicación web para Pokémon en general (todas las generaciones). Funciona como Pokédex semántica y como constructor y analizador de equipos. Se apoya en un grafo de conocimiento (ontología OWL y datos RDF) que integra el catálogo propio del avance 2, PokeAPI (API REST) y Wikidata (endpoint SPARQL). Toda la información se consulta con SPARQL y un razonador deduce lo implícito.
- **Idea de origen:** el proyecto *Pokemon Team Dashboard* (curso de BI): gestionar equipos y analizarlos fuera del juego. Se reutiliza **la idea** (armar equipos, ver estadísticas y debilidades), no su código, sus datos ni su enfoque en un juego concreto.
- **Usuario:** un jugador de cualquier juego principal que arma o revisa un equipo; también un aficionado que explora el catálogo. Secundario: el docente, que evalúa los conceptos de Web Semántica según la rúbrica.
- **Métrica de éxito:** los 4 criterios de la rúbrica en «Bueno» (5 puntos cada uno) y ningún descuento por usar algo distinto de GitHub o por proyecto incompleto.
- **Fecha límite:** jueves 2026-12-10. Quedan unos 3,5 días de trabajo para dos integrantes (Piero y Davis).

## 2. Problema

La información de Pokémon está repartida: PokeAPI publica JSON sin semántica explícita, Wikidata guarda identidades enciclopédicas, y las wikis y guías tienen las reglas (efectividad de tipos, métodos de evolución). Para armar un equipo, el jugador cruza todo esto a mano: «¿qué debilidades comparte mi equipo?», «¿qué especie cubre esas debilidades?», «¿mis movimientos golpean con ventaja a qué tipos?». Una ontología común permite responder cada pregunta con una consulta y dejar que el razonador deduzca lo implícito: clases derivadas, evolución transitiva y equivalencias con otros vocabularios.

## 3. Alcance

### Incluye

1. **Ontología v2** (`ontologia/pokedex.owl`, editada en Protégé y comprobada con HermiT). Amplía la del avance 2 sin romper sus IRIs (`http://ejemplo.org/pokedex#`).
   - **Catálogo:**
     - `EspeciePokemon`, con las subclases definidas `EspecieLegendaria`, `EspecieMitica` y `EspecieBebe`. Se clasifican a partir de los indicadores booleanos de PokeAPI, igual que `MovimientoDeCuracion`.
     - `Variedad`: forma jugable de una especie, con sus propios tipos, estadísticas y habilidades. Por ejemplo, Raichu y Raichu de Alola, o Charizard y Mega-Charizard X. Una especie se relaciona con sus variedades por `tieneVariedad` y tiene una `variedadPorDefecto`.
       - **Qué pertenece a cada nivel:** `esDeTipo`, `tieneHabilidad`, `tieneHabilidadOculta`, `aprendeMovimiento` y las estadísticas base tienen como dominio `Variedad`. `idNacional`, los indicadores (legendaria, mítica, bebé), `debutaEn` y la evolución pertenecen a `EspeciePokemon`.
       - Cuando se dice «especie de tipo X» o «especie que aprende Y», se refiere a su `variedadPorDefecto`. Las demás variedades se ven en la ficha y se pueden elegir como miembros de un equipo.
       - **Migración del avance 2:** cada especie recibe una variedad por defecto (`:variedad-<slug>`), a la que se trasladan sus tipos, habilidades, movimientos, altura y peso.
   - **Política de IRIs** (común a `propio`, el ETL y los equipos, para que las fuentes coincidan sin `sameAs` internos). Prefijo `:` = `http://ejemplo.org/pokedex#`; los slugs son los de PokeAPI, en inglés y en minúsculas:
     - Especie: `:<slug-especie>` (`:charizard`). Variedad: `:variedad-<slug-pokemon>` (`:variedad-charizard`, `:variedad-charizard-mega-x`).
     - Tipo: `:tipo-<nombre en español sin tildes>`, como en el avance 2 (`:tipo-agua`, `:tipo-electrico`).
     - Movimiento: `:mov-<slug>` (`:mov-energy-ball`). Habilidad: `:habilidad-<slug>`. Naturaleza: `:naturaleza-<slug>`. Objeto: `:objeto-<slug>`. Estadística: `:stat-<slug>`.
     - Generación: `:generacion-<n>`. Región: `:region-<slug>`. Juego: `:juego-<slug>`. Evolución: `:evolucion-<desde>-<hacia>`.
     - Los IRIs del avance 2 que no siguen esta política (p. ej. `:energibola`, `:habilidad-cura-natural`) se renombran en la migración.
     - `Tipo`, con `debilContra`, `resistenteContra` e `inmuneContra`. **Sentido:** `A debilContra B` significa que el tipo defensor A recibe ×2 del tipo atacante B; `resistenteContra` significa ×0,5 e `inmuneContra`, ×0. Si un par de tipos no tiene relación, el daño es ×1.
       - **Efectividad sobre una variedad:** es el producto de los multiplicadores de sus tipos (uno o dos).
       - En SPARQL se calcula por tipo atacante con agregación: cada tipo defensor aporta un exponente (+1 si es débil, −1 si resiste, 0 en otro caso) y una marca de inmunidad. El multiplicador es 0 si hay alguna inmunidad y, si no, 2^(suma de exponentes), es decir ×4, ×2, ×1, ×0,5 o ×0,25.
       - La variedad se clasifica como **débil** (>1), **neutra** (=1), **resistente** (0 < m < 1) o **inmune** (0). Así, Quagsire (Agua/Tierra) es inmune a Eléctrico y Gyarados (Agua/Volador) es ×4 a Eléctrico.
       - Todas las consultas de cobertura, búsqueda y sugerencia usan este cálculo, nunca la relación de un solo tipo.
     - `Movimiento`, con `tipoDeMovimiento` (dominio `Movimiento`, rango `Tipo`, funcional; distinta de `esDeTipo`, que es de `Variedad`), `potencia`, `claseDeDanio`, y las subclases definidas `MovimientoFisico`, `MovimientoEspecial` y `MovimientoEstado` (según `claseDeDanio`), además de `MovimientoDeCuracion`.
     - `Habilidad`. La habilidad oculta se marca con la propiedad `tieneHabilidadOculta`.
     - `Generacion`, `Region` y `Juego`.
     - `Objeto`, con las subclases `ObjetoEvolutivo` y `ObjetoEquipable`.
     - `Naturaleza`, que `aumenta` y `disminuye` una `Estadistica` (×1,1 y ×0,9). Las 5 naturalezas neutras (p. ej. Fuerte) no tienen `aumenta` ni `disminuye`, y su multiplicador es 1 en todas las estadísticas. Hay 6 estadísticas como individuos: PS, Ataque, Defensa, Ataque Especial, Defensa Especial y Velocidad.
   - **Evolución reificada:** la clase `Evolucion` tiene `desde`, `hacia`, `disparador` (nivel, objeto, intercambio, amistad…), `nivelMinimo` y `requiereObjeto`. Se mantiene `evolucionaA`, que es transitiva y se deduce con la cadena `esOrigenDe o hacia`, donde `esOrigenDe owl:inverseOf desde` es una propiedad con nombre. Ya se comprobó el 2026-12-06 con un grafo mínimo que owlrl deduce `charmander evolucionaA charmeleon` y, por transitividad, `charizard`.
   - **Capa del entrenador** (la idea del dashboard):
     - `Entrenador` → `tieneEquipo` → `Equipo`.
     - `Equipo` → `tieneMiembro` (máximo 6) → `MiembroDeEquipo`.
     - Cada `MiembroDeEquipo` es un Pokémon concreto configurado: `esDeVariedad`, `mote`, `nivel`, `tieneNaturaleza`, `habilidadElegida`, `llevaObjeto` y `usaMovimiento` (máximo 4).
     - **IV y EV:** 12 propiedades de datos funcionales con dominio `MiembroDeEquipo` y rango `xsd:integer`: `ivPs`, `ivAtaque`, `ivDefensa`, `ivAtaqueEsp`, `ivDefensaEsp`, `ivVelocidad` y sus equivalentes `ev…`. No se reifican, para que el CRUD y el borrado sean un solo patrón por miembro.
     - Los equipos de usuario pertenecen a un entrenador fijo, `:entrenador-local` (en `equipos-usuario`); Cynthia y el equipo demo pertenecen a sus entrenadores de ejemplo.
     - **Reglas de validación**, aplicadas en la API:
       - nivel de 1 a 100; cada IV de 0 a 31; cada EV de 0 a 252, con un total de EV ≤ 510;
       - la habilidad debe ser una de la variedad (normal u oculta);
       - los movimientos no se repiten dentro del miembro;
       - el objeto debe ser un `ObjetoEquipable` y la naturaleza, una de las 25;
       - los movimientos deben poder aprenderse por la variedad o, si esta no tiene movimientos propios en PokeAPI (megaevoluciones y algunas formas), por la `variedadPorDefecto` de su especie.
     - El equipo de Cynthia del avance 2 se migra a este modelo.
   - Estadísticas base como propiedades de datos de la `Variedad` (`psBase`, `ataqueBase`, …).
   - Clases disjuntas, propiedades funcionales y transitividad, como en el avance 2. `Variedad` y `MiembroDeEquipo` se suman a las disjuntas.
   - **Alineación** (`ontologia/alineamiento.ttl`):
     - `nombre ≡ schema:name`, `descripcion ≡ schema:description`, `altura ≡ schema:height` y `peso ≡ schema:weight` (`owl:equivalentProperty`, como en el avance 2).
     - `Entrenador ⊑ schema:Person` y `Region ⊑ schema:Place` (`rdfs:subClassOf`, a propósito y no por equivalencia).
     - `Equipo ⊑ schema:Collection`, porque un equipo es una colección de miembros.
     - `owl:sameAs` de especie a Wikidata (§3.4) y `rdfs:seeAlso` a PokeAPI.
2. **Datos RDF en Turtle, uno por grafo con nombre**, para dejar a la vista de dónde viene cada dato. Los IRI de grafo son `http://ejemplo.org/pokedex/grafo/<nombre>` (abreviado `grafo/<nombre>`; se descartó `urn:g:*` porque no es un URN válido según el RFC 8141 y Fuseki lo rechaza):
   - `grafo/ontologia`: `ontologia/pokedex.owl` más `ontologia/alineamiento.ttl` (TBox y axiomas de alineación).
   - `grafo/propio`: catálogo del avance 2, corregido.
   - `grafo/pokeapi`: datos traídos por el ETL, salvo los movimientos aprendibles.
   - `grafo/pokeapi-movimientos`: movimientos aprendibles por variedad.
   - `grafo/wikidata`: enlaces de identidad.
   - `grafo/equipos-ejemplo`: equipos de ejemplo versionados (`datos/equipos-ejemplo.ttl`). Incluye el de Cynthia y el **equipo demo** de C9.
   - `grafo/equipos-usuario`: equipos que crea el usuario en la app. Solo existen en el volumen de Fuseki, nunca se versionan ni se recargan.
   - **Consultas:** el dataset usa `tdb2:unionDefaultGraph true`, de modo que las consultas leen la unión sin `GRAPH`. `GRAPH` solo aparece en `/procedencia`, en la vista Razonamiento (para separar `grafo/inferido` de lo afirmado) y en las escrituras, que siempre apuntan a `grafo/equipos-usuario`.
   - **Recarga al arrancar:** en cada arranque se reemplazan los grafos versionados (todos salvo `equipos-usuario`) con HTTP PUT por grafo, sin tocar `equipos-usuario`. Los equipos de ejemplo son de solo lectura: la API responde **409** a PUT/DELETE de un equipo de ejemplo y a altas, cambios o bajas de sus miembros, comprobando si la IRI del equipo está en `grafo/equipos-ejemplo`. Para modificar uno se usa `POST /equipos/{id}/duplicar`, que lo copia con IRIs nuevas en `equipos-usuario`.
   - `grafo/inferido`: deducciones del razonador.
3. **ETL de PokeAPI (fuente externa A, REST)** (`etl/pokeapi.py`: httpx + rdflib, caché en disco y concurrencia moderada). Carga:
   - Las 1025 especies, con nombre en español, indicadores, generación y cadena evolutiva.
   - Sus variedades (por defecto, regionales y megaevoluciones, sin las cosméticas), con tipos, estadísticas base y habilidades. Las variedades sin movimientos en PokeAPI se registran en el log; la validación usa entonces los movimientos de la variedad por defecto (§3.1).
   - Movimientos: datos de cada uno y movimientos aprendibles por variedad (unión de todos los grupos de versiones, sin repetir).
   - Los 18 tipos con sus relaciones de daño actuales, más naturalezas, objetos evolutivos y equipables, generaciones, regiones y juegos.
4. **Enlace con Wikidata (fuente externa B, SPARQL)** (`etl/wikidata.py`): busca cada especie por su número de Pokédex (P1685) y escribe `owl:sameAs` entre la especie propia y su entidad en Wikidata.
   - Solo se aceptan ítems que son instancia (P31) de la clase «especie Pokémon» de Wikidata (el QID se fija en el corte 2) y, si P1685 tiene calificador, el valor que corresponde a la Pokédex nacional.
   - Se escribe **un único** `sameAs` por especie. Los números ambiguos o sin coincidencia van a un log y no se enlazan. El catálogo incluye además una consulta federada (`SERVICE <https://query.wikidata.org/sparql>`).
5. **Razonamiento selectivo:** después del ETL se calcula el cierre OWL RL con owlrl sobre el **núcleo**: la ontología y los grafos `propio`, `pokeapi` y `equipos-ejemplo`. Los equipos del usuario no se razonan: solo usan consultas, y sus clases ya están afirmadas al crearlos. Quedan fuera dos conjuntos:
   - **Los movimientos aprendibles.** Van en un grafo aparte, `grafo/pokeapi-movimientos`. La única regla de la ontología que les afecta es el dominio y rango de `aprendeMovimiento`. Su consecuencia (que el sujeto es una `Variedad` y el objeto un `Movimiento`) ya está afirmada en el núcleo, así que razonarlos no aporta nada nuevo.
   - **Los `owl:sameAs` hacia Wikidata.** La regla de igualdad de OWL RL copiaría cada triple de la especie en la IRI de Wikidata. Eso duplica el grafo y es la causa de los resultados repetidos del avance 2. Lo que significa `sameAs` se muestra con una consulta que sigue el enlace.
   - En `grafo/inferido` solo se guarda lo deducido que no estaba afirmado (la diferencia), no el cierre completo.
   - El ETL registra en un log cuántos triples entran, cuántos salen y cuánto tarda.
6. **Correcciones del avance 2:**
   - Los enlaces a `pokeapi.co/api/v2/...` pasan de `owl:sameAs` a `rdfs:seeAlso`: son documentos JSON, no la entidad.
   - Los `owl:sameAs` a DBpedia se mantienen solo si se comprueba que el recurso existe.
   - La consulta de alineación filtra los duplicados que produce `sameAs`.
7. **Catálogo de consultas** (`consultas/*.rq`, 10). Cada una lleva en la cabecera, como comentario, su propósito, sus parámetros y el resultado esperado.
   - Las consultas que trabajan sobre un equipo (3, 4, 5, 7 y 8) usan por defecto el **equipo demo** (`:equipo-demo`, en `equipos-ejemplo`). La vista Consultas permite cambiarlo por otro equipo existente, elegido de una lista.
   - La consulta 9 (SPARQL Update) se **muestra pero no se ejecuta** en la vista Consultas. La ejecuta la vista Equipos; su evidencia es el cambio que se ve después.
   1. Búsqueda semántica: especies de tipo Agua que aprenden un movimiento de estado y no son débiles a Eléctrico (SELECT con FILTER NOT EXISTS). Es la pregunta de la propuesta inicial.
   2. Ficha de especie con datos opcionales (OPTIONAL): variedades, habilidad oculta, evolución y enlace a Wikidata.
   3. Cobertura defensiva del equipo: cuántos miembros son débiles, resisten o son inmunes a cada tipo atacante (GROUP BY, COUNT, HAVING).
   4. Cobertura ofensiva del equipo: a qué tipos defensores golpean con ventaja (×2) los movimientos elegidos, según su `tipoDeMovimiento`. Se excluyen los `MovimientoEstado`.
   5. Recomendación por reglas (sin IA, solo SPARQL). Una debilidad es **compartida** si 3 o más miembros tienen un multiplicador >1 frente a ese tipo atacante. Se sugieren especies cuya variedad por defecto tiene un multiplicador <1 (resiste o es inmune) frente a **al menos una** de esas debilidades. Se excluyen las especies que ya están en el equipo y se ordenan por número de debilidades compartidas cubiertas (de mayor a menor) y luego por la suma de estadísticas base. Máximo 20 resultados. Si no hay debilidad compartida, la respuesta es una lista vacía con el mensaje «el equipo no tiene debilidades compartidas».
   6. Líneas evolutivas que requieren un objeto (pregunta de la propuesta inicial).
   7. ¿Tiene el equipo una debilidad compartida por 3 o más miembros? (ASK)
   8. Exportar el equipo como grafo `schema:` (CONSTRUCT), para demostrar la alineación de vocabularios. La plantilla del CONSTRUCT emite los términos `schema:` (`schema:Collection`, `schema:name`, `schema:member`) a partir de las propiedades propias. No depende de la inferencia, así que también sirve para los equipos de usuario.
   9. Crear, editar y borrar equipos y miembros (INSERT/DELETE de SPARQL Update), que la app usa por dentro.
   10. Consulta federada a Wikidata (SERVICE).
8. **Triple store:** Apache Jena Fuseki en Docker, con un dataset TDB2 `pokedex` (`unionDefaultGraph`). Lectura en `/pokedex/query`; escritura en `/pokedex/update` y `/pokedex/data`, que solo usa la API.
   - **El puerto 3030 no se publica:** Fuseki solo es accesible dentro de la red de Docker, con su interfaz de administración incluida.
   - Para la demostración de Fuseki en el video existe el perfil `dev` (`docker compose --profile dev up`), que publica el 3030 solo en `127.0.0.1`. El README lo documenta como modo de desarrollo.
9. **API** (FastAPI):
   - `GET /especies?tipo=&gen=&clase=&noDebilA=` y `GET /especies/{id}`. La ficha combina el grafo con una llamada en vivo a PokeAPI (sprite y texto de la Pokédex), con caché y un aviso si la API no responde.
   - `GET/POST/PUT/DELETE /equipos` y `/equipos/{id}/miembros`.
   - `GET /equipos/{id}/analisis` (coberturas defensiva y ofensiva, estadísticas reales de cada miembro) y `GET /equipos/{id}/sugerencias`.
   - `GET /equipos/{id}/export` devuelve Turtle (CONSTRUCT) y `POST /equipos/{id}/duplicar` copia un equipo, por ejemplo uno de ejemplo, como equipo de usuario.
   - `GET /razonamiento`: conteos de triples afirmados e inferidos y ejemplos de deducciones (clases definidas, `evolucionaA`, alineación).
   - **Identificadores:** `{id}` de especie es el número nacional (entero 1–1025). `{id}` de equipo es el slug local de su IRI, validado con `^[a-z0-9-]{1,40}$`. `clase=` admite `legendaria`, `mitica`, `bebe` o se omite.
   - `GET /consultas` y `POST /consultas/{nombre}`: solo ejecuta consultas del catálogo, nunca texto libre.
   - `GET /procedencia/{id}`: qué triples vienen de cada grafo.
10. **Frontend web** (React + Vite + TypeScript), con estas vistas:
    - **Pokédex:** búsqueda con filtros (tipo, generación, clase, «no débil a…»).
    - **Ficha:** datos del grafo, variedades, cadena evolutiva con sus disparadores, panel «en vivo desde PokeAPI» y procedencia.
    - **Equipos:** crear varios equipos y configurar cada miembro (variedad, mote, nivel, naturaleza, habilidad, objeto, 4 movimientos, IV/EV).
    - **Análisis del equipo:** matriz de cobertura defensiva y ofensiva, radar de estadísticas reales, sugerencias y exportación a Turtle.
    - **Consultas:** catálogo con el código SPARQL, botón de ejecutar y tabla de resultados, como evidencia.
    - **Razonamiento:** comparación entre lo afirmado y lo inferido, con conteo de triples.
11. **Puesta en marcha con una orden:** `docker compose up` levanta Fuseki y la API, y carga los `.ttl` ya generados que vienen en el repositorio (§3.2). La API sirve también la web compilada, así que todo responde en `http://localhost:8000`. Volver a ejecutar el ETL es opcional (`make etl`).
12. **Entregables:**
    - Repositorio público nuevo y exclusivo, con README que enlaza al repo de avances.
    - Informe PDF con las 15 secciones de la consigna.
    - Guion del video (5 a 8 minutos, con los dos integrantes).
    - Rúbrica respondida.

### Fuera de alcance

- Formas cosméticas (Pikachu con gorra, Gigamax, totémicas) y juegos derivados (spin-offs).
- Simulación de combates y cálculo de daño. Las estadísticas reales del miembro sí se calculan con base, IV, EV, nivel y naturaleza: es una fórmula determinista, no una simulación.
- Recomendaciones con IA o aprendizaje automático: las sugerencias son reglas SPARQL.
- Importar o exportar en formatos de terceros (p. ej. Showdown). Queda como mejora futura.
- Autenticación, multiusuario y despliegue en Internet. La app es local.
- Almacenar imágenes: los sprites se muestran desde la URL de PokeAPI.
- Una consola SPARQL de texto libre contra el endpoint de escritura.

## 4. Criterios de aceptación

- [ ] **C1** Dado el repositorio recién clonado, cuando se ejecuta `docker compose up`, en menos de 3 minutos la web responde en `http://localhost:8000` y Fuseki contiene los 7 grafos versionados (`ontologia`, `propio`, `pokeapi`, `pokeapi-movimientos`, `wikidata`, `equipos-ejemplo`, `inferido`), todos con al menos un triple. En un segundo arranque, los equipos de usuario creados antes siguen ahí, sin cambios ni duplicados.
- [ ] **C2** HermiT en Protégé declara consistente la ontología v2, que tiene ≥15 clases, propiedades de objeto y de datos, disjunciones, ≥3 clases definidas y una cadena de propiedades. Hay una captura que lo prueba.
- [ ] **C3** El grafo `pokeapi` contiene las 1025 especies, cada una con al menos una variedad que tiene tipos, estadísticas base y habilidades. Una consulta de conteo lo demuestra.
- [ ] **C4** Tras el razonamiento: Mewtwo es `EspecieLegendaria` sin haberlo afirmado, Lanzallamas es `MovimientoEspecial`, `charmander evolucionaA charizard` se deduce a partir de los nodos `Evolucion` (sin afirmarlo directamente) y Cynthia es `schema:Person`. En el corte 1 se comprueba con un grafo mínimo antes del ETL.
- [ ] **C5** Al menos el 95 % de las especies tiene **exactamente un** `owl:sameAs` hacia una entidad de Wikidata con el mismo número de Pokédex, y ninguna URL de la API REST aparece como objeto de `owl:sameAs`.
- [ ] **C6** Las 9 consultas de lectura (todas salvo la 9) se ejecutan desde la vista Consultas, con el equipo demo cuando necesitan un equipo, y devuelven resultados no vacíos y coherentes con su cabecera. La consulta 10 (federada) también se acepta si muestra un aviso controlado de «Wikidata no disponible». La consulta 1 **incluye a Quagsire** (Agua/Tierra, inmune a Eléctrico, aprende movimientos de estado) y **excluye a Gyarados** (×4 a Eléctrico). La vista muestra el código junto al resultado. La consulta 9 se muestra y su efecto se comprueba en C8.
- [ ] **C7** La ficha de una especie muestra a la vez datos del grafo y datos en vivo de PokeAPI, indicando la fuente. Si PokeAPI no responde, la ficha sigue funcionando con el grafo y muestra un aviso.
- [ ] **C8** Al crear, editar o borrar un equipo o un miembro, el cambio persiste en `grafo/equipos-usuario` (SPARQL Update) y el análisis se recalcula. La API rechaza, con un mensaje claro, todo lo que incumpla las reglas de validación de §3.1: más de 6 miembros, más de 4 movimientos, movimiento no aprendible, habilidad ajena a la variedad, nivel, IV o EV fuera de rango, o EV totales > 510, y movimientos repetidos. Un miembro Mega-Charizard X puede tener movimientos de Charizard. PUT/DELETE sobre el equipo demo devuelve 409 y no altera C6 ni C9; tras `POST /equipos/equipo-demo/duplicar`, la copia sí se puede editar.
- [ ] **C9** Para el **equipo demo** (documentado en `datos/equipos-ejemplo.ttl`, con al menos un miembro de dos tipos con ×4 y otro con una inmunidad que anula una debilidad), la vista Análisis muestra los multiplicadores correctos (×4, ×0, etc.) y marca la debilidad compartida por 3 o más miembros. Las sugerencias cumplen la regla de la consulta 5 (§3.7): como máximo 20, ninguna del equipo, cada una con multiplicador <1 frente a al menos una debilidad compartida, ordenadas por cobertura.
- [ ] **C10** La API solo ejecuta consultas del catálogo, valida los parámetros y no interpola texto del usuario en SPARQL. Con `docker compose up` (sin el perfil `dev`), el puerto 3030 no responde desde el host.
- [ ] **C11** El README explica instalación, ejecución, estructura y fuentes, y enlaza al repo de avances. El repositorio no contiene claves (ninguna fuente las necesita).
- [ ] **C12** El informe PDF tiene las 15 secciones de la consigna, con diagramas (ontología, grafo, arquitectura), código, capturas reales y la tabla de alineación justificada.

## 5. Cortes verticales

| Corte | Qué se puede usar o enseñar al terminarlo | Criterios | Día |
|---|---|---|---|
| 0 | Repositorio público creado, esqueleto y `docker compose` con Fuseki vacío | C1 (parcial), C11 (parcial) | dom 6 |
| 1 | Ontología v2 en Protégé, comprobada con HermiT; avance 2 corregido | C2 | lun 7 |
| 2 | ETL de PokeAPI y Wikidata + razonamiento → `.ttl` por grafo, cargados en Fuseki | C3, C4, C5 | lun 7 |
| 3 | API FastAPI y catálogo `.rq`, todo ejecutable con curl | C6 (API), C10 | mar 8 |
| 4 | Web: Pokédex, Ficha (con PokeAPI en vivo) y Consultas | C6, C7 | mar 8 |
| 5 | Web: Equipos (CRUD) y Análisis (coberturas, radar, sugerencias, export); Razonamiento | C8, C9 | mié 9 (mañana) |
| 6 | Código congelado, capturas, informe PDF, guion, rúbrica | C11, C12 | mié 9 |
| — | Grabación del video y entrega en Classroom (el equipo) | — | jue 10 |

## 6. Decisiones técnicas

- **Stack:** Fuseki (TDB2, Docker) + Python 3.12 (rdflib, owlrl, httpx, FastAPI) + React + Vite + TypeScript.
  - Se mantiene Fuseki como endpoint SPARQL, como en la propuesta inicial.
  - El backend pasa de Node a Python para reutilizar rdflib en el ETL, el razonador y la API con un solo lenguaje.
  - Streamlit queda descartado por decisión del equipo.
- **Objetivo Baseline:** Widely available.
- **Datos y dónde viven:**
  - Los `.ttl` generados se guardan en `datos/` y se versionan, para que el docente no tenga que ejecutar el ETL.
  - La caché del ETL (`.cache/`) no se versiona.
  - Los equipos que cree el usuario viven en el volumen de Fuseki.
  - Los equipos de ejemplo viven en `datos/equipos-ejemplo.ttl`.
- **Tabla de tipos:** la actual (18 tipos, con Hada), porque la herramienta es general.
- **Gráficos:** radar y matrices en SVG propio o con una librería ligera; se decide en el corte 5.
- **Dependencias externas y su coste** (todas gratuitas):
  - PokeAPI: sin clave, de uso justo. Caché obligatoria y como mucho unas 5 peticiones concurrentes.
  - Wikidata Query Service: User-Agent genérico del proyecto.
  - DBpedia: opcional, porque es inestable.

## 7. Datos, privacidad y seguridad

- No se manejan datos personales: los equipos son datos de juego. No hace falta ningún secreto.
- Solo la API escribe en Fuseki. El puerto de Fuseki no se publica (§3.8); el perfil `dev` lo abre solo en `127.0.0.1`. Los textos libres del usuario (mote, nombre de equipo) entran en SPARQL como literales escapados por rdflib, nunca concatenados.
- Las consultas se parametrizan con valores validados (IRIs de una lista blanca y enteros acotados), nunca con texto concatenado.

## 8. Riesgos y supuestos

| Riesgo o supuesto | Probabilidad | Plan si ocurre |
|---|---|---|
| El volumen de movimientos aprendibles vuelve inviable owlrl | **Resuelto** (medido el 2026-12-06 con grafos sintéticos y la ontología del avance) | owlrl escala casi en línea recta. Núcleo de 1025 especies: 19 000 → 34 000 triples en 19 s. Peor caso (1300 variedades × 100 movimientos + `sameAs`): 154 000 → 315 000 triples en 174 s y 266 MB de RAM. Viable, pero duplica el grafo, por eso se adopta el razonamiento selectivo (alcance §3.5): se espera menos de 30 s. Criterio para el plan B: si el núcleo real supera los 120 s, se materializan las clases definidas, la transitividad y la equivalencia de propiedades con reglas `INSERT … WHERE`, documentadas como equivalentes a las de OWL RL |
| El ETL completo (unas 4000 peticiones) tarda o PokeAPI aplica límites | Media | Caché en disco y reanudación. Los `.ttl` se versionan, así la demo no depende del ETL. Plan B: generaciones 1 a 5 primero y el resto después |
| Wikidata se cae durante el video | Media | Los `sameAs` ya están materializados. La consulta federada se graba antes como respaldo |
| Variedades sin nombre en español ni datos completos | Media | Usar el nombre en inglés como respaldo y reportar los huecos del ETL |
| Falta tiempo para el frontend | Media | Recortar en este orden: Razonamiento → radar → cobertura ofensiva → filtros avanzados. Pokédex, Ficha, Consultas, Equipos y cobertura defensiva son obligatorias |

## 9. Preguntas abiertas

- [x] Nombre del repositorio: `pokedex-semantica-final`, lo crea el equipo · 2026-12-06
- [x] Reparto: Piero hace todo el trabajo restante; en el video participan ambos (exigido por la consigna) · 2026-12-06

## 10. Revisiones (pez dorado)

| Fecha | Enfoque | Veredicto | Aplicados | Descartados (motivo) |
|---|---|---|---|---|
| 2026-12-06 | funcionalidad | NO LISTO (1 bloqueante, 7 importantes, 4 menores) | Los 12: efectividad con dos tipos (§3.1), especie frente a variedad, inverso con nombre (verificado con owlrl), puerto de Fuseki y perfil `dev`, grafos de equipos separados y recarga, `unionDefaultGraph`, C6 sin Update y con equipo demo, movimientos de las megas, 10 consultas, alineación en §3.1, un solo `sameAs` de Wikidata, rangos de validación | — |
| 2026-12-06 | funcionalidad (revisor nuevo) | LISTO CON CAMBIOS (0 bloqueantes, 5 importantes, 7 menores) | Los 12: `tipoDeMovimiento`, equipos de ejemplo protegidos (409 + duplicar), grafo `grafo/ontologia` (7 versionados), IV/EV como 12 propiedades funcionales, reglas de las sugerencias, ruta `equipos-ejemplo.ttl` unificada, excepción de `GRAPH` en Razonamiento + endpoint, naturalezas neutras, C6 verificable (Quagsire sí, Gyarados no), movimientos sin repetir y `:entrenador-local`, CONSTRUCT sin depender de la inferencia, aviso controlado de Wikidata | — |
