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

La clave de cada nodo es `municipio, estado`. En el catálogo hay 2,337 nombres para 2,478 municipios (Benito Juárez no es uno solo).

Qué es una arista, medido sobre `CPdescarga.txt` (159,527 filas):

- 1,199 oficinas; **559** atienden a más de un municipio.
- Eso cubre 2,102 municipios. El plan B (prefijo de 3 dígitos) no hizo falta: el umbral para cambiar de plan es 30 oficinas compartidas (`MIN_SHARED_OFFICES`).
- Peso = diferencia absoluta entre los CP medianos. Es un supuesto de zona de reparto, no kilómetros. La mediana es el elemento en la posición `(n - 1) // 2` para que el peso quede entero.
- El grafo construido queda en **2,478 nodos, 9,082 aristas y 376 municipios aislados**.

| Archivo | Qué tiene | Complejidad |
| --- | --- | --- |
| `core/graph.py` | `add_edge`, `bfs_hops(start, n)`, `shortest_path(start, end)`, `build_from_records` | BFS O(V+E); Dijkstra O((V+E) log V) con el `MinHeap` |
| `core/history.py` | `QueryHistory.run/undo/redo`, `BatchQueue.enqueue/process_all` | O(1) por operación de pila; el lote es O(m) más el costo de cada consulta |
| `core/lru.py` | caché LRU (lista doble + `HashTable`). `HashTable.delete` se agregó para poder desalojar | get/put O(1) esperado |
| `benchmark/bench.py` | hash, trie, AVL, Top-K, grafo y LRU contra fuerza bruta; punto de equilibrio | — |
| `benchmark/charts.py` | gráficas log-log de la slide 7 | — |
| `benchmark/demo.py` | las consultas de los 3 minutos | — |

```
python scripts/count_offices.py
python -m benchmark.bench --quick
python -m benchmark.bench
python -m benchmark.charts
python -m benchmark.demo
```

`bfs_hops` regresa `[]` si el municipio no existe. `shortest_path` regresa `None` si no hay camino, y una `Route(nodes, distance)` si sí hay. De un nodo a sí mismo la distancia es 0. `undo` con la pila vacía y `process_all` de un lote vacío no truenan.

Pruebas: `tests/test_graph.py`, `test_history.py`, `test_lru.py`, `test_bench.py`.

El punto de equilibrio (consultas para pagar la construcción del índice) y las gráficas están en `docs/report/gabriel.md`. Las 8 slides y el guion están en `docs/pitch/`.

## AI log

Ver `AI_LOG.md`. Cada quien anota dónde y cómo usó IA mientras trabaja.
