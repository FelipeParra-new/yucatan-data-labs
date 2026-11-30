"""Historial de consultas y cola de lotes (Gabriel, módulo D).

QueryHistory: dos pilas enlazadas, deshacer y rehacer. Una consulta nueva
vacía la pila de rehacer (lo que se había deshecho ya no se puede rehacer).
undo y redo con la pila vacía regresan None; no truenan.

BatchQueue: la cola de la Activity 6. process_all la vacía en orden FIFO
y guarda cada resultado. Un lote vacío regresa [].

Ninguna de las dos usa list como pila o cola, ni deque, ni dict. El
resultado de process_all sí es una list de Python: es la respuesta, igual
que autocomplete del trie, no el almacén de la estructura.
"""


class QuerySnapshot:
    __slots__ = ("query", "result")

    def __init__(self, query, result):
        self.query = query
        self.result = result

    def __repr__(self):
        return "QuerySnapshot(%r, %r)" % (self.query, self.result)


class _Stack:
    class _Node:
        __slots__ = ("value", "next")

        def __init__(self, value, nxt):
            self.value = value
            self.next = nxt

    def __init__(self):
        self._top = None
        self._size = 0

    def push(self, value):
        self._top = _Stack._Node(value, self._top)
        self._size += 1

    def pop(self):
        if self._top is None:
            return None
        value = self._top.value
        self._top = self._top.next
        self._size -= 1
        return value

    def is_empty(self):
        return self._top is None

    def __len__(self):
        return self._size


class _Queue:
    class _Node:
        __slots__ = ("value", "next")

        def __init__(self, value):
            self.value = value
            self.next = None

    def __init__(self):
        self._head = None
        self._tail = None
        self._size = 0

    def enqueue(self, value):
        node = _Queue._Node(value)
        if self._tail is None:
            self._head = node
        else:
            self._tail.next = node
        self._tail = node
        self._size += 1

    def dequeue(self):
        if self._head is None:
            return None
        node = self._head
        self._head = node.next
        if self._head is None:
            self._tail = None
        self._size -= 1
        return node.value

    def is_empty(self):
        return self._head is None

    def __len__(self):
        return self._size


class QueryHistory:
    """run ejecuta la consulta, undo regresa a la anterior, redo la rehace.

    execute(query) es la fachada (el Engine de Román, o una lambda en las
    pruebas). Si no se pasa, el resultado guardado es la consulta misma:
    el historial se puede probar sin el motor.
    """

    def __init__(self, execute=None):
        self._execute = execute
        self._undo = _Stack()
        self._redo = _Stack()
        self._current = None

    def run(self, query, execute=None):
        fn = execute if execute is not None else self._execute
        result = query if fn is None else fn(query)
        if self._current is not None:
            self._undo.push(self._current)
        self._current = QuerySnapshot(query, result)
        self._redo = _Stack()
        return result

    def undo(self):
        """Vuelve a la consulta anterior. None si la pila de deshacer está vacía."""
        if self._undo.is_empty():
            return None
        if self._current is not None:
            self._redo.push(self._current)
        self._current = self._undo.pop()
        return self._current

    def redo(self):
        """Rehace lo último deshecho. None si no hay nada que rehacer."""
        if self._redo.is_empty():
            return None
        if self._current is not None:
            self._undo.push(self._current)
        self._current = self._redo.pop()
        return self._current

    def current(self):
        return self._current


class BatchQueue:
    """Cola de consultas. process_all las corre en el orden en que entraron."""

    def __init__(self, execute=None):
        self._execute = execute
        self._queue = _Queue()

    def enqueue(self, query):
        self._queue.enqueue(query)

    def __len__(self):
        return len(self._queue)

    def process_all(self, execute=None):
        """Vacía la cola en FIFO y regresa la lista de resultados.

        Lote vacío → [].
        """
        fn = execute if execute is not None else self._execute
        out = []
        while not self._queue.is_empty():
            query = self._queue.dequeue()
            out.append(query if fn is None else fn(query))
        return out
