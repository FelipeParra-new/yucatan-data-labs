"""Arreglo dinámico (Román).

    append   O(1) amortizado   (O(n) solo cuando se llena y hay que crecer)
    get(i)   O(1)
    size()   O(1)

Por qué un arreglo y no una lista enlazada: los sorts, el heapify y el
muestreo del benchmark necesitan acceso por índice en O(1); en una lista
enlazada llegar al elemento i cuesta O(i).

El respaldo es un arreglo de tamaño fijo ([None] * capacidad). Al llenarse se
pide uno del doble de capacidad y se copian a mano los elementos. Duplicar
(y no sumar una constante) es lo que hace el append amortizado O(1): copiar
n elementos cada vez que el tamaño llega a una potencia de 2 suma
n + n/2 + n/4 + ... < 2n copias en total, o sea menos de 2 copias por append.
"""

INITIAL_CAPACITY = 8


class DynamicArray:
    def __init__(self, capacity=INITIAL_CAPACITY):
        if capacity < 1:
            capacity = 1
        self._data = [None] * capacity
        self._size = 0

    def append(self, value):
        if self._size == len(self._data):
            self._grow()
        self._data[self._size] = value
        self._size += 1

    def _grow(self):
        new_data = [None] * (len(self._data) * 2)
        i = 0
        while i < self._size:
            new_data[i] = self._data[i]
            i += 1
        self._data = new_data

    def get(self, index):
        """Elemento en `index`, o None si el índice no existe (nunca truena)."""
        if index < 0 or index >= self._size:
            return None
        return self._data[index]

    def size(self):
        return self._size

    def capacity(self):
        return len(self._data)

    # Protocolo de secuencia: los sorts y heapify de Felipe leen con
    # len(data) y data[i].
    def __len__(self):
        return self._size

    def __getitem__(self, index):
        # Aquí sí IndexError: es lo que Python espera de data[i], y es lo que
        # deja que un `for` termine solo.
        if index < 0 or index >= self._size:
            raise IndexError("índice fuera de rango")
        return self._data[index]

    def __iter__(self):
        i = 0
        while i < self._size:
            yield self._data[i]
            i += 1
