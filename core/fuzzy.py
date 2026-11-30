"""Búsqueda fuzzy por distancia de edición, podada con el trie (Román).

    edit_distance(a, b)          O(|a|·|b|) tiempo, O(|b|) memoria (dos filas)
    fuzzy_search(trie, q, d, k)  baja por el trie llevando UNA fila de la matriz
                                 de Levenshtein por nodo; corta la rama cuando
                                 todo el renglón ya pasa de la tolerancia d
    fuzzy_scan(records, q, d, k) línea base: calcula la distancia contra TODOS
                                 los nombres (sin trie), para el benchmark

Idea de la poda. Levenshtein se llena con programación dinámica: celda
[i][j] = distancia entre los primeros i caracteres del nombre y los primeros
j de la consulta. Cada nodo del trie es una letra más del nombre, o sea una
fila nueva; esa fila solo depende de la fila del padre. Todos los nombres que
cuelgan de un nodo comparten esa fila, así que se calcula una vez por nodo y
no una vez por nombre.

La distancia nunca baja al añadir letras: si el mínimo de una fila ya es > d,
ninguna palabra de ese subárbol puede quedar a distancia <= d. Se corta la
rama completa. Con d = 1 o 2 se visita una fracción mínima del trie.

Todo es iterativo, con una pila explícita (una list usada con append y pop,
sin recursión). Sin sorted(): los resultados se agrupan en
cubetas por distancia (0..d) y se concatenan, así salen primero los más
parecidos y, a igual distancia, en orden alfabético.
"""

from core.text import normalize


class FuzzyStats:
    """Cuántos nodos del trie se visitaron (para medir la poda)."""

    def __init__(self):
        self.visited = 0


def edit_distance(a, b):
    """Distancia de Levenshtein (inserciones, borrados, sustituciones)."""
    n = len(a)
    m = len(b)
    previous = [0] * (m + 1)
    j = 0
    while j <= m:
        previous[j] = j
        j += 1
    i = 1
    while i <= n:
        current = [0] * (m + 1)
        current[0] = i
        j = 1
        while j <= m:
            cost = 0 if a[i - 1] == b[j - 1] else 1
            best = previous[j - 1] + cost
            if previous[j] + 1 < best:
                best = previous[j] + 1
            if current[j - 1] + 1 < best:
                best = current[j - 1] + 1
            current[j] = best
            j += 1
        previous = current
        i += 1
    return previous[m]


def _is_int(value):
    """True solo para enteros de verdad (ni 1.5, ni None, ni "1", ni True)."""
    return isinstance(value, int) and not isinstance(value, bool)


def _bad_arguments(max_dist, k):
    """Argumentos que no tienen sentido -> la búsqueda regresa [] (no truena)."""
    if not _is_int(max_dist) or max_dist < 0:
        return True
    if k is not None and (not _is_int(k) or k <= 0):
        return True
    return False


def _flatten(buckets, k):
    """Junta las cubetas (distancia 0, 1, 2, ...) en una lista de (dist, record)."""
    out = []
    d = 0
    while d < len(buckets):
        for rec in buckets[d]:
            out.append((d, rec))
            if k is not None and len(out) >= k:
                return out
        d += 1
    return out


def fuzzy_search(trie, query, max_dist, k=None, stats=None):
    """Registros cuyo nombre está a distancia <= max_dist de `query`.

    Regresa una lista de pares (distancia, record), del más parecido al menos,
    y a igual distancia en orden alfabético. k=None -> todos. Regresa [] si
    el trie está vacío, si k <= 0 o max_dist < 0, o si max_dist o k no son
    enteros (1.5, None, "1"...).
    """
    if _bad_arguments(max_dist, k):
        return []
    q = normalize(query)
    m = len(q)

    buckets = [None] * (max_dist + 1)
    d = 0
    while d <= max_dist:
        buckets[d] = []
        d += 1

    first_row = [0] * (m + 1)
    j = 0
    while j <= m:
        first_row[j] = j
        j += 1

    # Pila de (nodo, fila del padre). Se apila el hermano con la misma fila
    # del padre y el primer hijo con la fila recién calculada.
    stack = []
    if trie.root.first_child is not None:
        stack.append((trie.root.first_child, first_row))
    while len(stack) > 0:
        node, parent_row = stack.pop()
        if stats is not None:
            stats.visited += 1
        if node.next_sibling is not None:
            stack.append((node.next_sibling, parent_row))

        # Fila de este nodo a partir de la del padre.
        row = [0] * (m + 1)
        row[0] = parent_row[0] + 1
        row_min = row[0]
        j = 1
        while j <= m:
            cost = 0 if q[j - 1] == node.char else 1
            best = parent_row[j - 1] + cost
            if parent_row[j] + 1 < best:
                best = parent_row[j] + 1
            if row[j - 1] + 1 < best:
                best = row[j - 1] + 1
            row[j] = best
            if best < row_min:
                row_min = best
            j += 1

        if node.records is not None and row[m] <= max_dist:
            bucket = buckets[row[m]]
            for rec in node.records:
                bucket.append(rec)

        # Poda: si todo el renglón supera la tolerancia, el subárbol no sirve.
        if row_min <= max_dist and node.first_child is not None:
            stack.append((node.first_child, row))

    return _flatten(buckets, k)


def fuzzy_scan(records, query, max_dist, k=None):
    """Línea base sin trie: edit_distance contra el nombre de cada registro.

    Mismo formato de salida que fuzzy_search, pero a igual distancia los
    registros salen en el orden del archivo, no alfabético.
    """
    if _bad_arguments(max_dist, k):
        return []
    q = normalize(query)
    buckets = [None] * (max_dist + 1)
    d = 0
    while d <= max_dist:
        buckets[d] = []
        d += 1
    i = 0
    n = len(records)
    while i < n:
        rec = records[i]
        name = normalize(rec.neighborhood)
        if name != "":
            dist = edit_distance(name, q)
            if dist <= max_dist:
                buckets[dist].append(rec)
        i += 1
    return _flatten(buckets, k)
