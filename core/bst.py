"""BST para consultas por rango de código postal (Felipe).

Cada nodo guarda un CP distinto y la cadena de registros (colonias) que
comparten ese CP. Un CP repetido no crea un nodo nuevo: el registro se
agrega al final de la cadena del nodo existente.

Todo es iterativo (sin recursión). Importa porque los CP del archivo ya
vienen ordenados: insertados en ese orden, el BST degenera en una lista
con altura ≈ n y una versión recursiva rebasaría el límite de recursión
de Python. Ese caso es justo el experimento contra el AVL.

Las claves solo necesitan poder compararse con < y >. Usen siempre el
mismo tipo: o todo str de 5 dígitos ("06700") o todo int. Con str de la
misma longitud el orden lexicográfico coincide con el numérico.

Complejidad (h = altura, k = resultados):
    insert       O(h)
    search       O(h)
    range_query  O(h + k)
    height       O(n)
    h es O(log n) si los datos llegan revueltos y O(n) si llegan ordenados.

Sin dict, set, deque, bisect ni sorted(): la pila de los recorridos es
una lista enlazada propia (_Stack).
"""


class _Stack:
    """Pila con lista enlazada: push y pop en O(1)."""

    class _Node:
        __slots__ = ("value", "next")

        def __init__(self, value, next_node):
            self.value = value
            self.next = next_node

    def __init__(self):
        self._top = None

    def push(self, value):
        self._top = _Stack._Node(value, self._top)

    def pop(self):
        if self._top is None:
            return None
        value = self._top.value
        self._top = self._top.next
        return value

    def peek(self):
        if self._top is None:
            return None
        return self._top.value

    def is_empty(self):
        return self._top is None


class _RecordLink:
    __slots__ = ("record", "next")

    def __init__(self, record):
        self.record = record
        self.next = None


class BSTNode:
    __slots__ = ("key", "first", "last", "count", "left", "right")

    def __init__(self, key, record):
        self.key = key
        link = _RecordLink(record)
        self.first = link      # cadena de registros con este CP,
        self.last = link       # en el orden en que se insertaron
        self.count = 1
        self.left = None
        self.right = None

    def add_record(self, record):
        link = _RecordLink(record)
        self.last.next = link
        self.last = link
        self.count += 1

    def records(self):
        out = []
        link = self.first
        while link is not None:
            out.append(link.record)
            link = link.next
        return out


class BinarySearchTree:
    def __init__(self):
        self.root = None
        self._nodes = 0         # CP distintos
        self._records = 0       # registros totales
        self.comparisons = 0    # comparaciones de clave hechas por insert (para el benchmark)

    # ------------------------------------------------------------------
    # Inserción y búsqueda
    # ------------------------------------------------------------------
    def insert(self, cp, record):
        """Agrega record bajo la clave cp."""
        self._records += 1
        if self.root is None:
            self.root = BSTNode(cp, record)
            self._nodes += 1
            return
        current = self.root
        while True:
            self.comparisons += 1
            if cp < current.key:
                if current.left is None:
                    current.left = BSTNode(cp, record)
                    self._nodes += 1
                    return
                current = current.left
            elif cp > current.key:
                if current.right is None:
                    current.right = BSTNode(cp, record)
                    self._nodes += 1
                    return
                current = current.right
            else:
                current.add_record(record)
                return

    def search(self, cp):
        """Registros con exactamente ese CP, o [] si no existe."""
        current = self.root
        while current is not None:
            if cp < current.key:
                current = current.left
            elif cp > current.key:
                current = current.right
            else:
                return current.records()
        return []

    def contains(self, cp):
        current = self.root
        while current is not None:
            if cp < current.key:
                current = current.left
            elif cp > current.key:
                current = current.right
            else:
                return True
        return False

    # ------------------------------------------------------------------
    # Rango
    # ------------------------------------------------------------------
    def range_query(self, low, high):
        """Registros con low <= CP <= high, ordenados por CP.

        Recorrido in-order con pila propia que poda las ramas fuera del
        rango: no baja a la izquierda si key <= low ni a la derecha si
        key >= high. Rango invertido (low > high) o árbol vacío → [].
        """
        result = []
        if self.root is None or low > high:
            return result
        stack = _Stack()
        current = self.root
        while current is not None or not stack.is_empty():
            # Bajar a la izquierda solo mientras pueda haber claves >= low.
            while current is not None:
                stack.push(current)
                current = current.left if current.key > low else None
            node = stack.pop()
            if node.key > high:
                break  # in-order: todo lo que sigue es aún mayor
            if node.key >= low:
                link = node.first
                while link is not None:
                    result.append(link.record)
                    link = link.next
            current = node.right if node.key < high else None
        return result

    # ------------------------------------------------------------------
    # Métricas
    # ------------------------------------------------------------------
    def height(self):
        """Altura en nodos: árbol vacío = 0, solo la raíz = 1."""
        if self.root is None:
            return 0
        best = 0
        stack = _Stack()
        stack.push((self.root, 1))
        while not stack.is_empty():
            node, depth = stack.pop()
            if depth > best:
                best = depth
            if node.left is not None:
                stack.push((node.left, depth + 1))
            if node.right is not None:
                stack.push((node.right, depth + 1))
        return best

    def size(self):
        """Número de registros guardados."""
        return self._records

    def key_count(self):
        """Número de CP distintos (nodos)."""
        return self._nodes

    def is_empty(self):
        return self.root is None

    def __len__(self):
        return self._records

    def keys_in_order(self):
        """Todas las claves en orden ascendente (útil para pruebas)."""
        out = []
        stack = _Stack()
        current = self.root
        while current is not None or not stack.is_empty():
            while current is not None:
                stack.push(current)
                current = current.left
            node = stack.pop()
            out.append(node.key)
            current = node.right
        return out
