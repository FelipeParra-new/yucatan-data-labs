# Plan de Román: búsqueda exacta y por texto

Román construye la base que usan los otros dos (carga y almacén) y los índices de
búsqueda exacta y por texto. **Arranca primero:** `Record`, `load_records` y `HashTable`
deben estar en `main` cuanto antes. Fecha límite de todo: 3 de diciembre, 23:59 (también es el pitch). Carga estimada: ~15.5 puntos.

Rama: `roman`. Archivos: `core/record.py`, `core/dynamic_array.py`, `core/hash_table.py`,
`core/trie.py`, `engine.py`, `tests/test_record.py`, `test_dynamic_array.py`,
`test_hash_table.py`, `test_trie.py`, `test_engine.py`.

Reutiliza: el lector y `linear_scan` de la Activity 12; nodos con `next` de las
Activities 4 y 5.

## Prioridad 1: ya (bloquea a los demás)

- [ ] **`Record` + `load_records(path, limit)`** en `core/record.py`.
  - Amplía el lector de la Activity 12: `CPdescarga.txt`, codificación latin-1,
    separado por `|`, salta el aviso legal y el encabezado.
  - 8 atributos: `cp`, `neighborhood` (colonia), `settlement_type`, `municipality`,
    `state`, `city`, `zone`, `office` (c_oficina; Gabriel la necesita para el grafo).
  - `cp` como texto de 5 dígitos (`"06700"`).
  - `limit`: 1,000 / 10,000 / 50,000 / `None` (todos). Regresa un `DynamicArray`.
  - Filas mal formadas: `try/except`, contarlas y no tronar (ronda sorpresa).
- [ ] **`DynamicArray`** en `core/dynamic_array.py`.
  - Arreglo que duplica su capacidad al llenarse: `append` amortizado O(1), `get(i)` O(1).
  - También `size()`, `__len__`, `__getitem__` y que se pueda recorrer: los sorts y el
    `heapify` de Felipe leen con `len(data)` y `data[i]`.
  - Para el reporte: se elige sobre la lista enlazada porque los sorts y el muestreo
    necesitan acceso por índice.
- [ ] **`HashTable`** con encadenamiento separado en `core/hash_table.py`.
  - Cada cubeta es una lista enlazada de nodos `(key, value, next)` como en la Activity 4.
  - Función hash polinomial propia sobre el texto; rehash al pasar factor de carga 0.75.
  - `put(key, value)`, `get(key)` → lista de registros o `[]` (un CP tiene varias colonias).
  - Genérica (cualquier clave de texto): sirve para CP, municipio → índice del grafo,
    conteos del Top-K y nuevas consultas de la ronda sorpresa.
  - **`items()`** para recorrer todos los pares: Felipe arma con eso los conteos
    `(número de colonias, municipio)` del Top-K.
  - Para el reporte: longitud máxima y promedio de las cadenas.
- [ ] Tests: CP existente, inexistente, colisiones forzadas (tabla de tamaño 2), rehash.

## Prioridad 2

- [ ] **`Trie`** para autocompletar por colonia en `core/trie.py`.
  - Normaliza a minúsculas sin acentos.
  - Hijos de cada nodo como "primer hijo, siguiente hermano" (dos apuntadores), no un
    arreglo de 27+ casillas: con ~145,000 nombres el arreglo gastaría cientos de MB.
  - `insert(name, record)`, `autocomplete(prefix, k)`: baja al nodo del prefijo y recorre
    con una pila propia hasta juntar k resultados.
- [ ] Un solo **`normalize()`** para CP y nombres (ceros a la izquierda, acentos,
      espacios, mayúsculas), usado por hash, trie y fuzzy.
- [ ] Tests del trie: prefijo vacío, sin resultados, con acentos (`"Mérida"` = `"merida"`).
- [ ] Revisar y unir el PR #1 de Felipe si no se ha hecho.

## Prioridad 3

- [ ] **`Engine`** (fachada) en `engine.py`: construye todos los índices una vez y expone
      `search_cp`, `range_cp`, `autocomplete`, `top_k`, `reachable`, `route`. La demo y el
      historial de Gabriel solo hablan con `Engine`. Que se pueda agregar un índice nuevo
      en una línea (ronda sorpresa: consulta por ciudad, estado, tipo de asentamiento).
      - `range_cp` usa el `AVLTree` de Felipe; `top_k` usa `top_municipalities`.
- [ ] **Booster: búsqueda fuzzy.** Distancia de edición (Levenshtein) con programación
      dinámica, podada con el trie: se baja por el trie llevando una fila de la matriz por
      nodo y se corta la rama cuando el mínimo de la fila supera la tolerancia (1 o 2).
      Medir: fuzzy podado contra comparar con todos los nombres.
- [ ] Tests fuzzy: `"Garcis"` → `"Garcia"`.
- [ ] **Su parte del benchmark** (conecta con el arnés de Gabriel): búsqueda exacta (hash vs
      recorrido lineal) y autocompletar (trie vs recorrer todo comparando el inicio).

## Prioridad 4: para la entrega y el pitch (3 de diciembre)

- [ ] **Coordina:** README (instalar, correr, correr tests) y AI log completos.
- [ ] Su sección del reporte (~1.5 págs.) y sus filas de la tabla de complejidad → a Felipe.
- [ ] Slides 1 (el problema: escanear 150,000 filas por consulta), 2 (arquitectura del
      motor, un diagrama de módulos) y 3 (búsqueda: hash, trie y fuzzy) → a Gabriel.
- [ ] Política de duplicados escrita en el README (guardar todos o deduplicar por CP +
      colonia), con un test de filas repetidas.
- [ ] Defensa individual: hash table (colisiones, factor de carga) o trie.
- [ ] Ensayo de ronda sorpresa: preparar un archivo "misterioso" para un compañero.

## Ronda sorpresa: le toca

Valores sucios, duplicados (con Felipe) y nuevo tipo de consulta.
