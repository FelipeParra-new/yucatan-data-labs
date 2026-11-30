# Plan de Felipe: orden, rangos y ranking

Felipe se encarga de todo lo que ordena o compara por orden: el BST de rangos, el AVL,
los tres sorts y el heap. Fecha límite de todo: 3 de diciembre, 23:59 (también es el pitch). Carga estimada: ~15 puntos.

Rama: `felipe`. Archivos: `core/heap.py`, `core/bst.py`, `core/avl.py`, `core/sorts.py`,
`core/top_k.py` y sus tests.

## Código (hecho, en el pull request #1)

- [x] `MinHeap` (`core/heap.py`): `push`, `pop`, `peek`, `size`, `heapify` O(n), `compare` opcional.
- [x] `BinarySearchTree` (`core/bst.py`): iterativo, `range_query` con pila propia y poda,
      contador `comparisons`.
- [x] Booster `AVLTree` (`core/avl.py`): las 4 rotaciones, contadores por tipo.
- [x] `insertion_sort`, `merge_sort`, `heap_sort` con `compare` (`core/sorts.py`);
      `compare_municipality_neighborhood` y `compare_by`.
- [x] Top-K con min-heap de tamaño K (`core/top_k.py`) y línea base `top_k_by_sorting`.
- [x] 82 pruebas.
- [ ] Comparar el código con sus versiones de las Activities 12 y 25 para poder defenderlo.

## Pendiente

- [ ] Que Román o Gabriel revisen y unan el PR #1.
- [ ] Cuando Román suba `Record`, `DynamicArray` y `HashTable`: probar los sorts y
      `compare_municipality_neighborhood` con registros reales, y armar los conteos del
      Top-K con `HashTable.items()`.
- [x] **Su parte del benchmark**: `benchmark/felipe_bench.py` (rangos BST/AVL vs filtro
      lineal, sorts en orden del archivo y revueltos, Top-K) y `benchmark/felipe_charts.py`
      (gráficas de las slides 4 y 5). Escribe `benchmark/results/felipe.csv` en formato
      largo; `run()` se puede llamar desde el arnés de Gabriel.
- [ ] Volver a correrlo con `data/CPdescarga.txt` real (hoy usa datos sintéticos con la
      misma forma) y, cuando exista `core/record.py`, borrar `benchmark/data_source.py`.
- [ ] Pasarle a Gabriel el CSV y las gráficas cuando su arnés esté listo.
- [ ] **Coordina el reporte técnico** (máx. 6 págs.): escribe ~1.5 págs. de su pilar, une
      las secciones de Román y Gabriel, arma la tabla de complejidad y cuida el límite.
  - Incluir: merge sort es estable y heap sort no, y qué cambia al ordenar por dos claves
    (hay un test que lo demuestra en `tests/test_sorts.py`).
- [ ] Slides 4 (BST vs AVL con datos ordenados), 5 (tres sorts, multi-clave y Top-K) y
      8 (límites, siguiente versión y qué piden al panel) → a Gabriel.
- [ ] Defensa individual: rotaciones AVL o heap.
- [ ] Ensayo de ronda sorpresa: preparar un archivo "misterioso" para un compañero.

## Ronda sorpresa: le toca

Duplicados (con Román) y archivo mucho más grande (con Gabriel): AVL por defecto y límite
para lo cuadrático.
