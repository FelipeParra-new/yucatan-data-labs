# Defensa individual: Felipe

Tres minutos. La maestra puede pedirte tu pilar o "un módulo a elegir", que
puede ser de Román o de Gabriel. Esta guía va en ese orden: tu guion, tu
código pieza por pieza, los números, preguntas probables y lo mínimo de los
otros dos pilares.

Estado al 2 de diciembre: `main` en el PR #21, **277 pruebas pasando**.
Todas las cifras son las **oficiales del reporte** (corrida de Gabriel,
`benchmark/results/oficial/felipe.csv`). Di esas, no las de tu computadora.

---

## 1. Guion de 3 minutos (si te dejan elegir, elige tu pilar)

> **(0:00) Qué me tocó.** Mi pilar es orden, rangos y ranking: un MinHeap,
> un BST y un AVL para consultas por rango de CP, tres sorts de familias
> distintas y un Top-K. Todo sin `dict`, `heapq` ni `sorted`, e iterativo.
>
> **(0:30) El problema del BST.** El archivo de SEPOMEX viene ordenado por CP.
> Si inserto en ese orden, cada CP es mayor que todos los anteriores y siempre
> se va a la derecha: el árbol se vuelve una lista de 31,860 niveles. Por eso
> todo es iterativo, con pila propia: con recursión, Python truena a los
> 1,000 niveles.
>
> **(1:00) El AVL lo arregla.** Cada nodo guarda su altura. Al insertar bajo
> guardando el camino en una pila y al subir, si el balance llega a ±2, roto:
> LL, RR, LR o RL. Con el catálogo completo la altura queda en 15, contra
> 31,860 del BST. Construirlo toma 1.1 s y 2.2 millones de comparaciones; el BST
> tomaría unos 429 s y 2,482 millones. Un rango de CP responde en 0.18 ms
> contra 16.9 ms del filtro lineal: 92 veces más rápido.
>
> **(1:45) Sorts.** Insertion sort es O(n²): 10.5 s con 10,000 registros y unos
> 44 minutos con el catálogo, así que arriba de 10,000 lo estimo. Merge sort
> ordena todo en 1.5 s y heap sort en 3.4 s. Merge es estable y heap sort no,
> por eso el orden por municipio y colonia va en un solo comparador.
>
> **(2:20) Top-K.** Un min-heap de tamaño K: la raíz es el peor de los K
> mejores, y si llega uno mejor lo reemplaza. Es O(n log K) contra O(n log n)
> de ordenar todo: 64.5 ms contra 1.4 s sobre 159,527 elementos (22 veces).
>
> **(2:45) Cierre.** El mismo MinHeap lo usan heap sort, Top-K y el Dijkstra
> de Gabriel. Todo tiene pruebas y pasan las 277.

---

## 2. Tu código, pieza por pieza

### MinHeap (`core/heap.py`)

- **Qué guarda:** dos arreglos paralelos, `_priorities` y `_values`, de tamaño
  fijo `[None] * capacidad`. Solo se comparan prioridades, así que el valor
  puede ser cualquier cosa (un Record, un índice de nodo del grafo).
- **Índices:** padre `(i-1)//2`, hijos `2i+1` y `2i+2`.
- **push:** pone el elemento al final y lo sube (`_sift_up`) mientras sea
  menor que su padre. O(log n) porque el árbol es completo: altura ⌊log₂ n⌋.
- **pop:** guarda la raíz, mueve el último a la raíz y lo baja (`_sift_down`)
  cambiándolo por el menor de sus hijos. O(log n). Vacío → `None`.
- **Crecer:** al llenarse duplica la capacidad copiando a mano. Por eso push
  es O(1) amortizado en la copia: n + n/2 + n/4 + … < 2n copias en total.
- **compare opcional:** sirve para heap máximo (invertir) o multi-clave.
- **heapify en O(n):** copia todo y hace `sift_down` desde el último padre
  (`n//2 - 1`) hasta la raíz.

  *¿Por qué O(n) y no O(n log n)?* La mitad de los nodos son hojas y no se
  mueven; un cuarto baja a lo más 1 nivel; un octavo, 2 niveles… La suma
  n/4·1 + n/8·2 + n/16·3 + … está acotada por n. El costo caro (log n) solo
  lo pagan los pocos nodos de arriba.

### BST (`core/bst.py`)

- **Un nodo por CP distinto:** 31,860 nodos para 159,527 registros. Los
  registros con el mismo CP cuelgan del nodo en una lista enlazada con
  `first` y `last`, para agregar al final en O(1) y conservar el orden del
  archivo. Esto ya resuelve "duplicados" en la ronda sorpresa.
- **insert / search:** bajar comparando con `<` y `>`. O(h).
- **range_query(low, high):** recorrido in-order con pila propia y poda:
  - baja a la izquierda solo si `key > low` (si no, a la izquierda todo es menor);
  - si `key > high`, para (en in-order todo lo que sigue es mayor);
  - va a la derecha solo si `key < high`.

  Es O(h + k), con k = resultados. Rango invertido o árbol vacío → `[]`.
- **height():** DFS con pila, O(n). Vacío = 0, solo raíz = 1.
- **comparisons:** contador para el benchmark.
- **CP como texto de 5 dígitos:** con textos del mismo largo, el orden
  alfabético es igual al numérico ("06700" < "97000"), y no se pierde el cero.

### AVL (`core/avl.py`)

- **Hereda del BST:** `search`, `range_query` y `keys_in_order` son los
  mismos. Solo cambia `insert`, y `height()` es O(1) porque la raíz ya sabe
  su altura.
- **insert en dos fases:**
  1. Bajar como BST guardando el camino en una `_Stack`.
  2. Subir: recalcular la altura de cada nodo y rebalancear. Si un nodo no
     rotó y su altura no cambió, se para, porque los ancestros tampoco
     cambian.
- **Balance** = altura izquierda − altura derecha. Rota si llega a +2 o −2:

  | Caso | Cuándo | Qué hace |
  | --- | --- | --- |
  | LL | +2 y el hijo izquierdo con balance ≥ 0 | rotación a la derecha |
  | RR | −2 y el hijo derecho con balance ≤ 0 | rotación a la izquierda |
  | LR | +2 y el hijo izquierdo cargado a la derecha | izquierda en el hijo, luego derecha |
  | RL | −2 y el hijo derecho cargado a la izquierda | derecha en el hijo, luego izquierda |

- **Por qué una rotación no rompe el BST:** el in-order sigue siendo
  A, x, B, y, C. Solo cambia quién es padre de quién. Son 3 apuntadores,
  O(1).
- **Por qué LR necesita doble rotación:** si el exceso está en el nieto
  "de en medio", una sola rotación lo pasa al otro lado y queda igual de
  desbalanceado. Primero se endereza el zigzag y luego se rota.
- **Cota:** altura ≤ 1.44·log₂(n+2). Con 31,860 CP la cota da 21.5, el
  mínimo posible es ⌈log₂ 31,861⌉ = 15, y el tuyo salió **15**.
- **Con CP ordenados** casi toda inserción provoca una rotación RR: 31,845
  rotaciones para 31,860 CP. Aun así cada rotación es O(1) y la construcción
  queda en O(n log n).
- **No tiene delete.** El catálogo se carga una vez y no se borra nada. Si
  lo preguntan, dilo de frente: se haría igual, con el camino en pila y
  rebalanceo al subir, pero puede necesitar rotar en varios niveles.

### Sorts (`core/sorts.py`)

Los tres reciben `compare(a, b)` que regresa −1, 0 o 1, aceptan una list o el
`DynamicArray` y regresan una **lista nueva**: la entrada no se toca.

| Sort | Tiempo | Memoria extra | Estable | Detalle clave |
| --- | --- | --- | --- | --- |
| insertion | O(n²); O(n) si ya viene ordenado | O(1) | Sí | `compare(...) > 0` (no `>= 0`) |
| merge | O(n log n) siempre | O(n), un solo buffer | Sí | `<= 0` toma el de la izquierda en empate |
| heap | O(n log n) siempre | O(n), el MinHeap | **No** | heapify + n pops |

- **Merge sort sí es recursivo**, pero su profundidad es log₂ n ≈ 17, no n.
  Por eso no truena como lo haría el BST.
- **Atajo del merge:** si el último de la izquierda ≤ el primero de la
  derecha, las mitades ya están en orden y no mezcla. Así, con datos ya
  ordenados queda en O(n).
- **Por qué heap sort no es estable:** el `sift_down` intercambia elementos a
  distancia y no sabe cuál de dos iguales llegó primero. Está probado en
  `tests/test_sorts.py` (`test_heap_sort_is_not_stable`).
- **Estabilidad y multi-clave:** con un sort estable puedes ordenar por
  colonia y luego por municipio y queda ordenado por (municipio, colonia).
  Con heap sort el segundo pase revuelve los empates; por eso hay un solo
  comparador de dos claves: `compare_municipality_neighborhood`.
- **Decorar, ordenar y quitar la decoración:** normalizar un texto (quitar
  acentos y mayúsculas) cuesta ~2.5 µs. Dentro del compare se haría en cada
  una de las ~n log n comparaciones (1 s pasaría a ~25 s). Se normaliza una
  vez por registro, se ordenan los pares `(clave, registro)` y se sacan los
  registros: `sort_by_municipality_neighborhood`.
- **compare_by(...)** arma un comparador multi-clave en una línea. Sirve para
  la ronda sorpresa ("ordena por estado y municipio").
- **El heap sort clásico es in-place** (heap máximo dentro del mismo
  arreglo, O(1) extra). El tuyo usa el MinHeap aparte, O(n), para reutilizar
  la pieza que también usan Top-K y Dijkstra.

### Top-K (`core/top_k.py`)

- **Idea:** un **min**-heap de tamaño K para los K **más grandes**. La raíz
  es el peor de los K mejores. Para cada elemento:
  - si el heap tiene menos de K, entra;
  - si es mejor que la raíz, sale la raíz y entra el nuevo.
- **Complejidad:** O(n log K) tiempo, O(K) memoria. Con K = 10, log K ≈ 3.3
  contra log n ≈ 17.
- **Salida:** el heap saca del peor al mejor, así que se llena el resultado
  al revés.
- **Empates:** `compare_count_then_name`, más colonias gana y, si empatan,
  el nombre alfabéticamente primero. Así el resultado es igual en cada
  corrida.
- **Se cuenta por "municipio, estado"** porque hay nombres repetidos en
  varios estados (Benito Juárez, por ejemplo): 2,337 nombres para 2,478
  municipios. Los conteos los arma el Engine con la HashTable de Román.
- **Línea base:** `top_k_by_sorting`, que ordena todo con merge sort y toma
  los primeros K.
- **Alternativa que te pueden sacar:** heapify de todo y K pops cuesta
  O(n + K log n), que también es bueno. Pero necesita O(n) memoria y tener
  todos los datos juntos. El heap de tamaño K usa O(K) y funciona con un
  flujo de datos que llega uno por uno.

---

## 3. Números para memorizar

Corrida oficial de Gabriel con el catálogo real; cada tiempo es el mejor de 5
repeticiones y la semilla es 26. Son las mismas cifras del reporte.

**Árboles (rango de 300 CP, promedio de 100 rangos al azar):**

| n | Altura BST | Altura AVL | BST | AVL | Lineal |
| --- | --- | --- | --- | --- | --- |
| 1,000 | 720 | 10 | 0.21 ms | 0.03 ms | 0.06 ms |
| 10,000 | 2,986 | 12 | 1.12 ms | 0.11 ms | 1.16 ms |
| 50,000 | 8,221* | 14 | 3.1 ms* | 0.17 ms | 5.3 ms |
| 159,527 | 31,860* | 15 | 11.9 ms* | 0.18 ms | 16.9 ms |

\* Estimado.

- **Con 1,000 registros el índice no se paga:** el lineal le gana al BST y
  el AVL apenas es 1.8 veces más rápido. Con el catálogo completo, 92 veces.
- **AVL completo:** 1.1 s, 2.2 millones de comparaciones, 31,845
  rotaciones, 10.5 MB.
- **BST completo (estimado):** 429 s y 2,482 millones de comparaciones.
  - *Cómo se estima:* cada registro cuyo CP es el número j cuesta unas j
    comparaciones (va al fondo de la lista). Las comparaciones se cuentan
    exactas y se multiplican por el costo medido de una comparación.

**Sorts (catálogo revuelto, por municipio y colonia):**

- Merge sort 1.46 s, heap sort 3.44 s.
- Insertion sort: 10.5 s medidos con 10,000. Estimado con
  t(n) = t(10⁴)·(n/10⁴)² → unos 2,670 s ≈ 44 min.
- `sorted()` de Python: 0.35 s. Es Timsort escrito en C; está solo como
  línea base y no se usa en `core/`.
- En la gráfica log-log, la pendiente de merge y heap es ≈ 1 y la de
  insertion ≈ 2. **La pendiente es el exponente.**

**Top-10:**

- 159,527 elementos: 64.5 ms con el heap contra 1.4 s ordenando (22×).
- 2,478 municipios reales: 1.4 ms contra 14.7 ms (10.3×).

---

## 4. Preguntas probables y respuesta corta

1. **¿Por qué iterativo?** Con el archivo ordenado el BST mide 31,860 niveles
   y el límite de recursión de Python es 1,000. Una pila propia no tiene
   límite.
2. **¿Por qué el CP es texto?** Para no perder el cero de "06700". Con el
   mismo largo, comparar texto da el mismo orden que comparar números.
3. **¿Qué pasa con un CP repetido?** No crea nodo: se agrega a la cadena del
   nodo existente en O(1), y la forma del árbol no cambia.
4. **¿Por qué AVL y no rojo-negro?** El AVL es más estricto con el balance:
   búsquedas un poco más rápidas a cambio de más rotaciones al insertar.
   Aquí se construye una vez y se consulta muchas, así que conviene.
5. **¿Qué es "amortizado"?** El costo promedio por operación en una serie
   larga. Duplicar el arreglo cuesta O(n) de vez en cuando, pero repartido
   entre todos los push da O(1).
6. **¿Por qué heapify es O(n)?** Ver la sección del MinHeap: casi todos los
   nodos están abajo y se mueven poco.
7. **¿Cuándo usarías insertion sort?** Con datos casi ordenados o muy pocos
   (O(n) en el mejor caso, sin memoria extra). Timsort lo usa por dentro para
   pedazos chicos.
8. **¿Qué pasa con una entrada vacía o inválida?** Nunca truena: heap vacío
   → `None`; rango invertido → `[]`; `k <= 0` → `[]`; CP inexistente → `[]`.
9. **¿Cómo lo probaste?** Pruebas en `tests/test_heap.py`, `test_bst.py`,
   `test_avl.py` (incluye `is_balanced()`, que revisa altura y balance de
   cada nodo), `test_sorts.py` y `test_top_k.py`, comparando contra
   `sorted()` de Python dentro de las pruebas. GitHub Actions las corre en
   cada pull request.
10. **¿Qué mejorarías?** Ver "Límites" en el reporte:
    - el Top-K recuenta si cambian los datos (mejor llevar el conteo al
      insertar);
    - heap sort no es estable;
    - falta confirmar con la maestra si se valen los arreglos `[None] * n`.

---

## 5. Lo mínimo de los otros pilares

### Román: almacenamiento y búsqueda

- **DynamicArray:** arreglo fijo que se duplica al llenarse y se copia a
  mano, igual que tu heap. `append` O(1) amortizado y acceso O(1).
- **HashTable:** encadenamiento.
  - Hash polinomial `h = h·31 + ord(c)` módulo 2³¹−1.
  - Rehash al doble cuando la carga pasa de 0.75.
  - Es multimapa: `put` con una clave repetida agrega el valor a la misma
    clave.
  - `get` regresa una copia de la lista, o `[]`.
  - Cadena promedio 1.46, máxima 6, para 31,860 CP.
- **Trie:** cada nodo tiene `first_child` y `next_sibling`, no un arreglo
  de 27 casillas, para ahorrar memoria. Los hermanos van ordenados, así que
  el autocompletado sale alfabético sin ordenar. Preorden con pila; corta al
  juntar k. Aun así gasta 52 MB contra 7 MB del hash.
- **Fuzzy:** Levenshtein con programación dinámica. Cada nodo del trie
  calcula una fila de la matriz a partir de la de su padre. Si el mínimo de
  la fila ya pasa la tolerancia d, se poda toda la rama. Con d = 1, 6.1 ms
  contra 8.2 s de revisar todo (unas 1,350 veces), visitando el 0.15 % de
  los nodos.
- **Engine:** la fachada. Usa hash para CP exacto, **tu AVL** para rangos,
  trie para autocompletar, y Top-K con los conteos de la hash. `normalize_cp`
  completa "6700" a "06700".

### Gabriel: grafo, historial y LRU

- **Grafo:**
  - Nodo = "municipio, estado".
  - Arista si dos municipios comparten oficina postal o los 3 primeros
    dígitos del CP.
  - Peso = diferencia absoluta entre sus CP medianos. Es distancia entre
    códigos, no kilómetros.
  - Lista de adyacencia: DynamicArray de listas enlazadas.
- **BFS:** por niveles con cola enlazada propia, O(V + E). `bfs_hops`
  regresa los municipios a n saltos o menos.
- **Dijkstra:** usa **tu MinHeap**. Como el heap no tiene decrease-key,
  cuando mejora una distancia mete otra entrada y descarta la vieja al
  sacarla ("eliminación perezosa"). Es O((V + E) log V). Sin camino →
  `None`.
- **QueryHistory:** dos pilas, deshacer y rehacer. Una consulta nueva vacía
  la de rehacer. **BatchQueue:** cola FIFO; si una consulta falla, guarda el
  error y sigue con las demás.
- **LRU:** lista doblemente enlazada más HashTable: `get` y `put` en O(1).
  El más reciente va en la cabeza y se desaloja la cola. Reporta la tasa de
  aciertos.

---

## 6. Ronda sorpresa: lo tuyo

- **Duplicados (con Román):** los árboles ya encadenan CP repetidos. Para
  quitar registros idénticos: merge sort por la clave completa y quitar los
  vecinos iguales, O(n log n). Otra opción es pasarlos por la HashTable.
- **Archivo mucho más grande (con Gabriel):**
  - el AVL ya es el índice por defecto y crece en log n;
  - insertion sort no se corre arriba de 10,000 (se estima);
  - el BST degenerado se estima por comparaciones sin construirlo;
  - la memoria del AVL crece lineal (10.5 MB por 160 mil registros).
- **Nuevo orden** (por estado, por tipo de asentamiento):
  `merge_sort(datos, compare_by(lambda r: r.state, lambda r: r.municipality))`.

## 7. Errores que no debes cometer

- No digas que el heap sort es estable ni que el tuyo es in-place.
- No digas que el AVL "nunca rota" con datos ordenados: rota casi en cada
  inserción. Lo que no hace es crecer de altura.
- No confundas altura con número de nodos: altura 15 con 31,860 nodos.
- "O(n log K)" del Top-K es con K fijo y pequeño. Si K = n, es como ordenar.
- Los tiempos son de tu computadora. Lo que se defiende es la **tendencia**
  (la pendiente en log-log), no el número exacto.
