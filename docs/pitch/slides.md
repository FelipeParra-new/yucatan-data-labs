# Pitch — 8 slides

Todos hablan. Tiempos parecidos. Gabriel lleva además la demo de 3 minutos (`docs/pitch/demo.md`). Máximo 8 slides. Lo de abajo es el guion para armarlas; cada quien deja su slide con sus números.

## 1. El problema — Román (~20 s)

Escanear 159,527 filas en cada consulta. Un CP, un rango, un nombre: hoy es un recorrido completo. Con varias consultas al día, ese costo se paga una y otra vez.

## 2. Arquitectura — Román (~20 s)

Un diagrama: `Record` → `HashTable` (CP), `Trie` (colonia), `AVL` (rangos), `MinHeap` (Top-K y Dijkstra), `Graph` (municipios), `QueryHistory`. La demo solo habla con esas operaciones. Nada de `dict` dentro de las estructuras.

## 3. Búsqueda — Román (~25 s)

Hash con encadenamiento y rehash a factor 0.75. Trie de primer hijo / siguiente hermano, porque un arreglo de 27 letras por nodo no cabe con ~145,000 nombres. Si alcanzó el martes: fuzzy, “Garcis” encuentra “Garcia”.

## 4. Rangos — Felipe (~25 s)

Los CP del archivo ya vienen ordenados: el BST se vuelve una lista (altura ≈ n). El AVL se queda cerca de log₂ n. Número de Felipe, catálogo completo, rango de 300 CP: el AVL responde ~80× más rápido que el filtro lineal (0.14 ms contra 11.4 ms).

## 5. Ranking — Felipe (~25 s)

Tres familias: insertion (solo hasta 10,000; arriba se estima), merge (estable), heap (no estable). Por eso la multi-clave va en un solo `compare`, no en dos pasadas. Top-10 de municipios con más colonias: el heap de tamaño K es ~24× más rápido que ordenar todo.

## 6. Grafo e historial — Gabriel (~25 s)

Nodo = municipio **y** estado. Si no, Benito Juárez de la Ciudad de México y el de Quintana Roo quedan pegados.

Arista = comparten oficina postal. Se contó antes de construir: 559 de 1,199 oficinas atienden a más de un municipio, así que no hizo falta el plan B del prefijo de 3 dígitos. Grafo final: 2,478 municipios, 9,082 aristas, 376 sin conexión.

Peso = |CP mediano A − CP mediano B|. Es un supuesto de zona de reparto, no kilómetros.

BFS por saltos para “¿a quién llego en 2 oficinas?”. Dijkstra, con el heap de Felipe, para la ruta de menor peso. Si el municipio no existe, BFS regresa `[]` y la ruta regresa `None`.

Historial: dos pilas. Una consulta nueva borra lo que se podía rehacer. La cola de lotes se vacía en el orden en que entró.

## 7. Los números — Gabriel (~30 s)

Catálogo completo, mejor de 5, semilla 26. Gráficas: `benchmark/results/slide7_queries.png` y `slide7_breakeven.png`.

“Construir la hash cuesta 79 milisegundos. Cada consulta después cuesta menos de un microsegundo, contra 2.2 milisegundos de leer todo. Se paga a la consulta 35. El trie se paga a la 40. El AVL, a la 142.”

No decir que todas las pendientes dieron exactas. La del recorrido lineal sí da ~1. La del autocompletar lineal da 0.58 porque se detiene a las 10 colonias. La del AVL da 0.36 porque el rango devuelve más filas cuando hay más registros; la altura, esa sí, se quedó en 15.

Si preguntan por el LRU: capacidad 64, consultas con pocas claves muy repetidas, 81% de aciertos.

## 8. Límites y qué le pedimos al panel — Felipe (~20 s)

- El peso del grafo no es distancia real. 376 municipios se quedan solos porque su oficina no reparte en otro.
- Insertion sort y el BST degenerado no se miden hasta el final: se estiman, y la gráfica lo marca.
- Siguiente versión, si sobra: fuzzy podado con el trie, y el índice en disco si la ronda sorpresa trae un archivo enorme.
- Pedido al panel: que la consulta deje de ser un escaneo de 159,527 filas. La hash se paga a la consulta 35.
