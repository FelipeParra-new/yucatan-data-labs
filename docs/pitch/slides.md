# Pitch — 8 slides

> Borrador. Toda cifra sale de una sola corrida de `python -m benchmark.bench` (`benchmark/results/bench.csv` y `felipe.csv`); las de abajo son de la corrida del 30 de noviembre en la máquina de Gabriel. Antes del pitch se repite una vez (CC-6) y se actualizan.

Todos hablan. Tiempos parecidos. Gabriel lleva además la demo de 3 minutos (`docs/pitch/demo.md`). Máximo 8 slides. Lo de abajo es el guion para armarlas; cada quien deja su slide con sus números.

## 1. El problema — Román (~20 s)

Escanear 159,527 filas en cada consulta. Un CP, un rango, un nombre: hoy es un recorrido completo. Con varias consultas al día, ese costo se paga una y otra vez.

## 2. Arquitectura — Román (~20 s)

Un diagrama: `Record` → `HashTable` (CP), `Trie` (colonia), `AVL` (rangos), `MinHeap` (Top-K y Dijkstra), `Graph` (municipios), `QueryHistory`. La demo solo habla con esas operaciones. Nada de `dict` dentro de las estructuras.

## 3. Búsqueda — Román (~25 s)

Hash con encadenamiento y rehash a factor 0.75. Trie de primer hijo / siguiente hermano, porque un arreglo de 27 letras por nodo no cabe con ~145,000 nombres. Si alcanzó el martes: fuzzy, “Garcis” encuentra “Garcia”.

## 4. Rangos — Felipe (~25 s)

Los CP del archivo ya vienen ordenados: el BST se vuelve una lista (altura ≈ n). El AVL se queda cerca de log₂ n. Catálogo completo, rango de 300 CP: el AVL responde 94× más rápido que el filtro lineal (0.17 ms contra 16.5 ms). Pendiente: Felipe confirma la cifra con la corrida oficial (su mensaje decía ~80× y el PR #3, 89×).

## 5. Ranking — Felipe (~25 s)

Tres familias: insertion (solo hasta 10,000; arriba se estima), merge (estable), heap (no estable). Por eso la multi-clave va en un solo `compare`, no en dos pasadas. Top-10: pendiente de que Felipe diga cuál comparación usa. En la misma corrida, sobre 159,527 pares el heap de tamaño K es 22.7× más rápido que ordenar todo; sobre los 2,478 municipios reales, 10.5×.

## 6. Grafo e historial — Gabriel (~25 s)

Nodo = municipio **y** estado. Si no, Benito Juárez de la Ciudad de México y el de Quintana Roo quedan pegados.

Arista = comparten oficina postal **o** el prefijo de 3 dígitos del CP. Se contó antes de construir: solo con la oficina, el grafo queda en 724 pedazos y Mérida no llega ni a Progreso. Con los dos criterios: 2,478 municipios, 14,241 aristas, 28 sin conexión, y todo Yucatán en una sola componente.

Peso = |CP mediano A − CP mediano B|. Es un supuesto de zona de reparto, no kilómetros, y entre estados no sirve.

BFS por saltos para “¿a quién llego en 2 oficinas?”. Dijkstra, con el heap de Felipe, para la ruta de menor peso. Si el municipio no existe, BFS regresa `[]` y la ruta regresa `None`.

Historial: dos pilas. Una consulta nueva borra lo que se podía rehacer. La cola de lotes se vacía en el orden en que entró.

## 7. Los números — Gabriel (~30 s)

Catálogo completo, mejor de 5, semilla 26. Gráficas: `benchmark/results/slide7_queries.png` y `slide7_breakeven.png` (`python -m benchmark.charts`).

“Construir la hash cuesta 213 milisegundos. Después, cada consulta cuesta 2.5 microsegundos, contra 13.8 milisegundos de leer todo. Se paga a la consulta 15. El AVL se paga a la 68; el trie, a la 113.”

Pendiente (CU-4): pendiente medida contra la teórica en las gráficas log-log. No decir ninguna pendiente hasta tenerla.

Pendiente (CU-5): el LRU y su tasa de aciertos.

## 8. Límites y qué le pedimos al panel — Felipe (~20 s)

- El peso del grafo no es distancia real, y entre estados no sirve. 28 municipios se quedan solos: no comparten oficina ni prefijo con nadie.
- Insertion sort y el BST degenerado no se miden hasta el final: se estiman, y la gráfica lo marca.
- Siguiente versión, si sobra: fuzzy podado con el trie, y el índice en disco si la ronda sorpresa trae un archivo enorme.
- Pedido al panel: que la consulta deje de ser un escaneo de 159,527 filas. La hash se paga a la consulta 15.
