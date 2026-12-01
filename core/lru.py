"""LRU delante de una consulta (Gabriel, nivel 3, opcional).

Lista doblemente enlazada (Activity 5) + HashTable de Román. La cabeza es
lo recién usado; la cola es lo que se desaloja. get y put son O(1)
esperado: el hash encuentra el nodo y la lista lo mueve con cuatro
apuntadores.

None como resultado de get significa "no estaba", no un valor guardado.
No guardes None: un acierto con valor None no se distingue del fallo.
Listas vacías sí se pueden guardar (una búsqueda sin colonias).

hit_rate = aciertos / (aciertos + fallos). Con consultas uniformes sale
baja y no dice nada; el benchmark arma una corriente con pocas claves
muy repetidas y muchas raras, semilla 26.
"""

from core.hash_table import HashTable


class _Node:
    __slots__ = ("key", "value", "prev", "next")

    def __init__(self, key, value):
        self.key = key
        self.value = value
        self.prev = None
        self.next = None


class LRUCache:
    def __init__(self, capacity):
        """capacity es un entero >= 0. El 0 se permite: put no guarda nada.

        bool es subclase de int, así que True y False se rechazan aparte
        (True no es capacidad 1). Cualquier otro tipo, o un entero negativo,
        lanza ValueError.
        """
        if isinstance(capacity, bool) or not isinstance(capacity, int) or capacity < 0:
            raise ValueError("la capacidad tiene que ser un entero >= 0")
        self.capacity = capacity
        self._map = HashTable()
        self._head = _Node(None, None)
        self._tail = _Node(None, None)
        self._head.next = self._tail
        self._tail.prev = self._head
        self._size = 0
        self.hits = 0
        self.misses = 0

    def get(self, key):
        found = self._map.get(key)
        if not found:
            self.misses += 1
            return None
        node = found[0]
        self._detach(node)
        self._attach_front(node)
        self.hits += 1
        return node.value

    def put(self, key, value):
        """Inserta o reemplaza. Capacidad 0 no guarda nada.

        put de la HashTable agrega otro valor a la misma clave, así que
        reemplazar es delete y luego put. delete regresa una copia de los
        valores, o None si la clave no estaba.
        """
        if self.capacity <= 0:
            return
        removed = self._map.delete(key)
        if removed is not None:
            node = removed[0]
            node.value = value
            self._detach(node)
            self._attach_front(node)
            self._map.put(key, node)
            return
        if self._size >= self.capacity:
            self._evict()
        node = _Node(str(key), value)
        self._map.put(key, node)
        self._attach_front(node)
        self._size += 1

    def hit_rate(self):
        total = self.hits + self.misses
        if total == 0:
            return 0.0
        return self.hits / total

    def __len__(self):
        return self._size

    def _evict(self):
        victim = self._tail.prev
        if victim is self._head:
            return
        self._detach(victim)
        self._map.delete(victim.key)
        # El nodo ya salió de la lista. _size baja aunque delete regrese
        # None: si no, el contador queda por encima de los nodos enlazados.
        self._size -= 1

    def _detach(self, node):
        node.prev.next = node.next
        node.next.prev = node.prev

    def _attach_front(self, node):
        node.prev = self._head
        node.next = self._head.next
        self._head.next.prev = node
        self._head.next = node
