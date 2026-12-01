"""Grafo de municipios: BFS por saltos y Dijkstra (Gabriel).

    add_node(name)              O(1) promedio (HashTable)
    add_edge(a, b, weight)      O(grado(a)) para no repetir la arista
    bfs_hops(start, n)          O(V + E)
    shortest_path(start, end)   O((V + E) log V) con el MinHeap de Felipe

Nodo = municipio, con nombre "municipio, estado" (hay municipios con el mismo
nombre en varios estados). La búsqueda pasa por normalize(): "merida, yucatan"
encuentra "Mérida, Yucatán", pero se muestra el nombre original.

Arista (decisión del equipo, ver benchmark/explore_edges.py): dos municipios
están unidos si comparten oficina postal (c_oficina) o el prefijo de 3 dígitos
del CP. Peso = |CP mediano de uno − CP mediano del otro|, donde el CP mediano
es la mediana baja de los CP distintos del municipio. Es una distancia entre
códigos postales, no en kilómetros, y entre estados no sirve (las dos primeras
cifras del CP dependen del estado).

Sin dict, set, heapq ni deque:
- nombre normalizado -> índice del nodo: HashTable de Román.
- lista de adyacencia: DynamicArray de Román con un objeto por nodo cuyo
  atributo head apunta a una lista enlazada de aristas (to, weight, next).
  DynamicArray no permite reasignar una casilla; por eso se modifica el
  objeto y no la casilla.
- distancias, padres y niveles: arreglos [None] * V.
- BFS con una cola enlazada propia; Dijkstra con el MinHeap de Felipe.
"""

from core.dynamic_array import DynamicArray
from core.hash_table import HashTable
from core.heap import MinHeap
from core.sorts import merge_sort
from core.text import normalize


class EdgeNode:
    """Una arista en la lista enlazada de su nodo de origen."""
    __slots__ = ("to", "weight", "next")

    def __init__(self, to, weight, next_edge):
        self.to = to
        self.weight = weight
        self.next = next_edge


class AdjacencyList:
    """Cabeza de la lista de aristas de un nodo."""
    __slots__ = ("head", "degree")

    def __init__(self):
        self.head = None
        self.degree = 0


class QueueNode:
    __slots__ = ("value", "next")

    def __init__(self, value):
        self.value = value
        self.next = None


class LinkedQueue:
    """Cola FIFO con lista enlazada (frente y final): enqueue y dequeue O(1).
    La de la actividad 6 hacía pop(0) sobre una lista, que cuesta O(n)."""

    def __init__(self):
        self.front = None
        self.rear = None
        self._size = 0

    def is_empty(self):
        return self.front is None

    def enqueue(self, value):
        node = QueueNode(value)
        if self.rear is None:
            self.front = node
        else:
            self.rear.next = node
        self.rear = node
        self._size += 1

    def dequeue(self):
        """Saca el del frente, o None si la cola está vacía."""
        if self.front is None:
            return None
        node = self.front
        self.front = node.next
        if self.front is None:
            self.rear = None
        self._size -= 1
        return node.value

    def size(self):
        return self._size


class Graph:
    """Grafo no dirigido con pesos no negativos."""

    def __init__(self):
        self._index = HashTable()        # nombre normalizado -> [índice]
        self._names = DynamicArray()     # índice -> nombre original
        self._adjacency = DynamicArray() # índice -> AdjacencyList
        self._edges = 0

    # ------------------------------------------------------------------
    # Nodos y aristas
    # ------------------------------------------------------------------
    def node_count(self):
        return len(self._names)

    def edge_count(self):
        return self._edges

    def index_of(self, name):
        """Índice del nodo, o None si no existe. HashTable es multimapa
        (get regresa una lista), pero add_node consulta antes de insertar,
        así que cada nombre tiene a lo más un índice."""
        found = self._index.get(normalize(name))
        return found[0] if found else None

    def name_of(self, index):
        """Nombre del nodo, o None si index no es un índice válido (no
        entero, bool, negativo o fuera de rango: -1 no debe dar el último)."""
        if isinstance(index, bool) or not isinstance(index, int):
            return None
        if index < 0 or index >= len(self._names):
            return None
        return self._names[index]

    def add_node(self, name):
        """Agrega el nodo si no existe y regresa su índice."""
        index = self.index_of(name)
        if index is not None:
            return index
        index = len(self._names)
        self._index.put(normalize(name), index)
        self._names.append(name)
        self._adjacency.append(AdjacencyList())
        return index

    def _find_edge(self, a, b):
        edge = self._adjacency[a].head
        while edge is not None:
            if edge.to == b:
                return edge
            edge = edge.next
        return None

    def _link(self, a, b, weight):
        adjacency = self._adjacency[a]
        adjacency.head = EdgeNode(b, weight, adjacency.head)
        adjacency.degree += 1

    def add_edge(self, a, b, weight):
        """Une a y b (los crea si no existen). Si la arista ya existe se queda
        una sola, con el menor de los pesos. Regresa True si la arista es
        nueva. Un lazo (a == b) no se agrega: no cambia ninguna ruta."""
        if weight < 0:
            raise ValueError("Dijkstra no admite pesos negativos")
        return self._add_edge_by_index(self.add_node(a), self.add_node(b), weight)

    def _add_edge_by_index(self, i, j, weight):
        if i == j:
            return False
        existing = self._find_edge(i, j)
        if existing is not None:
            if weight < existing.weight:
                existing.weight = weight
                self._find_edge(j, i).weight = weight
            return False
        self._link(i, j, weight)
        self._link(j, i, weight)
        self._edges += 1
        return True

    def neighbors(self, name):
        """[(vecino, peso)] o [] si el nodo no existe."""
        index = self.index_of(name)
        if index is None:
            return []
        out = []
        edge = self._adjacency[index].head
        while edge is not None:
            out.append((self._names[edge.to], edge.weight))
            edge = edge.next
        return out

    def degree(self, name):
        index = self.index_of(name)
        return 0 if index is None else self._adjacency[index].degree

    # ------------------------------------------------------------------
    # BFS por saltos
    # ------------------------------------------------------------------
    def bfs_hops(self, start, n):
        """[(municipio, saltos)] de todos los nodos a n saltos o menos de
        start, en orden BFS (start va primero, con 0 saltos). [] si start no
        existe, si n no es un entero (None, 1.5, "2", True) o si n < 0.

        Cada nodo entra a la cola una sola vez (se marca su nivel al
        encolarlo), así que es O(V + E); los arreglos cuestan O(V)."""
        if isinstance(n, bool) or not isinstance(n, int):
            return []           # bool es subclase de int: se descarta aparte
        source = self.index_of(start)
        if source is None or n < 0:
            return []
        level = [None] * len(self._names)
        level[source] = 0
        queue = LinkedQueue()
        queue.enqueue(source)
        out = []
        while not queue.is_empty():
            node = queue.dequeue()
            out.append((self._names[node], level[node]))
            if level[node] == n:
                continue        # no se expande más allá del nivel n
            edge = self._adjacency[node].head
            while edge is not None:
                if level[edge.to] is None:
                    level[edge.to] = level[node] + 1
                    queue.enqueue(edge.to)
                edge = edge.next
        return out

    # ------------------------------------------------------------------
    # Dijkstra
    # ------------------------------------------------------------------
    def shortest_path(self, start, end):
        """(distancia, [municipios de start a end]) o None si alguno no
        existe o no hay camino. De un nodo a sí mismo: (0, [start]).

        El MinHeap no tiene decrease-key: cuando se mejora una distancia se
        mete otra entrada y la vieja se descarta al salir (si su distancia
        ya es mayor que la conocida). El heap llega a tener O(E) entradas,
        así que cada push y pop cuesta O(log E). Como E ≤ V², log E ≤ 2 log V:
        O((V + E) log E) = O((V + E) log V), la cota del reporte."""
        source = self.index_of(start)
        target = self.index_of(end)
        if source is None or target is None:
            return None
        count = len(self._names)
        dist = [None] * count          # None = infinito
        parent = [None] * count
        done = [False] * count
        dist[source] = 0
        heap = MinHeap()
        heap.push(0, source)
        while True:
            top = heap.pop()
            if top is None:
                break                  # heap vacío: no se alcanza target
            d, node = top
            if done[node]:
                continue               # entrada obsoleta
            done[node] = True
            if node == target:
                break                  # su distancia ya es definitiva
            edge = self._adjacency[node].head
            while edge is not None:
                candidate = d + edge.weight
                if dist[edge.to] is None or candidate < dist[edge.to]:
                    dist[edge.to] = candidate
                    parent[edge.to] = node
                    heap.push(candidate, edge.to)
                edge = edge.next
        if not done[target]:
            return None
        # Reconstruir de end hacia start con los padres y voltear.
        backwards = []
        node = target
        while node is not None:
            backwards.append(self._names[node])
            node = parent[node]
        path = [None] * len(backwards)
        i = 0
        while i < len(backwards):
            path[i] = backwards[len(backwards) - 1 - i]
            i += 1
        return dist[target], path


# ----------------------------------------------------------------------
# Construcción con el catálogo
# ----------------------------------------------------------------------
def municipality_key(record):
    return "%s, %s" % (record.municipality, record.state)


def _distinct_sorted(values):
    """merge_sort de Felipe y luego quitar repetidos vecinos: O(m log m)."""
    ordered = merge_sort(values)
    out = []
    for value in ordered:
        if not out or out[len(out) - 1] != value:
            out.append(value)
    return out


def lower_median(values):
    """Mediana baja de una lista ya ordenada: con un número par de valores
    se toma el menor de los dos centrales, así el peso es entero."""
    if not values:
        return None
    return values[(len(values) - 1) // 2]


def build_municipality_graph(records):
    """Grafo con un nodo por municipio y aristas por oficina o prefijo
    compartidos. Regresa el Graph.

    Pasos (M = municipios, R = registros, g = tamaño de un grupo):
    1. Una pasada por los registros: CP de cada municipio, y municipios de
       cada oficina y de cada prefijo, en tres HashTable. O(R).
    2. CP mediano de cada municipio: ordenar sus CP distintos. O(R log R).
    3. Cada grupo de g municipios distintos aporta sus g(g − 1)/2 pares;
       add_edge descarta el par si ya existe (comparten varias oficinas, u
       oficina y prefijo a la vez)."""
    graph = Graph()
    cps = HashTable()
    by_office = HashTable()
    by_prefix = HashTable()
    for r in records:
        index = graph.add_node(municipality_key(r))
        cps.put(index, r.cp)            # la HashTable guarda la clave como texto
        if r.office:
            by_office.put(r.office, index)
        by_prefix.put(r.cp[:3], index)

    medians = [None] * graph.node_count()
    for index, values in cps.items():
        medians[int(index)] = int(lower_median(_distinct_sorted(values)))

    for table in (by_office, by_prefix):
        for _, members in table.items():
            group = _distinct_sorted(members)
            for i in range(len(group)):
                for j in range(i + 1, len(group)):
                    a, b = group[i], group[j]
                    graph._add_edge_by_index(a, b, abs(medians[a] - medians[b]))
    return graph
