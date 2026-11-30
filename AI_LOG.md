# AI log

Cada quien anota aquí dónde y cómo usó IA, mientras trabaja (no al final).

| Fecha | Quién | Herramienta | Para qué | Qué se revisó o cambió a mano |
| --- | --- | --- | --- | --- |
| 2026-11-29 | Felipe | Claude (Claude Code) | Escribir `core/heap.py`, `bst.py`, `avl.py`, `sorts.py`, `top_k.py` y sus pruebas | Pendiente: comparar con las Activities 12 y 25 |
| 2026-11-30 | Felipe | Claude (Claude Code) | Escribir `benchmark/felipe_bench.py`, `felipe_charts.py`, `data_source.py` y `tests/test_felipe_bench.py` | Pendiente: correrlo con el archivo real |
| 2026-11-29 | Gabriel | Cursor (Grok) | `core/graph.py`, `history.py`, `lru.py`, `benchmark/bench.py`, `charts.py`, `demo.py` y sus pruebas, a partir del plan de `docs/plan/gabriel.md` y de las firmas ya subidas (HashTable, DynamicArray, MinHeap) | Gabriel tiene que poder explicar el grafo, el Dijkstra y el punto de equilibrio sin la herramienta. La decisión de arista (oficina, no prefijo) salió de contar el archivo: 559 oficinas compartidas. `HashTable.delete` se añadió porque el LRU no puede desalojar si la tabla solo agrega. |
