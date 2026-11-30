# Gabriel — grafo, historial y punto de equilibrio

Borrador para la sección del reporte (unas 1.5 páginas). Felipe lo integra. Los números de consulta salen de `benchmark/results/gabriel.csv` después de `python -m benchmark.bench`.

## Decisiones

El nodo no es el nombre del municipio. Hay 2,337 nombres y 2,478 municipios: Benito Juárez, entre otros, se repetiría. La clave es `municipio, estado`.

La arista se definió con el archivo, no en abstracto. Una oficina (`c_oficina`) que reparte en dos municipios es una ruta real. Sobre las 159,527 filas:

| | |
| --- | --- |
| Oficinas | 1,199 |
| Oficinas con más de un municipio | 559 |
| Municipios tocados por esas oficinas | 2,102 de 2,478 |
| Aristas únicas | 9,082 |
| Municipios sin arista | 376 |

559 está muy por encima del umbral de 30 (`MIN_SHARED_OFFICES`), así que no se usó el plan B (prefijo de 3 dígitos del CP). El plan B queda en el código por si la ronda sorpresa trae un archivo donde las oficinas no cruzan municipios.

El peso es la diferencia absoluta de los CP medianos. Supuesto, y hay que decirlo así: los CP cercanos en número suelen ser de la misma zona de reparto. No es distancia en kilómetros ni tiempo de camión. La mediana es el elemento de la posición `(n − 1) // 2` ya ordenado, para no salir de los enteros. Si dos municipios comparten varias oficinas, se guarda el peso menor.

El índice nombre → posición es la `HashTable` de Román. La lista de adyacencia es un `DynamicArray` de listas enlazadas `(to, weight, next)`. BFS usa una cola enlazada propia. Dijkstra usa el `MinHeap` de Felipe: `push(distancia, índice)` y `pop()` regresan `(distancia, índice)`. No hay decrease-key; si sale una distancia que ya no es la mejor, se ignora. El camino se reconstruye con un arreglo de padres.

`bfs_hops` regresa `[]` si el municipio no existe. `shortest_path` regresa `None` si no hay camino. Un nodo hacia sí mismo es un camino de distancia 0. Eso cubre la ronda sorpresa de municipio o arista inexistente.

## Complejidad (filas para la tabla de Felipe)

| Operación | Tiempo | Memoria | Nota |
| --- | --- | --- | --- |
| Construir el grafo | O(N log N) por las medianas + O(Σ k²) por los cliques de cada oficina | O(V + E) | N = filas, k = municipios de una oficina (máximo observado: 38) |
| `bfs_hops(start, n)` | O(V + E) y se corta en el nivel n | O(V) | n = 0 es solo el origen |
| `shortest_path` | O((V + E) log V) | O(V) | heap binario, pesos ≥ 0 |
| `run` / `undo` / `redo` | O(1) | O(consultas) | la consulta nueva vacía la pila de rehacer |
| `process_all` | O(m) + el costo de cada consulta | O(m) | m = tamaño del lote; lote vacío → [] |
| LRU `get` / `put` | O(1) esperado | O(capacidad) | lista doble + hash; hace falta `HashTable.delete` |

## Punto de equilibrio

`consultas para pagar el índice = tiempo de construcción / (tiempo lineal − tiempo indexado)`, por consulta. Si el índice no es más rápido, no hay punto de equilibrio: no se inventa un número.

Medido sobre las 159,527 filas, mejor de 5 repeticiones, `SEED = 26`, 100 consultas aleatorias (el autocompletar pide 10 colonias; el rango cubre 300 CP):

| Índice | Construir | Una consulta | Recorrer todo | Veces más rápido | Consultas para pagarlo | Pendiente del índice | Pendiente del lineal |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Hash (CP) | 79 ms | 0.0009 ms | 2.2 ms | 2,560× | 35 | 0.11 | 1.02 |
| Trie (colonia) | 726 ms | 0.007 ms | 18 ms | 2,650× | 40 | 0.07 | 0.58 |
| AVL (rango) | 514 ms | 0.058 ms | 3.7 ms | 64× | 142 | 0.36 | 0.99 |

La frase para el panel: con el catálogo completo, la hash se paga a la consulta 35 y el trie a la 40. El AVL tarda más en pagarse (142) porque construir el árbol cuesta medio segundo y el filtro lineal de un rango, aunque es O(n), cabe en 4 ms.

La pendiente del recorrido lineal de CP y de rango cae en 1, como dice la tabla. La del hash y la del trie caen cerca de 0: la consulta no crece con n. Dos salvedades, para no defender un número que no salió:

- El autocompletar lineal tiene pendiente 0.58, no 1. No lee el archivo entero: se detiene al juntar 10 colonias. Con más filas a veces encuentra esas 10 antes de llegar al final.
- El AVL tiene pendiente 0.36, no 0. Bajar al rango es O(log n), pero el tiempo incluye copiar los registros que caen dentro, y ese tamaño crece con n. La altura sí se quedó en 15.

La consulta de la hash está por debajo de un microsegundo. Ahí el reloj ya no distingue bien, y por eso la pendiente 0.11 se lee como “plana”, no como O(n^0.11).

Top-K, en el escalamiento de n pares contra `sorted()` de Python: en 159,527 pares el heap tarda 20 ms y ordenar todo 62 ms (3×, pendientes 0.88 y 1.11). Sobre los 2,478 municipios reales el heap solo gana 1.8×, porque n es chico y `sorted()` está en C. El ~24× que midió Felipe compara contra su merge sort, escrito en Python: esa es la comparación del curso. Las dos pueden ir en el reporte si se dice contra qué línea base es cada una.

## LRU

Capacidad 64. La corriente no es uniforme: el 80% de las consultas sale del 2% de CP tomados al inicio de la muestra, el resto es raro, semilla 26, 2,000 consultas. Con el catálogo completo la tasa de aciertos fue **81%**. Con consultas uniformes ese número se cae y no dice nada.

## LRU

Capacidad 64. La corriente no es uniforme: el 80% de las consultas sale del 2% de CP más “calientes”, el resto es raro, semilla 26. Con consultas uniformes la tasa de aciertos no dice nada. La tasa medida va en el CSV (`lru` / `hit_rate`).

## Límites

- 376 municipios aislados no tienen ruta. Es el dato, no un fallo del algoritmo.
- El peso no es kilometraje. Si el panel pregunta “¿y Progreso a Mérida en minutos?”, la respuesta es que el modelo no mide eso.
- Dijkstra exige pesos no negativos. Aquí lo son, porque son diferencias absolutas.
- El historial guarda el resultado ya calculado. Undo no vuelve a consultar el catálogo.
