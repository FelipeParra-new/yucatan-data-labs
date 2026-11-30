# AI log

Cada quien anota aquí dónde y cómo usó IA, mientras trabaja (no al final).

| Fecha | Quién | Herramienta | Para qué | Qué se revisó o cambió a mano |
| --- | --- | --- | --- | --- |
| 2026-11-29 | Felipe | Claude (Claude Code) | Escribir `core/heap.py`, `bst.py`, `avl.py`, `sorts.py`, `top_k.py` y sus pruebas | Pendiente: comparar con las Activities 12 y 25 |
| 2026-11-30 | Felipe | Claude (Claude Code) | Escribir `benchmark/felipe_bench.py`, `felipe_charts.py`, `data_source.py` y `tests/test_felipe_bench.py` | Pendiente: correrlo con el archivo real |
| 2026-11-29 | Gabriel | Claude (claude.ai y Claude Code) | Escribir `benchmark/explore_edges.py`, que cuenta oficinas y prefijos compartidos y la conectividad que dejan, para decidir qué es una arista | Números verificados con un segundo método (csv + BFS en lugar de `load_records` + unión-búsqueda) y vueltos a correr en Claude Code: coinciden. La decisión del criterio la tomó Gabriel |
| 2026-11-30 | Gabriel | Claude (Claude Code) | Escribir `benchmark/bench.py`, `core/graph.py` y sus pruebas | Valores del grafo comparados con `explore_edges.py` y su verificación; cifras de la corrida completa |
