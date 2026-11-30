"""Trie para autocompletar por nombre de colonia (Román).

    insert(name, record)        O(L · σ)      L = largo del nombre, σ = hijos por nodo
    autocomplete(prefix, k)     O(P · σ + m)  P = largo del prefijo, m = nodos visitados

Los hijos de cada nodo NO van en un arreglo de 27+ casillas: cada nodo guarda
un apuntador a su primer hijo (`first_child`) y otro a su siguiente hermano
(`next_sibling`). Con ~145,000 nombres, un arreglo por nodo gastaría cientos
de MB en casillas vacías; así cada nodo cuesta solo sus dos apuntadores.
El precio es que para bajar un nivel se recorre la lista de hermanos (σ pasos
en el peor caso, y en la práctica σ es pequeño) en vez de indexar directo.

Los hermanos se mantienen ordenados por carácter. Eso hace que los resultados
del autocompletado salgan en orden alfabético sin ordenar nada después.

Los nombres se pasan por normalize() (minúsculas, sin acentos, espacios
colapsados): "Mérida" y "merida" son la misma ruta del trie.

Todo es iterativo (sin recursión): un nombre largo o un trie profundo no
puede reventar el límite de recursión de Python.
"""

from core.text import normalize


class TrieNode:
    __slots__ = ("char", "first_child", "next_sibling", "records")

    def __init__(self, char):
        self.char = char
        self.first_child = None
        self.next_sibling = None
        self.records = None  # None = aquí no termina ningún nombre


class Trie:
    def __init__(self):
        self.root = TrieNode("")
        self._nodes = 1       # contando la raíz
        self._words = 0       # nombres distintos guardados
        self._records = 0     # registros guardados (varios por nombre)

    # ------------------------------------------------------------------
    # Inserción
    # ------------------------------------------------------------------
    def insert(self, name, record):
        """Guarda `record` bajo `name`. Un nombre vacío (tras normalizar) se ignora."""
        text = normalize(name)
        if text == "":
            return
        node = self.root
        for ch in text:
            node = self._child_or_create(node, ch)
        if node.records is None:
            node.records = []
            self._words += 1
        node.records.append(record)
        self._records += 1

    def _child_or_create(self, parent, ch):
        """Hijo de `parent` con carácter `ch`; lo crea (en su lugar ordenado) si no existe."""
        previous = None
        current = parent.first_child
        while current is not None and current.char < ch:
            previous = current
            current = current.next_sibling
        if current is not None and current.char == ch:
            return current
        node = TrieNode(ch)
        node.next_sibling = current
        if previous is None:
            parent.first_child = node
        else:
            previous.next_sibling = node
        self._nodes += 1
        return node

    # ------------------------------------------------------------------
    # Búsqueda
    # ------------------------------------------------------------------
    def _find(self, text):
        """Nodo donde termina `text`, o None si ese camino no existe."""
        node = self.root
        for ch in text:
            current = node.first_child
            while current is not None and current.char < ch:
                current = current.next_sibling
            if current is None or current.char != ch:
                return None
            node = current
        return node

    def autocomplete(self, prefix, k):
        """Hasta `k` registros cuyo nombre empieza con `prefix`, en orden alfabético.

        Prefijo vacío -> los primeros k del trie. Sin coincidencias, k <= 0 o
        trie vacío -> []. Un nombre con varios registros (misma colonia en
        distintos CP) aporta un resultado por registro.
        """
        results = []
        if k <= 0:
            return results
        start = self._find(normalize(prefix))
        if start is None:
            return results

        # Primero el propio nodo del prefijo (el nombre más corto va antes).
        if start.records is not None:
            for rec in start.records:
                results.append(rec)
                if len(results) >= k:
                    return results

        # Recorrido en preorden con pila propia. Apilar primero el hermano y
        # luego el hijo hace que el hijo salga antes: baja por la rama de menor
        # carácter y regresa por los hermanos. La pila guarda a lo más un
        # hermano pendiente por nivel (≈ la profundidad del trie). Se corta
        # apenas se junten k resultados.
        stack = []
        if start.first_child is not None:
            stack.append(start.first_child)
        while len(stack) > 0:
            node = stack.pop()
            if node.next_sibling is not None:
                stack.append(node.next_sibling)
            if node.records is not None:
                for rec in node.records:
                    results.append(rec)
                    if len(results) >= k:
                        return results
            if node.first_child is not None:
                stack.append(node.first_child)
        return results

    # ------------------------------------------------------------------
    # Estadísticas (para el reporte: memoria del trie)
    # ------------------------------------------------------------------
    def node_count(self):
        return self._nodes

    def word_count(self):
        return self._words

    def record_count(self):
        return self._records
