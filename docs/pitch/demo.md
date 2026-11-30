# Demo en vivo — 3 minutos

La corre Gabriel. Cada quien dice la consulta de su pilar mientras aparece en pantalla. Ensayar con cronómetro: si se pasa de 3 minutos, se corta el autocompletar, no el grafo ni el número de la slide 7.

Antes de entrar: `python -m benchmark.demo` tarda ~10 s en construir los índices antes de la primera consulta (medido el 30 de noviembre); correrlo antes de que empiece el reloj. Si la red del salón falla, el catálogo ya está en `data/CPdescarga.txt` y no se descarga nada.

## 0:00 — Román, el problema en una línea

“Cada consulta, hoy, lee ciento cincuenta y nueve mil filas. Vamos a hacer cuatro preguntas sin ese recorrido.”

## 0:20 — Román, CP exacto

Pantalla, consulta 1: CP `97000`.

“La hash table devuelve las colonias de ese CP. La llave es texto de cinco dígitos, no un entero, para no perder el cero.”

## 0:50 — Román, autocompletar

Consulta 2: prefijo `merid`.

“El trie baja al prefijo y junta resultados con una pila propia. Mérida y merida son la misma ruta: se normaliza antes de insertar.”

Si hay tiempo y el fuzzy ya está: “Garcis” → “Garcia”. Si no está, no se menciona.

## 1:20 — Felipe, rango

Consulta 3: CP entre `97000` y `97299`.

“El AVL responde el rango. Esos CP en el archivo vienen ordenados; un BST simple aquí sería una lista. La altura del AVL cabe en una línea.”

## 1:50 — Gabriel, grafo

Consulta 4: a 2 saltos de `Mérida, Yucatán` (77 municipios además de Mérida), y la ruta a Kanasín.

“El nodo es municipio y estado. La arista existe si comparten oficina o el prefijo de 3 dígitos del CP: con la oficina sola, Mérida no llegaba ni a Progreso. El peso es la diferencia de CP medianos, no kilómetros. Esta ruta la arma el Dijkstra con el heap de Felipe.”

Señal en la misma pantalla: un municipio que no existe regresa `None`. No truena.

## 2:20 — Gabriel, historial

Consulta 5: se piden `97000` y `01000`, undo regresa a `97000`, y una consulta nueva deja el redo en `None`.

“Dos pilas. Deshacer regresa la consulta anterior con su resultado. Si pregunto algo nuevo, lo que había deshecho ya no se puede rehacer.”

## 2:40 — Gabriel, el número, y se cierra

“Construir el índice cuesta una vez. Escanear cuesta en cada consulta. A partir de las consultas de la slide 7, el índice ya salió más barato. Eso es lo que le estamos pidiendo al panel: dejar de leer el archivo entero.”

Felipe cierra con la slide 8 si el maestro da el paso a las slides después de la demo. Si la demo es al final, esta frase es el cierre y no se abre otra slide.
