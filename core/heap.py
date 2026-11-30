"""MinHeap propio (Felipe).

Montículo binario mínimo guardado en un arreglo de tamaño fijo que se
duplica al llenarse. No usa heapq, sorted(), dict ni append: el arreglo
de respaldo es [None] * capacidad y se copia a mano al crecer.

Para el nodo en la posición i:
    padre       = (i - 1) // 2
    hijo izq.   = 2 * i + 1
    hijo der.   = 2 * i + 2

Complejidad:
    push   O(log n)  (amortizado, por el crecimiento del arreglo)
    pop    O(log n)
    peek   O(1)
    size   O(1)
    heapify O(n)

Lo usan: heap_sort, Top-K (Felipe) y Dijkstra (Gabriel).
"""


def default_compare(a, b):
    """Compara prioridades: -1 si a < b, 0 si son iguales, 1 si a > b."""
    if a < b:
        return -1
    if a > b:
        return 1
    return 0


class MinHeap:
    """Montículo mínimo de pares (priority, value).

    Solo se comparan las prioridades, nunca los valores, así que value
    puede ser cualquier cosa (un Record, un índice de municipio, etc.).

    compare(a, b) es opcional y recibe dos prioridades; regresa -1, 0 o 1.
    Sirve para ordenar por varias claves (por ejemplo, municipio y colonia)
    o para invertir el orden y obtener un heap máximo.
    """

    INITIAL_CAPACITY = 8

    def __init__(self, compare=None, capacity=INITIAL_CAPACITY):
        self._compare = compare if compare is not None else default_compare
        if capacity < 1:
            capacity = 1
        self._priorities = [None] * capacity
        self._values = [None] * capacity
        self._size = 0

    # ------------------------------------------------------------------
    # Operaciones públicas
    # ------------------------------------------------------------------
    def push(self, priority, value=None):
        """Inserta value con la prioridad dada."""
        if self._size == len(self._priorities):
            self._grow()
        self._priorities[self._size] = priority
        self._values[self._size] = value
        self._size += 1
        self._sift_up(self._size - 1)

    def pop(self):
        """Saca y regresa (priority, value) con la prioridad mínima.

        Regresa None si el heap está vacío.
        """
        if self._size == 0:
            return None
        top = (self._priorities[0], self._values[0])
        last = self._size - 1
        self._priorities[0] = self._priorities[last]
        self._values[0] = self._values[last]
        self._priorities[last] = None
        self._values[last] = None
        self._size -= 1
        if self._size > 0:
            self._sift_down(0)
        return top

    def peek(self):
        """Regresa (priority, value) mínimo sin sacarlo, o None si está vacío."""
        if self._size == 0:
            return None
        return (self._priorities[0], self._values[0])

    def size(self):
        return self._size

    def is_empty(self):
        return self._size == 0

    def __len__(self):
        return self._size

    @classmethod
    def heapify(cls, priorities, values=None, compare=None):
        """Construye un heap en O(n) a partir de una secuencia de prioridades.

        values es opcional; si se da, debe tener la misma longitud que
        priorities. Se recorre con índices, así que sirve con una list o
        con cualquier objeto que tenga len() y acceso por índice
        (como el DynamicArray de Román).
        """
        n = len(priorities)
        heap = cls(compare=compare, capacity=n if n > 0 else cls.INITIAL_CAPACITY)
        i = 0
        while i < n:
            heap._priorities[i] = priorities[i]
            heap._values[i] = values[i] if values is not None else None
            i += 1
        heap._size = n
        # Desde el último padre hasta la raíz.
        i = n // 2 - 1
        while i >= 0:
            heap._sift_down(i)
            i -= 1
        return heap

    # ------------------------------------------------------------------
    # Auxiliares internos
    # ------------------------------------------------------------------
    def _less(self, i, j):
        return self._compare(self._priorities[i], self._priorities[j]) < 0

    def _swap(self, i, j):
        self._priorities[i], self._priorities[j] = self._priorities[j], self._priorities[i]
        self._values[i], self._values[j] = self._values[j], self._values[i]

    def _sift_up(self, i):
        while i > 0:
            parent = (i - 1) // 2
            if self._less(i, parent):
                self._swap(i, parent)
                i = parent
            else:
                break

    def _sift_down(self, i):
        while True:
            left = 2 * i + 1
            right = left + 1
            smallest = i
            if left < self._size and self._less(left, smallest):
                smallest = left
            if right < self._size and self._less(right, smallest):
                smallest = right
            if smallest == i:
                break
            self._swap(i, smallest)
            i = smallest

    def _grow(self):
        """Duplica la capacidad copiando a mano (append amortizado O(1))."""
        new_capacity = len(self._priorities) * 2
        new_priorities = [None] * new_capacity
        new_values = [None] * new_capacity
        i = 0
        while i < self._size:
            new_priorities[i] = self._priorities[i]
            new_values[i] = self._values[i]
            i += 1
        self._priorities = new_priorities
        self._values = new_values
