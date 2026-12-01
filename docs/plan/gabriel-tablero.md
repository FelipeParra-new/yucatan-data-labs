# Tablero de Gabriel: Claude Code + Cursor

Fuente única de estado para las dos herramientas. Al empezar, lee tu carril; al terminar, cambia el estado de tus filas y agrega tres líneas en la Bitácora. Fecha límite: jueves 3 de diciembre de 2026, 23:59 (ese día es el pitch).

## Decisiones vigentes

- Arista: dos municipios comparten oficina (`c_oficina`) o prefijo de 3 dígitos del CP. Peso = |diferencia de CP mediano| (mediana baja de los CP distintos). Evidencia: `benchmark/explore_edges.py`.
- Reglas del equipo: `CLAUDE.md`. Claude Code y Cursor lo cargan solos.
- CC = Claude Code (saldo compartido con claude.ai). CU = Cursor (saldo aparte). Gabriel decide, revisa y escribe con sus palabras.
- Una sola corrida oficial del benchmark (CC-6), en una sola máquina y con el código congelado; de ahí salen las cifras del reporte y de las slides 4, 5 y 7.
- El LRU arranca ya (el PR #5, con `HashTable.delete`, está en main): se recupera de 0a54f23.
- LRU: una capacidad que no sea un entero ≥ 0 (`True` incluido) lanza `ValueError`, como `add_edge` con pesos negativos; 0 se permite (`put` no guarda nada). La tasa de aciertos incluye el arranque en frío, y se declara.
- Autocompletar: se acepta la línea base de Román con corte en k (documentada) como «recorrido con corte en k»; la ventaja del trie es una cota inferior. Se le piden los mismos 100 prefijos.
- Punto de equilibrio: el arnés empareja el `build_s` del caso build con las consultas (`trie_pruned` usa el trie) y toma la construcción del AVL de Felipe; a Román se le pide quitar `build/avl`.
- Dijkstra se queda en O((V + E) log V) (log E ≤ 2 log V).
- Push (cambia la del 30 nov en la mañana): el #8 sigue sin revisión y estos commits nunca corrieron en 3.10 ni 3.12, así que van al #8 en vez de esperar. Antes de empujar, `gh pr view 8 --json state`: si sigue abierto, push a `gabriel`, título y descripción del #8 según lo que trae, y comentario a Felipe con los commits nuevos; si ya se unió, PR nuevo. La integración del #7 va igual. Todo en main antes del miércoles 2 a las 12:00.
- `set` y `dict` en `benchmark/`: `lru_bench.py` y `bench.py` no se cambian. La regla del `CLAUDE.md` protege las estructuras; en `benchmark/` la biblioteca estándar puede ser línea base, preparar datos u ordenar resultados fuera de la medición, nunca dentro de una estructura ni ayudando a una estructura medida. Comprobado el 30 nov: ninguna región medida de los dos archivos los usa.
- Cada dueño mide sus estructuras: cuando el PR #7 esté en main, `bench.py` llama a su `run()` como al de Felipe y deja de medir hash y trie por su cuenta.
- Corrida oficial: miércoles 2, en la máquina de Gabriel, sobre main, anotando el SHA medido. Propuesta: congelar el código medido el miércoles a las 12:00.

## Carriles

| Id | Tarea | Archivos | Estado |
|---|---|---|---|
| CC-1 | Filas del AI log del arnés y del grafo: proponer el texto; Gabriel confirma la última columna | `AI_LOG.md` | hecho; falta la última columna de la fila de la integración |
| CC-2 | Mensaje para Román: formato de retorno de `bfs_hops` y `shortest_path` para el Engine, y petición de `HashTable.delete(key)` para el LRU (propuesta: la versión de 0a54f23) | — | hecho: `delete` en main (PR #5); Román se adapta a que `undo` y `redo` regresen `QuerySnapshot` |
| CU-1 | Revisión cruzada de `core/graph.py` y `benchmark/bench.py` con un modelo que no sea Claude: hallazgos con archivo:línea, sin editar | — | cerrado: revisión en el IDE sobre fc55254; 3 hallazgos válidos corregidos en 29e690b, 2 inválidos |
| CU-2 | Revisar el PR #3 de Felipe: cifras del reporte contra `benchmark/results/felipe.csv`; Gabriel comenta y aprueba | — | hecho: aprobación publicada en el #3; conflictos con main los resuelve Felipe |
| CC-3 | Corregir lo que Gabriel acepte de CU-1; commit de la guardia `tests/test_core_rules.py` si Gabriel la aprueba (avisar al equipo: corre en el CI); push y PR gabriel → main; merge de main cuando el PR #3 esté unido | `core/graph.py`, `benchmark/bench.py`, sus pruebas, `tests/test_core_rules.py` | en curso: merge con la rama de Cursor hecho (5c707ee); guardia aprobada y en commit aparte; PR #4 unido a main con 29e690b (merge 16e0d65, 30 nov 13:46); f4ca03f y e58e211 quedaron fuera: van en un PR nuevo con el merge de main (a2d6ba7) |
| CU-3 | `QueryHistory` (dos pilas) y `BatchQueue` (cola, FIFO) con sus pruebas. Gabriel lo escribe con Tab; el Agent, solo las pruebas. Puede importar `LinkedQueue` de `core/graph.py` sin modificarlo | `core/history.py`, `tests/test_history.py` | existe (agente en la nube de Cursor, 0a54f23): cumple el contrato y la guardia; falta CC-4 y que Gabriel lo entienda línea por línea |
| CC-4 | `/code-review` de `core/history.py` (ya está en la rama); CU corrige | — | hecho: Cursor corrigió 1, 3, 5 y 6 (f4ca03f), revisado; el 2 cerrado: Román se adapta a que `undo` y `redo` regresen `QuerySnapshot` (la API no cambia); el 4 (historial sin tope) va a límites del reporte (CU-6) |
| CU-4 | Gráficas log-log de `bench.csv`, pendiente medida contra la teórica y punto de equilibrio. Pruebas con `skipUnless(matplotlib)`: el CI no instala matplotlib | `benchmark/charts.py`, `tests/test_charts.py` | hecho en ef6ca6d y revisado (`/code-review`, 30 nov): 5 hallazgos importantes y 3 menores para Cursor, en la Bitácora |
| CU-5 | LRU (nivel 3) y su tasa de aciertos con una corriente sesgada (SEED = 26). Se decide el martes 1 a las 20:00. Sin `remove(key)`: plan B con una casilla mutable por clave, declarando que el mapa crece con las claves distintas | `core/lru.py`, `tests/test_lru.py`, `benchmark/lru_bench.py` | corregido en a898c83 y verificado; conectado a `bench.py` por Claude Code (filas `hit_rate` en `bench.csv`) |
| CU-6 | Borrador de los recuadros de Gabriel en `report/reporte.tex` (grafo e historial, arnés y punto de equilibrio, LRU, límites: incluir el historial sin tope, de CC-4); Gabriel lo reescribe. Requiere el PR #3 en main | `report/reporte.tex` (solo sus recuadros) | pendiente |
| CU-7 | Guion de la demo (3 min) y texto de las slides 6 y 7. Si el Engine no está, la demo llama a los módulos | `docs/pitch/`, `benchmark/demo.py` | borradores en la rama (`docs/pitch/`, `benchmark/demo.py`), con cifras del 30 nov; falta revisarlos con Gabriel |
| CU-8 | Archivo misterioso para el ensayo del miércoles (para un compañero) | fuera del repo | pendiente |
| CU-9 | Simulacro de defensa: 15 preguntas sobre BFS, Dijkstra y el arnés; Gabriel responde por escrito | — | pendiente |
| CC-5 | Corregir solo las respuestas equivocadas del simulacro | — | pendiente |
| CC-6 | Integración final: merge de main, suite completa, benchmark completo una sola vez, gráficas, y cifras del reporte y las slides contra el CSV | — | pendiente |

## Calendario

- Lunes 30: CC-1, CC-2, CU-1 y CU-2 en la mañana; CC-3, CU-3 y CC-4 en la tarde.
- Martes 1: CU-4; CU-5 se decide a las 20:00.
- Miércoles 2: CU-6, CU-7, CU-8 (ensayo de la ronda sorpresa), CU-9 y CC-5.
- Jueves 3: CC-6 antes del pitch; después, solo correcciones. Entrega a las 23:59.

## Reglas de coordinación

1. Cada herramienta edita solo los archivos de sus filas. Si necesita uno ajeno, lo anota en Bloqueos y se detiene. `AI_LOG.md` lo escribe Claude Code con lo que Gabriel confirme; en este tablero, cada quien sus filas, salvo Claude Code al integrar, que actualiza el estado de cualquier fila.
2. `git add` con rutas explícitas; nunca `git add -A`, `git add .` ni `git commit -a`: el otro carril puede tener trabajo a medias. `CLAUDE.local.md` y `.cursor/` no se suben.
3. Antes de cada commit, `python -m unittest` completo en verde (incluye la guardia de `core/`). Si falla una prueba del otro carril, no se toca: va a Bloqueos.
4. Push y pull requests: solo Claude Code o Gabriel. Los commits de Cursor terminan con «(Cursor)». Cursor no publica nada en GitHub (comentarios, revisiones, merges) salvo pedido explícito de Gabriel.
5. Quien escribe no revisa. Lo de Claude Code lo revisa Cursor con un modelo que no sea Claude; lo de Cursor lo revisa Claude Code con `/code-review`. El revisor reporta, corrige el dueño, decide Gabriel.
6. `AI_LOG.md`: una fila por pieza, con herramienta y modelo; la última columna la llena Gabriel.
7. El arranque de `CLAUDE.md` (usuario, PRs, pruebas) se hace solo en la primera sesión del día: el tablero ya trae el estado.
8. Cursor solo desde el IDE con esta carpeta abierta: ni agentes en la nube ni el chat del proyecto de Cursor sobre el repositorio.
9. Si dos herramientas discrepan (criterio, cifras, archivos), las dos se detienen y Gabriel lo decide con Claude en claude.ai.
10. Cada fila se le da a una sola herramienta. Todo commit va con rutas: `git add <tus archivos>` y `git commit -m "…" -- <tus archivos>`.

## Ahorro de tokens

- Nunca abrir `data/CPdescarga.txt` (15.7 MB) ni pegar CSV completos: scripts y resúmenes.
- Una tarea por conversación: `/clear` en Claude Code entre tareas; chat nuevo en Cursor.
- Durante el desarrollo, `python -m benchmark.bench --quick`; la corrida completa, solo en CC-6.
- Revisar diffs, no archivos enteros: `git diff main...gabriel -- <archivo>`.
- Tab e Inline Edit de Cursor no cargan `CLAUDE.md`: la guardia atrapa dict, set, sorted y compañía en `core/`.
- Claude Code carga este tablero en cada sesión: mantenerlo corto y pasar lo terminado a una línea en Hechos.

## Hechos

- 29–30 nov (Claude Code): `explore_edges.py`; arnés `bench.py` (8 pruebas); grafo `graph.py` (23 pruebas); corrida completa del benchmark (30 nov). Nada de eso estaba en GitHub.
- 29 nov, 21:42: `origin/gabriel` (0a54f23) no era trabajo de Claude Code: lo subió un agente en la nube de Cursor (Grok), con criterio de solo oficina y un `HashTable.delete` en el archivo de Román. Gabriel lo detuvo.
- 30 nov: merge de las dos ramas (5c707ee), sin push. Quedan `history.py`, `charts.py` y `demo.py` (adaptados); salen `lru.py` y `scripts/count_offices.py`; `hash_table.py` como en main. Cifras del README, `docs/pitch/` y `docs/report/gabriel.md` recalculadas o marcadas pendientes. Suite: 179 pruebas en verde, con la guardia.

## Bloqueos

- Resuelto: `HashTable.delete(key)` en main (PR #5). `put` sigue agregando a la lista de la clave: el LRU reemplaza con `delete` y luego `put`.
- `engine.py`: en curso (Román, desde main); aún no está en main: afecta CU-7.
- Pendiente con Felipe: el reporte da 7 páginas con los recuadros de Román y Gabriel vacíos (máximo 6); el `CLAUDE.md` da ~1.5 por pilar. Hay que recortar antes de llenar CU-6.

## Bitácora

Formato: fecha · carril · qué se hizo / qué falta / qué debe saber Gabriel.

- 30 nov · CC-3 · Merge de origin/gabriel (Cursor) con la rama de Claude Code, resuelto según la decisión de Gabriel; 179 pruebas en verde. / Falta: push y PR, CU-1, enviar el mensaje a Román. La guardia entra al CI de todo el equipo: avisar a Román y Felipe. / `history.py` lo escribió el agente de Cursor: hay que poder explicarlo sin ayuda.
- 30 nov · CC-3 · CU-1 descartada (revisó 0a54f23: `choose_strategy`, `survey`, `Route`, `THEORY`, `linear_prefix` no existen aquí); nada corregido por ella. Arreglado el hueco real: `bfs_hops(start, None)` lanzaba TypeError, ahora `[]` con su prueba. / Falta: repetir CU-1 en el IDE; CU-2 lo hace Gabriel con Cursor. / Regla 8 endurecida: Cursor solo desde el IDE.
- 30 nov · CU-1 · Revisión en el IDE sobre fc55254 de `core/graph.py` y `benchmark/bench.py`; no edité código. BFS, Dijkstra, la arista mínima, el lazo, `n` no entero y el equilibrio con ahorro positivo están bien y con prueba. / Falta: Gabriel elige qué pasa a CC-3. / `bench.py:124` con `k<0` no iguala al trie; `bench.py:128` no termina si toda colonia queda de menos de 3 caracteres; `bench.py:264` truena si `query_s` es 0; `graph.py:326` mediana lexicográfica si el CP no trae 5 dígitos (el catálogo sí); `graph.py:125` `name_of` truena con índice inválido.
- 30 nov · CU-1 · Revisión en el IDE sobre fc55254 de `core/graph.py` y `benchmark/bench.py`; no edité código. BFS, Dijkstra, la arista mínima, el lazo, `n` no entero y el equilibrio con ahorro positivo están bien y con prueba. / Falta: Gabriel elige qué pasa a CC-3. / `bench.py:124` con `k<0` no iguala al trie; `bench.py:128` no termina si toda colonia queda de menos de 3 caracteres; `bench.py:264` truena si `query_s` es 0; `graph.py:326` mediana lexicográfica si el CP no trae 5 dígitos (el catálogo sí); `graph.py:125` `name_of` truena con índice inválido.
- 30 nov · CC-3 · De CU-1, 3 válidos corregidos con prueba: `print_summary` con `speedup` None imprime «—»; `make_prefixes` regresa [] si ninguna colonia llega a 3 caracteres y `run` omite autocompletar (mismos prefijos con SEED); `name_of` regresa None con índice inválido (antes -1 daba el último). Inválidos: `k<0` (siempre K = 10) y la mediana lexicográfica (`normalize_cp` rellena a 5). 184 pruebas en verde. / Falta: push al PR #4. / Saber explicar por qué la revisión de `make_prefixes` no cambia los prefijos.
- 30 nov · CC-4 · `/code-review` de `core/history.py`: sin violaciones de las reglas de `core/`. Importante: `process_all` (l. 162) saca la consulta antes de correrla y pierde `out` si `fn` lanza. Menores: `run` regresa el resultado y `undo`/`redo` un `QuerySnapshot`; la primera consulta no se puede deshacer; el historial no tiene tope; `_Queue` duplica `LinkedQueue`; `if self._current is not None` es código muerto en `undo`/`redo`. / Falta: Gabriel elige; CU corrige. / El formato de retorno de `undo` toca el contrato con el Engine (Román).
- 30 nov · CC-4 · Revisado f4ca03f (Cursor): `process_all` sigue con el lote si una consulta lanza (None en su lugar y `(consulta, mensaje)` en `errors`); `BatchQueue` usa `LinkedQueue`; docstring de la primera consulta; fuera el código muerto. 185 pruebas en verde. CU-1 cerrado. / Falta: el 2 con Román; el 4 a límites. / `_Stack` sigue duplicando el de `core/bst.py` (no es de Gabriel: se queda); un `None` en `process_all` puede ser error o resultado vacío: se distingue con `errors`.
- 30 nov · CC-3 · Felipe unió el PR #4 con 29e690b; f4ca03f y e58e211 quedaron fuera. Merge de origin/main en gabriel (a2d6ba7, sin conflictos: trae `delete` y el fuzzy); 207 pruebas en verde con la guardia. / Falta: PR nuevo gabriel → main con revisión de Felipe. / Hallazgo 2 de CC-4 cerrado; el LRU arranca.
- 30 nov · CU-5 · Claude Code recuperó `core/lru.py` y `tests/test_lru.py` de 0a54f23 en staging, sin commit; quedó reemplazado por el commit de Cursor (53821ca), que ya trae `benchmark/lru_bench.py`. / Falta: la revisión de Claude Code. / La fila era de Cursor: de ahí la regla 10.
- 30 nov · CU-5 · Adaptado el LRU de 0a54f23: reemplazar es `delete` (copia de los valores, o None) y luego `put`. `lru_bench.run(sizes, repeats, records, source, log)` regresa filas FIELDS: tasa por capacidad 10, 100 y 1_000, corriente sesgada (2 % con piso, p = 0.8, SEED 26) y uniforme. 220 pruebas en verde. / Falta: revisión de Claude Code y conectarlo en `bench.py` (no lo toqué). / `sizes` es el tamaño del catálogo, como en Felipe; la capacidad va en `structure` (`lru_10`, `lru_100`, `lru_1000`) y `n` es cuántos registros. El 2 % es `n * 2 // 100`, mínimo 1.
- 30 nov · CU-4 · `slope(points)` es la pendiente de mínimos cuadrados de log10(valor) contra log10(n); None con menos de dos puntos o algún valor ≤ 0. Teóricas de query_s: exact_search/hash 0, exact_search/avl 0.1, exact_search/linear 1, autocomplete/trie 0, autocomplete/linear 1, fuzzy_d1/linear y fuzzy_d2/linear 1; el resto «teórica —». La leyenda dice «pendiente X (teórica Y)» y las series salen del CSV. 225 pruebas en verde; la de PNG se salta sin matplotlib y pasó donde sí está. / Falta: revisión de Claude Code; las PNG del reporte salen en CC-6. / El 0.1 del AVL es log n entre 1,000 y 159,527, no una recta de pendiente 0. Autocompletar lineal es peor caso: corta al juntar k, así que la medida puede quedar bajo 1.
- 30 nov · CU-2 · Comentario en el #7 (sin aprobar: 100 prefijos, quitar build/avl, declarar el fuzzy de 1 corrida; plazo martes 20:00) y aprobación del #3 (7 páginas, filas †; conflictos de AI_LOG.md los resuelve Felipe). / Falta: aprobar el #7 cuando Román suba. / La congelación sigue el miércoles a las 12:00.
- 30 nov · CU-5 · `/code-review` de 53821ca: (a) el 2 % sale de los CP distintos y «cualquier CP» es uniforme sobre ellos; (b) catálogo completo: sesgada 1.0 %, 9.8 %, 69.5 % y uniforme 0.03 %, 0.3 %, 2.9 %, igual que la simulación; (e) actualizar deja un nodo y una entrada. Hallazgos para Cursor: capacidad (`lru.py:32`) contra la decisión del `ValueError`; `_evict` (`lru.py:92-96`) deja `_size` desfasado si `delete` regresa None; arranque en frío sin declarar; `--repeats` repite la misma corriente; con `--quick` y en la prueba, la capacidad 1,000 supera los CP distintos. / Falta: correcciones de Cursor; CSV del LRU con la integración en `bench.py`. / Docstring de Dijkstra en O((V + E) log V).
- 30 nov · CU-5 · Corregidos los seis hallazgos: `ValueError` si la capacidad no es un entero ≥ 0 (el 0 se queda); `_evict` baja `_size` aunque `delete` regrese None; el docstring declara el arranque en frío; fuera `repeats`; se omiten capacidades ≥ CP distintos; `make_queries` llama a `popular_cps` y el log usa 4 decimales. 230 pruebas en verde, una se salta sin matplotlib. / Falta: conectarlo a `bench.py` para el CSV, y la revisión de Claude Code. / Un `None` guardado sigue contando como acierto. `set()` en `distinct_cps` se quedó: `bench.py` también lo usa para armar resultados.
- 30 nov · CU-5 · Verificado a898c83: los seis hallazgos resueltos; con prueba la capacidad, `_evict`, la omisión de capacidades, `popular_cps` y los 4 decimales. El arranque en frío es docstring (`lru_bench.py:13-16`) y `repeats` no tiene prueba propia (las pruebas ya no lo pasan): se aceptan así. Catálogo completo (31,860 CP, 637 populares), antes → ahora: sesgada 1.03 → 0.84 %, 9.81 → 9.40 %, 69.51 → 70.69 %; uniforme igual (0.02, 0.26, 2.86 %). El grupo popular es el mismo; cambia la corriente porque el `shuffle` ya no consume el generador de las consultas. / Falta: nada de Cursor en el LRU. / Las cifras de las slides salen de CC-6, no de estas.
- 30 nov · CU-4 · `/code-review` de ef6ca6d. Para Cursor: (1) `charts.py:122` `groups` junta en una serie las filas de dos arneses con el mismo (case, structure): en la transición al #7, autocomplete/linear de `bench.py` y de Román; (2) `charts.py:91` `slope` con todos los n iguales da números arbitrarios (`slope([(2,1),(2,2),(2,3)])` = 0.5), no None: falta tolerancia o revisar n distintos; (3) `charts.py:207` los puntos estimados del BST (felipe_bench, estimated = 1) entran a la pendiente «medida» sin marca; (4) `charts.py:240` la barra de equilibrio toma el último punto aunque sea estimado o no sea el catálogo completo, y la etiqueta dice «catálogo completo»; (5) `charts.py:186` el pie dice «mejor de 5 repeticiones» aunque se corra con `--quick`. Menores: color por orden de serie (linear cambia de color entre paneles, l. 211); títulos crudos del CSV (l. 205); `series` (l. 113) ya no se usa. / Falta: Gabriel elige; Cursor corrige. / Que hash y trie salgan «teórica —» con los nombres de `bench.py` (exact/HashTable) es lo esperado hasta el #7: no se reporta.
- 30 nov · CC (integración) · El LRU entra a `bench.csv`: `run_all(..., with_lru=True)` agrega las filas de `lru_bench.run` (mismos registros y tamaños, sin repeats) y `--no-lru` lo apaga; `break_even` no las toca (sin línea base). Prueba en `tests/test_bench.py` con datos sintéticos: filas iguales a `lru_bench.run`, con los FIELDS, y las mediciones del arnés iguales con y sin LRU. 231 pruebas en verde, una se salta sin matplotlib. Comprobado el paso de `set` y `dict` (Decisiones). / Falta: CI en 3.10 y 3.12 del #8. / `charts.py` no grafica `hit_rate`: la gráfica del LRU, si se quiere, es de Cursor.
