# Yucatán Data Labs

Motor de consultas sobre el catálogo de códigos postales de SEPOMEX (`CPdescarga.txt`), hecho con estructuras de datos propias. Proyecto final de Data Structures.

| Pilar | Dueño | Archivos |
| --- | --- | --- |
| Búsqueda exacta y por texto | Román | `core/record.py`, `dynamic_array.py`, `hash_table.py`, `trie.py`, `engine.py` |
| Orden, rangos y ranking | Felipe | `core/heap.py`, `bst.py`, `avl.py`, `sorts.py`, `top_k.py` |
| Relaciones, historial y medición | Gabriel | `core/graph.py`, `history.py`, `lru.py`, `benchmark/` |

## Requisitos

- Python 3.10 o más reciente.
- `matplotlib`, solo para las gráficas del benchmark.
- El catálogo `data/CPdescarga.txt` ya viene en el repositorio (ver `data/README.md`).

## Correr las pruebas

Desde la raíz del repositorio:

```
python -m unittest
```

`main` siempre debe correr y pasar todas las pruebas.

## Cómo trabajamos

1. Cada quien trabaja en su rama (`roman`, `felipe`, `gabriel`), nunca directo en `main`.
2. Antes de abrir un pull request: `python -m unittest` pasa en tu rama.
3. Pull request a `main`; otro compañero lo revisa antes de unirlo.

Reglas para las estructuras:

- Prohibido dentro de ellas: `dict`, `set`, `heapq`, `bisect`, `sorted()`, `queue`, `deque`. Solo se permiten como línea base en el benchmark y en las pruebas.
- Una operación sobre una estructura vacía o un dato inexistente regresa `None` o `[]`, nunca truena.
- Semilla fija `SEED = 26` en pruebas y benchmark.

## Pilar de Felipe: orden, rangos y ranking

| Archivo | Qué tiene | Complejidad |
| --- | --- | --- |
| `core/heap.py` | `MinHeap`: `push(priority, value)`, `pop()`, `peek()`, `size()`, `heapify` | push/pop O(log n), heapify O(n) |
| `core/bst.py` | `BinarySearchTree`: `insert(cp, record)`, `search`, `range_query(low, high)`, `height()` | O(h); h = n con CP ordenados |
| `core/avl.py` | `AVLTree`: misma interfaz que el BST, con las 4 rotaciones | O(log n) |
| `core/sorts.py` | `insertion_sort`, `merge_sort`, `heap_sort` con `compare(a, b)`; `compare_municipality_neighborhood`, `compare_by` | O(n²), O(n log n), O(n log n) |
| `core/top_k.py` | `top_k` con min-heap de tamaño K, `top_k_by_sorting` (línea base), `top_municipalities` | O(n log K) vs O(n log n) |

Pruebas: `tests/test_heap.py`, `test_bst.py`, `test_avl.py`, `test_sorts.py`, `test_top_k.py`.

## Pilar de Gabriel: grafo, historial y benchmark

La clave de cada nodo es `municipio, estado`: en el catálogo hay 2,337 nombres para 2,478 municipios (Benito Juárez no es uno solo). La búsqueda no distingue acentos ni mayúsculas (`normalize`).

Qué es una arista, medido sobre `CPdescarga.txt` con `python -m benchmark.explore_edges`:

- Dos municipios se unen si comparten **oficina postal (`c_oficina`) o el prefijo de 3 dígitos del CP**.
- Solo con la oficina (559 de 1,199 oficinas atienden a más de un municipio) el grafo queda en 724 componentes y Mérida no llega ni a Progreso. Con oficina o prefijo: 2,478 nodos, **14,241 aristas, 28 municipios aislados, 177 componentes**, y los 106 municipios de Yucatán en una sola.
- Peso = |CP mediano de un municipio − CP mediano del otro| (mediana baja de los CP distintos). Es una distancia entre códigos postales, no kilómetros, y entre estados no sirve: las dos primeras cifras del CP dependen del estado (Jonuta–Palizada pesa 62,577).

| Archivo | Qué tiene | Complejidad |
| --- | --- | --- |
| `core/graph.py` | `add_edge`, `bfs_hops(start, n)`, `shortest_path(start, end)`, `build_municipality_graph(records)` | BFS O(V+E); Dijkstra O((V+E) log E) con el `MinHeap` |
| `core/history.py` | `QueryHistory.run/undo/redo`, `BatchQueue.enqueue/process_all` | O(1) por operación de pila o cola; el lote es O(m) más el costo de cada consulta |
| `benchmark/bench.py` | hash y trie contra fuerza bruta, más el `run()` de Felipe; punto de equilibrio | — |
| `benchmark/charts.py` | gráficas log-log de la slide 7 (requiere matplotlib) | — |
| `benchmark/demo.py` | las consultas de los 3 minutos | — |

```
python -m benchmark.explore_edges
python -m benchmark.bench --quick
python -m benchmark.bench
python -m benchmark.charts
python -m benchmark.demo
```

`bfs_hops` regresa `[(municipio, saltos)]` en orden BFS, con el origen primero en 0 saltos, o `[]` si el municipio no existe. `shortest_path` regresa `(distancia, [municipios])` o `None` si no hay camino o un municipio no existe; de un nodo a sí mismo, `(0, [nodo])`. `undo` y `redo` con la pila vacía regresan `None`; `process_all` de un lote vacío regresa `[]`.

Pruebas: `tests/test_graph.py`, `test_history.py`, `test_bench.py`.

## AI log

Ver `AI_LOG.md`. Cada quien anota dónde y cómo usó IA mientras trabaja.
