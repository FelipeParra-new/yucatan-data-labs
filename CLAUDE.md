# Yucatán Data Labs: instrucciones para Claude Code

Proyecto final de Data Structures. Equipo de tres: **Román**, **Felipe** y **Gabriel**.
Motor de consultas sobre el catálogo de códigos postales de SEPOMEX (`data/CPdescarga.txt`),
hecho con estructuras de datos propias. Cada quien es dueño de un pilar completo y lo
defiende solo en la defensa individual, así que **tiene que entender cada línea de su pilar**.

## Al empezar una sesión

1. **Identifica con quién hablas.** Corre `gh api user --jq .login` (o `git config user.name`):

   | Usuario de GitHub | Persona | Su plan |
   | --- | --- | --- |
   | `romansosa` | Román | [docs/plan/roman.md](docs/plan/roman.md) |
   | `FelipeParra-new` | Felipe | [docs/plan/felipe.md](docs/plan/felipe.md) |
   | `G4B0R0J45` | Gabriel | [docs/plan/gabriel.md](docs/plan/gabriel.md) |

   Si no coincide con nadie, pregúntale quién es. Lee su plan completo.
2. **Revisa el estado real**, no te fíes de las palomitas del plan:
   - `git fetch` y `git log --oneline --all -15`
   - `gh pr list --state all` (pull requests abiertos y unidos)
   - qué archivos de `core/` ya existen en `main` y en su rama
   - `python -m unittest` en su rama
3. **Si es su primera vez** (no tiene rama propia), guíalo por "Primera vez" abajo.
4. **Dile qué sigue**: la siguiente tarea sin hacer de su plan, en orden, y si algo lo
   bloquea (una pieza de otro compañero que aún no está en `main`), dilo y propón qué
   adelantar mientras tanto. Si hay un pull request de otro compañero esperando
   revisión, recuérdaselo.

## Primera vez

1. `data/CPdescarga.txt` ya viene en el repositorio: no hay que descargarlo. Lee `data/README.md` (ojo con los municipios de nombre repetido).
2. Crear su rama desde `main`: `git checkout -b roman` o `git checkout -b gabriel`.
3. Revisar el pull request #1 de Felipe (heap, BST, AVL, sorts, Top-K): leerlo,
   comentar dudas y unirlo a `main` si `python -m unittest` pasa. Gabriel lo necesita
   para su Dijkstra (usa el `MinHeap`).
4. Agregar su fila al [AI_LOG.md](AI_LOG.md) cuando empiece a usar Claude.

## Cómo trabajar con ellos

- **Explica mientras escribes.** Después de cada pieza, explica en pocas líneas cómo
  funciona y su complejidad, para que pueda defenderla. Si te pide que lo hagas todo,
  hazlo, pero termina con un resumen de lo que tiene que saber explicar.
- **Solo toca los archivos de su pilar** (tabla de contratos). Si necesita algo de otro
  compañero que no existe, no lo escribas tú: dile qué pedirle, o crea un sustituto
  mínimo *dentro de sus tests* (por ejemplo, un `FakeRecord`).
- **Cada pieza termina con sus pruebas** en `tests/test_<pieza>.py` y con
  `python -m unittest` pasando completo.
- Commits en su rama, push y pull request a `main`. Nunca push directo a `main`.
  El check **Tests** de GitHub Actions corre las pruebas en cada PR; no se une nada en rojo.
- Recuérdale anotar en `AI_LOG.md` qué hizo con IA, al terminar cada pieza.
- Idioma: español con ellos; código, nombres de clases y funciones en inglés.

## Reglas del enunciado (obligatorias)

- **Prohibido dentro de las estructuras** (`core/`): `dict`, `set`, `heapq`, `bisect`,
  `sorted()`, `list.sort()`, `queue`, `deque`. Solo se permiten en `tests/` y como línea
  base en `benchmark/`. Para medir, probar y graficar: `time`, `tracemalloc`, `random`,
  `unittest`, `matplotlib`.
- Arreglos de respaldo: `[None] * capacidad` de tamaño fijo, copiando a mano al crecer
  (pendiente confirmar con la maestra si se vale; si dice que no, se cambia por el
  `DynamicArray`).
- Una operación sobre una estructura vacía o un dato inexistente regresa `None` o `[]`;
  nunca truena.
- Recorridos de árboles **iterativos** (con pila propia), no recursivos: con los CP
  ordenados el BST tiene altura ≈ n y la recursión de Python truena.
- Semilla fija `SEED = 26` en pruebas y benchmark.
- Comparadores multi-clave: `compare(a, b)` que regresa -1, 0 o 1.

## Contratos entre pilares

Estas firmas ya están acordadas; los demás programan contra ellas. Si alguien necesita
cambiar una, se avisa a los tres antes.

| Pieza | Archivo | Dueño | Qué expone | Lo usan |
| --- | --- | --- | --- | --- |
| `Record` | `core/record.py` | Román | atributos `cp`, `neighborhood`, `settlement_type`, `municipality`, `state`, `city`, `zone`, `office` (c_oficina) | todos |
| `load_records(path, limit)` | `core/record.py` | Román | `DynamicArray` con los primeros `limit` registros (`None` = todos); latin-1, separado por `\|`, salta aviso legal y encabezado | todos |
| `DynamicArray` | `core/dynamic_array.py` | Román | `append`, `get(i)`, `size()`, **`__len__` y `__getitem__`** (los sorts y `heapify` leen con `len(data)` y `data[i]`) | todos |
| `HashTable` | `core/hash_table.py` | Román | `put(key, value)`, `get(key)` → lista o `[]`, **`items()`** para recorrer los pares (Top-K arma sus conteos con eso) | Engine, Top-K, grafo, LRU |
| `Trie` | `core/trie.py` | Román | `insert(name, record)`, `autocomplete(prefix, k)` | Engine, fuzzy |
| `Engine` | `engine.py` | Román | `search_cp`, `range_cp`, `autocomplete`, `top_k`, `reachable`, `route` | demo, historial, benchmark |
| `MinHeap` ✅ | `core/heap.py` | Felipe | `push(priority, value)`, `pop()` y `peek()` → `(priority, value)` o `None`, `size()`, `MinHeap.heapify(...)`, `compare` opcional | heap sort, Top-K, Dijkstra |
| `BinarySearchTree` ✅ | `core/bst.py` | Felipe | `insert(cp, record)`, `search(cp)`, `range_query(low, high)`, `height()`, `comparisons` | Engine, benchmark |
| `AVLTree` ✅ | `core/avl.py` | Felipe | misma interfaz que el BST | Engine, benchmark |
| sorts ✅ | `core/sorts.py` | Felipe | `insertion_sort`, `merge_sort`, `heap_sort(data, compare)` → lista nueva; `compare_municipality_neighborhood`, `compare_by` | Engine, benchmark |
| Top-K ✅ | `core/top_k.py` | Felipe | `top_k(items, k, compare)`, `top_k_by_sorting`, `top_municipalities(counts, k)` con pares `(count, municipality)` | Engine, benchmark |
| `Graph` | `core/graph.py` | Gabriel | `add_edge`, `bfs_hops(start, n)` → `[]` si no existe, `shortest_path(start, end)` → `None` si no hay camino | Engine |
| `QueryHistory`, `BatchQueue` | `core/history.py` | Gabriel | `run`, `undo`, `redo`, `enqueue`, `process_all` | Engine, demo |
| `LRUCache` (opcional) | `core/lru.py` | Gabriel | caché delante del Engine | Engine |
| benchmark | `benchmark/bench.py`, `charts.py` | Gabriel | arnés de medición, CSV y gráficas log-log | reporte, pitch |

✅ = ya escrito y probado (pull request #1). **CP siempre como texto de 5 dígitos**
(`"06700"`), nunca `int`, para no perder el cero a la izquierda.

## Entregables y quién coordina

| Entregable | Coordina | Cada quien aporta |
| --- | --- | --- |
| Repositorio, README, AI log | Román | su sección del README y sus filas del AI log |
| Reporte técnico (máx. 6 págs., AI log como apéndice), en `report/reporte.tex` | Felipe | ~1.5 páginas de su pilar y sus filas de la tabla de complejidad; Gabriel las gráficas. Cada quien llena sus recuadros `\porescribir{Su nombre}` (ver [report/README.md](report/README.md)); solo se tocan los propios |
| Pitch (máx. 8 slides) | Gabriel | sus slides |
| Demo en vivo (3 min) | Gabriel (guion) | cada quien corre la consulta de su pilar |
| Defensa individual (3 min) | cada quien | su pilar, y haber leído el código de los otros dos (el enunciado dice "a module chosen": puede tocar cualquier módulo) |

Slides: 1–3 Román (problema, arquitectura, búsqueda) · 4–5 Felipe (BST vs AVL; sorts y
Top-K) · 6–7 Gabriel (grafo e historial; benchmark y punto de equilibrio) · 8 Felipe
(límites y siguiente versión).

Esqueleto del reporte: decisiones de diseño (1) · tabla de complejidad (0.5) · gráficas
del benchmark (2) · boosters (1) · ronda sorpresa (0.5) · límites y mejoras (1).

## Boosters (niveles)

1. **Cumple:** los 4 módulos + benchmark + AVL (Felipe, ya hecho).
2. **Recomendado:** + búsqueda fuzzy podada con el trie (Román).
3. **Ambicioso:** + caché LRU delante del Engine con tasa de aciertos (Gabriel).
4. **Extra:** + índice en disco con `seek` (quien termine primero).

## Ronda sorpresa (20 minutos en clase)

| Cambio | Responde |
| --- | --- |
| Valores sucios (CP "6700", espacios, acentos, campos vacíos) | Román |
| Duplicados | Román + Felipe |
| Archivo mucho más grande | Felipe + Gabriel |
| Nuevo tipo de consulta (por ciudad, estado, tipo de asentamiento) | Román |
| Municipio o arista inexistente en el grafo | Gabriel |

Protocolo: 0–5 min leer y decidir qué se rompe · 5–15 el responsable cambia el código,
otro escribe el test, el tercero prepara la medición · 15–20 correr tests y benchmark y
escribir tres líneas de qué pasó.

## Calendario

**Fecha límite: 3 de diciembre de 2026, 23:59.** Ese día se entrega todo (repositorio,
reporte, AI log) y ese mismo día es el pitch, con la ronda sorpresa y la defensa
individual. No hay semanas: los planes de `docs/plan/` están en orden de prioridad y se
hacen en ese orden. El equipo decidió mantener el alcance completo del reparto (incluidos
los boosters); no propongas recortarlo, pero sí avisa si algo bloquea a otro compañero.

Lo primero, porque bloquea a los demás: `Record`, `load_records`, `DynamicArray` y
`HashTable` de Román en `main` (el `MinHeap` de Felipe ya está en el PR #1). Sin eso
Gabriel no puede hacer el grafo ni conectar el benchmark.

Antes de la entrega, los tres revisan juntos que `main` corre y que `python -m unittest`
pasa completo.

Pitch: 5 min de presentación (máx. 8 slides, hablan los tres) + 3 min de demo en vivo +
4 min de preguntas.
