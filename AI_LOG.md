# AI log

Cada quien anota aquí dónde y cómo usó IA, mientras trabaja (no al final).

| Fecha | Quién | Herramienta | Para qué | Qué se revisó o cambió a mano |
| --- | --- | --- | --- | --- |
| 2026-11-29 | Felipe | Claude (Claude Code) | Escribir `core/heap.py`, `bst.py`, `avl.py`, `sorts.py`, `top_k.py` y sus pruebas | Pendiente: comparar con las Activities 12 y 25 |
| 2026-11-30 | Felipe | Claude (Claude Code) | Escribir `benchmark/felipe_bench.py`, `felipe_charts.py`, `data_source.py` y `tests/test_felipe_bench.py` | Pendiente: correrlo con el archivo real |
| 2026-11-29 | Gabriel | Claude (claude.ai y Claude Code, Opus 5.5) | Escribir `benchmark/explore_edges.py`, que cuenta oficinas y prefijos compartidos y la conectividad que dejan, para decidir qué es una arista | Números verificados con un segundo método (csv + BFS en lugar de `load_records` + unión-búsqueda) y vueltos a correr en Claude Code: coinciden. La decisión del criterio la tomó Gabriel |
| 2026-11-29 | Gabriel | Cursor (Grok), agente en la nube | `core/graph.py`, `history.py`, `lru.py`, `benchmark/bench.py`, `charts.py`, `demo.py` y sus pruebas, a partir del plan de `docs/plan/gabriel.md` y de las firmas ya subidas (HashTable, DynamicArray, MinHeap) | Gabriel tiene que poder explicar el grafo, el Dijkstra y el punto de equilibrio sin la herramienta. La decisión de arista (oficina, no prefijo) salió de contar el archivo: 559 oficinas compartidas. `HashTable.delete` se añadió porque el LRU no puede desalojar si la tabla solo agrega. **Corrección (30 nov):** el criterio de solo oficina se descartó (oficina o prefijo, ver `explore_edges.py`); de este trabajo quedaron `history.py` y sus pruebas, y `charts.py` y `demo.py` adaptados; `graph.py`, `bench.py` y sus pruebas se reemplazaron; `lru.py` salió de la rama y `HashTable.delete` se retiró: se le pidió a Román |
| 2026-11-30 | Gabriel | Claude (Claude Code, Opus 5.5) | Escribir `benchmark/bench.py`, `core/graph.py` y sus pruebas | Valores del grafo comparados con `explore_edges.py` y su verificación; cifras de la corrida completa |
| 2026-11-30 | Gabriel | Claude (Claude Code, Opus 5.5) | Unir la rama de Cursor con la de Claude Code: resolver conflictos, adaptar `charts.py` y `demo.py` al grafo y a `bench.csv`, y recalcular las cifras de `README.md`, `docs/pitch/` y `docs/report/gabriel.md` | Pendiente: Gabriel |
