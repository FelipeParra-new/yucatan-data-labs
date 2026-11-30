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
- El archivo `CPdescarga.txt` en `data/` (no se sube al repositorio; ver `data/README.md`).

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

## AI log

Ver `AI_LOG.md`. Cada quien anota dónde y cómo usó IA mientras trabaja.
