# Gabriel — grafo, historial y punto de equilibrio

Borrador para la sección del reporte (unas 1.5 páginas); Gabriel lo reescribe y Felipe lo integra. Las cifras salen de una sola corrida de `python -m benchmark.bench` (`benchmark/results/bench.csv`), la del 30 de noviembre en la máquina de Gabriel. Antes de entregar se repite una vez (CC-6) y se actualizan.

## Decisiones

El nodo no es el nombre del municipio. Hay 2,337 nombres y 2,478 municipios: Benito Juárez, entre otros, se repetiría. La clave es `municipio, estado`, y la búsqueda pasa por `normalize()` para que "merida, yucatan" encuentre "Mérida, Yucatán".

La arista se definió con el archivo, no en abstracto (`python -m benchmark.explore_edges`):

| Criterio | Aristas | Aislados | Componentes | La mayor | Componente de Mérida |
| --- | --- | --- | --- | --- | --- |
| Oficina compartida (`c_oficina`) | 9,082 | 376 | 724 | 111 | 51 |
| Prefijo de 3 dígitos del CP | 9,901 | 69 | 524 | 33 | 16 |
| **Oficina o prefijo (elegido)** | **14,241** | **28** | **177** | **700** | **106** |

559 de 1,199 oficinas atienden a más de un municipio, así que la oficina sola no era "muy poca" según el plan. Pero con ella Mérida no llega ni a Ucú ni a Progreso. Con los dos criterios, los 106 municipios de Yucatán quedan en una sola componente. Las dos reglas se complementan: 4,742 aristas salen de ambas, 4,340 solo de la oficina y 5,159 solo del prefijo.

El peso es la diferencia absoluta de los CP medianos (mediana baja de los CP distintos, para que sea entero). Supuesto, y hay que decirlo así: los CP cercanos en número suelen ser de la misma zona de reparto. No es distancia en kilómetros. Entre estados no sirve: las dos primeras cifras del CP dependen del estado, y Jonuta (Tabasco)–Palizada (Campeche), vecinos, pesan 62,577. Las 44 aristas entre estados son todas de oficina. Si un par se repite (varias oficinas, u oficina y prefijo), queda una sola arista con el peso menor.

El índice nombre → posición es la `HashTable` de Román (se consulta antes de insertar, porque es multimapa). La lista de adyacencia es un `DynamicArray` con un objeto por nodo cuyo `head` apunta a una lista enlazada `(to, weight, next)`: `DynamicArray` no permite reasignar una casilla. BFS usa una cola enlazada propia. Dijkstra usa el `MinHeap` de Felipe; no hay decrease-key, así que las entradas obsoletas se descartan al salir. El camino se reconstruye con un arreglo de padres.

`bfs_hops` regresa `[(municipio, saltos)]` o `[]` si el municipio no existe. `shortest_path` regresa `(distancia, ruta)` o `None` si no hay camino. Un nodo hacia sí mismo es `(0, [nodo])`. Eso cubre la ronda sorpresa de municipio o arista inexistente.

Valores de referencia (prueba de integración en `tests/test_graph.py`): Mérida→Progreso 141 en 1 arista; Mérida→Valladolid 597 en 5; Mérida→Benito Juárez (Quintana Roo), sin camino. `bfs_hops(Mérida, n)` alcanza 24, 77 y 105 municipios con n = 1, 2 y 3.

## Complejidad (filas para la tabla de Felipe)

| Operación | Tiempo | Memoria | Nota |
| --- | --- | --- | --- |
| Construir el grafo | O(R log R) por las medianas + O(Σ g²) por los pares de cada grupo | O(V + E) | R = registros, g = municipios de una oficina o prefijo (máximo 38); ~2.3 s con el catálogo |
| `bfs_hops(start, n)` | O(V + E), sin expandir el nivel n | O(V) | n = 0 es solo el origen |
| `shortest_path` | O((V + E) log E) | O(V + E) | el heap guarda hasta O(E) entradas; pesos ≥ 0 |
| `run` / `undo` / `redo` | O(1) | O(consultas) | la consulta nueva vacía la pila de rehacer |
| `process_all` | O(m) + el costo de cada consulta | O(m) | m = tamaño del lote; lote vacío → [] |

## Punto de equilibrio

`consultas para pagar el índice = tiempo de construcción / (consulta lineal − consulta indexada)`. Si el índice no es más rápido, no hay punto de equilibrio: el arnés lo dice en lugar de dar un número.

Catálogo completo (159,527 registros), mejor de 5 repeticiones, `SEED = 26`, 100 consultas aleatorias (autocompletar: prefijo de 3 letras, 10 resultados; rango: 300 CP):

| Índice | Construir | Una consulta | Recorrer todo | Veces más rápido | Consultas para pagarlo | Memoria al construir |
| --- | --- | --- | --- | --- | --- | --- |
| Hash (CP) | 213 ms | 0.0025 ms | 13.8 ms | 5,637× | 15 | 7.4 MB |
| AVL (rango) | 1,099 ms | 0.175 ms | 16.5 ms | 94× | 68 | 10.5 MB |
| Trie (colonia) | 1,791 ms | 0.018 ms | 15.9 ms | 865× | 113 | 52.2 MB |

La frase para el panel: con el catálogo completo, la hash se paga a la consulta 15, el AVL a la 68 y el trie a la 113.

Dos datos que conviene contar:

- El BST de Felipe con los CP en orden no se paga nunca en n = 1,000 (no es más rápido que el filtro) y en el catálogo completo necesitaría ~54,500 consultas (estimado). La altura del AVL se quedó en 15.
- La consulta del AVL con 50,000 registros (0.200 ms) salió más lenta que con el catálogo completo (0.175 ms). Pendiente: ver si es ruido o la densidad de CP en los rangos sorteados.

Pendiente (CU-4): pendientes medidas en las gráficas log-log contra la complejidad teórica.

Top-K, en la misma corrida: sobre 159,527 pares, el heap de tamaño K tarda 63 ms y ordenar todo con el merge sort 1,440 ms (22.7×); sobre los 2,478 municipios reales, 10.5×. Pendiente: Felipe confirma cuál de las dos va en la slide 5.

## LRU

Pendiente (CU-5, se decide el martes 1 a las 20:00). Necesita `HashTable.delete(key)` de Román o el plan B del tablero.

## Límites

- 28 municipios aislados no tienen ruta, y entre estados casi no hay aristas: es el dato, no un fallo del algoritmo.
- El peso no es kilometraje. Si el panel pregunta "¿y Progreso a Mérida en minutos?", la respuesta es que el modelo no mide eso.
- Dijkstra exige pesos no negativos. Aquí lo son, porque son diferencias absolutas; `add_edge` rechaza un peso negativo.
- El historial guarda el resultado ya calculado. Undo no vuelve a consultar el catálogo.
