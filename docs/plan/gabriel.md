# Plan de Gabriel: grafo, historial y benchmark

Gabriel modela el grafo, hace el historial y monta el benchmark, que es "el corazón" del
proyecto. **Empieza por el arnés de medición**, porque Román y Felipe le conectan sus
consultas. Fecha límite de todo: 3 de diciembre, 23:59 (también es el pitch). Carga estimada: ~14 puntos (~17 con el LRU).

Rama: `gabriel`. Archivos: `core/graph.py`, `core/history.py`, `core/lru.py`,
`benchmark/bench.py`, `benchmark/charts.py`, `tests/test_graph.py`, `test_history.py`,
`test_lru.py`.

Reutiliza: Activity 16 (grafo), `graph_routes_dijkstra.py` (Dijkstra y sus tests),
Activity 6 (cola), Activity 7 (pila de historial), `sorting_benchmark.py` y Activity 25
(medición, CSV y gráfica).

**Ojo:** `graph_routes_dijkstra.py` usa `heapq` y `dict`, y la Activity 16 guarda el grafo
en un `dict`. Hay que cambiarlos por el `MinHeap` de Felipe y la `HashTable` de Román.

## Prioridad 1: ya

- [ ] **Definir qué es una arista, con datos reales.**
  - Propuesta: nodos = municipios; arista entre dos municipios si comparten oficina postal
    (`office`, c_oficina), porque la misma oficina reparte en ambos.
  - Peso = diferencia entre el CP mediano de cada municipio (los CP cercanos suelen ser de
    la misma zona de reparto). Se declara como supuesto en el reporte.
  - **Validar antes de construir:** contar cuántas oficinas atienden a más de un
    municipio. Si son muy pocas, plan B: arista si comparten el prefijo de 3 dígitos del
    CP, con el mismo peso. (Para este conteo exploratorio se vale un script aparte con
    `dict`; no va en `core/`.)
- [ ] **Arnés del benchmark** en `benchmark/bench.py`, listo para que los otros conecten:
  - `time.perf_counter`, memoria con `tracemalloc`.
  - n = 1,000 / 10,000 / 50,000 / todos; 5 repeticiones; mismas consultas aleatorias con
    `SEED = 26`.
  - Guarda CSV en `benchmark/results/` (ignorado por git) y gráficas log-log en
    `benchmark/charts.py`, como `sorting_benchmark.py`.
  - Mide **por separado la construcción de cada índice y la consulta**.

## Prioridad 2

- [ ] **`Graph` sin `dict`** en `core/graph.py`.
  - Cada municipio recibe un índice con la `HashTable` de Román.
  - Lista de adyacencia: `DynamicArray` de listas enlazadas de aristas `(to, weight, next)`.
  - `add_edge`.
- [ ] **`bfs_hops(start, n)`** con cola propia, guardando el nivel de cada nodo y parando en
      el nivel n. Regresa `[]` si el municipio no existe.
- [ ] **`shortest_path(start, end)`**: el Dijkstra de `graph_routes_dijkstra.py` con el
      `MinHeap` de Felipe (`core/heap.py`, ya en el PR #1). Reconstruye la ruta con el
      arreglo de padres. Regresa `None` si no hay camino.
  - Uso: `heap.push(distancia, nodo)`; `heap.pop()` regresa `(distancia, nodo)` o `None`.
- [ ] Tests: BFS con n = 0 (solo el origen), n mayor que el diámetro, nodo aislado;
      Dijkstra sin camino y de un nodo a sí mismo; municipio inexistente.
- [ ] Revisar y unir el PR #1 de Felipe si no se ha hecho.

## Prioridad 3

- [ ] **Módulo D** en `core/history.py`:
  - `QueryHistory` con dos pilas (deshacer y rehacer); una consulta nueva vacía la de
    rehacer. `run`, `undo`, `redo`.
  - `BatchQueue` con la cola de la Activity 6; `enqueue`, `process_all` la vacía en orden
    FIFO guardando cada resultado.
- [ ] Tests: undo con pila vacía, redo después de una consulta nueva, lote vacío.
- [ ] **Conectar al arnés** al menos 3 tipos de consulta contra fuerza bruta: exacta (hash
      de Román), rango (BST/AVL de Felipe) y autocompletar (trie de Román); más Top-K.
  - Felipe ya expone: `BinarySearchTree` / `AVLTree` con `range_query` y `comparisons`
    (para estimar el BST degenerado sin esperar minutos), `top_k` contra
    `top_k_by_sorting`, e `insertion_sort` (medir solo hasta 10,000; arriba se estima).
- [ ] **Punto de equilibrio** por índice: costo de construcción / ahorro por consulta =
      cuántas consultas hacen falta para que el índice se pague. Es el número más
      convincente para el pitch.
- [ ] En las gráficas log-log, comparar la pendiente medida con la complejidad teórica.
- [ ] Opcional (nivel 3): **LRU cache** delante del `Engine` en `core/lru.py`, con la lista
      doble de la Activity 5 y la `HashTable` de Román. Medir la tasa de aciertos con una
      corriente realista: pocas consultas muy repetidas y muchas raras, con semilla fija.

## Prioridad 4: para la entrega y el pitch (3 de diciembre)

- [ ] **Coordina:** las 8 slides del pitch y el guion de los 3 minutos de demo.
  - Las suyas: 6 (grafo e historial) y 7 (los números: benchmark y punto de equilibrio).
  - Román hace 1–3; Felipe hace 4, 5 y 8.
- [ ] Las gráficas del benchmark para el reporte → a Felipe.
- [ ] Su sección del reporte (~1.5 págs.) y sus filas de la tabla de complejidad → a Felipe.
- [ ] Defensa individual: BFS/Dijkstra o diseño del benchmark.
- [ ] Ensayo de ronda sorpresa: preparar un archivo "misterioso" para un compañero.

## Ronda sorpresa: le toca

Archivo mucho más grande (con Felipe; `tracemalloc` ya en el arnés) y municipio o arista
inexistente en el grafo.
