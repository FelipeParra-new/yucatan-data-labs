"""Grafo de municipios y rutas de reparto (Gabriel).

Nodo = "municipio, estado". El nombre solo no alcanza: en el catálogo hay
2,337 nombres para 2,478 municipios (Benito Juárez está en más de un estado).

Arista (decisión con el archivo completo, noviembre 2026): dos municipios
quedan unidos si comparten oficina postal (`office` / c_oficina). La misma
oficina reparte en ambos, así que hay una ruta de reparto real. El conteo
salió holgado, no "muy pocas":

    oficinas                        1,199
    oficinas con 2+ municipios        559
    municipios unidos por una de esas 2,102 de 2,478
    aristas (pares únicos)            unas 9 mil, antes de quitar repetidos

Por eso el plan A se queda. El plan B (mismo prefijo de 3 dígitos del CP)
está escrito y se usa solo si una carga nueva baja de MIN_SHARED_OFFICES.

Peso = |CP mediano de A − CP mediano de B|. Supuesto, para el reporte: los
CP cercanos en número suelen caer en la misma zona de reparto. No es
distancia en kilómetros. El mediano es el elemento en la posición (n − 1) // 2
después de ordenar, así el peso se queda entero. Si dos municipios comparten
varias oficinas, se conserva el peso menor.

Sin dict, set, heapq ni deque:
    el índice nombre → posición es la HashTable de Román
    la lista de adyacencia es un DynamicArray de listas enlazadas (to, weight, next)
    la cola del BFS es una lista enlazada propia
    Dijkstra usa el MinHeap de Felipe

    bfs_hops(start, n)        O(V + E) hasta el nivel n; [] si el municipio no existe
    shortest_path(start, end) O((V + E) log V); None si no hay camino
"""

from core.dynamic_array import DynamicArray
from core.hash_table import HashTable
from core.heap import MinHeap

# Por debajo de esto el plan A no arma una red (el enunciado pide plan B).
# En el catálogo real hay 559 oficinas compartidas, muy por encima.
MIN_SHARED_OFFICES = 30


class Edge:
    __slots__ = ("to", "weight", "next")

    def __init__(self, to, weight):
        self.to = to
        self.weight = weight
        self.next = None


class _Adj:
    """Cabeza de la lista de aristas de un nodo. Vive dentro del DynamicArray
    para poder cambiar `head` sin reemplazar la casilla (el arreglo de Román
    no tiene asignación por índice)."""

    __slots__ = ("head",)

    def __init__(self):
        self.head = None


class _Queue:
    """Cola FIFO con lista enlazada. enqueue y dequeue en O(1)."""

    class _Node:
        __slots__ = ("value", "next")

        def __init__(self, value):
            self.value = value
            self.next = None

    def __init__(self):
        self._head = None
        self._tail = None

    def enqueue(self, value):
        node = _Queue._Node(value)
        if self._tail is None:
            self._head = node
            self._tail = node
        else:
            self._tail.next = node
            self._tail = node

    def dequeue(self):
        if self._head is None:
            return None
        node = self._head
        self._head = node.next
        if self._head is None:
            self._tail = None
        return node.value

    def is_empty(self):
        return self._head is None


class Route:
    """Camino reconstruido por Dijkstra."""

    __slots__ = ("nodes", "distance")

    def __init__(self, nodes, distance):
        self.nodes = nodes
        self.distance = distance

    def __repr__(self):
        return "Route(%s, %s)" % (self.nodes, self.distance)


class BuildReport:
    """Qué estrategia se usó y qué tamaño quedó el grafo. Va al reporte."""

    def __init__(self):
        self.strategy = ""
        self.records = 0
        self.skipped = 0
        self.nodes = 0
        self.edges = 0
        self.isolated = 0
        self.offices = 0
        self.offices_shared = 0
        self.note = ""


class Graph:
    def __init__(self):
        self._names = DynamicArray()
        self._index = HashTable()
        self._adj = DynamicArray()
        self._edges = 0
        self.report = None

    def node_count(self):
        return self._names.size()

    def edge_count(self):
        return self._edges

    def index_of(self, name):
        """Posición del municipio, o None si no está."""
        if name is None:
            return None
        found = self._index.get(name)
        if not found:
            return None
        return found[0]

    def name_of(self, index):
        return self._names.get(index)

    def add_node(self, name):
        """Crea el nodo si no existe y regresa su índice."""
        name = str(name)
        existing = self.index_of(name)
        if existing is not None:
            return existing
        index = self._names.size()
        self._names.append(name)
        self._adj.append(_Adj())
        self._index.put(name, index)
        return index

    def add_edge(self, a, b, weight):
        """Arista no dirigida. Un lazo (a == b) no se guarda.

        Si la arista ya existe, se queda el peso menor. Crea los nodos
        que falten. weight negativo no se usa en este proyecto; si llega,
        se guarda igual y Dijkstra deja de ser correcto: el reporte declara
        pesos ≥ 0.
        """
        ia = self.add_node(a)
        ib = self.add_node(b)
        if ia == ib:
            return
        self._connect(ia, ib, weight)

    def _connect(self, ia, ib, weight):
        created = self._upsert(ia, ib, weight)
        self._upsert(ib, ia, weight)
        if created:
            self._edges += 1

    def _upsert(self, src, dst, weight):
        """Inserta src → dst o baja el peso si ya estaba. True si es nueva."""
        edge = self._adj.get(src).head
        while edge is not None:
            if edge.to == dst:
                if weight < edge.weight:
                    edge.weight = weight
                return False
            edge = edge.next
        node = Edge(dst, weight)
        node.next = self._adj.get(src).head
        self._adj.get(src).head = node
        return True

    def bfs_hops(self, start, n):
        """Municipios a los que se llega en a lo más `n` aristas, en orden BFS.

        n = 0 regresa solo el origen. n mayor que el diámetro regresa todo
        el componente. Un nodo aislado regresa [origen] para cualquier n ≥ 0.
        Municipio inexistente, o n < 0, regresa [].
        """
        if n is None or n < 0:
            return []
        start_i = self.index_of(start)
        if start_i is None:
            return []
        total = self.node_count()
        # Arreglo fijo de visitados, el mismo respaldo que usa DynamicArray.
        seen = [False] * total
        seen[start_i] = True
        queue = _Queue()
        queue.enqueue((start_i, 0))
        out = []
        while not queue.is_empty():
            index, level = queue.dequeue()
            out.append(self._names.get(index))
            if level >= n:
                continue
            edge = self._adj.get(index).head
            while edge is not None:
                if not seen[edge.to]:
                    seen[edge.to] = True
                    queue.enqueue((edge.to, level + 1))
                edge = edge.next
        return out

    def shortest_path(self, start, end):
        """Ruta de menor peso con el MinHeap de Felipe.

        Regresa Route(nodos, distancia). De un nodo a sí mismo: un solo
        nombre y distancia 0. None si falta un extremo o no hay camino.
        El arreglo de padres reconstruye la ruta; las entradas viejas del
        heap (sin decrease-key) se ignoran cuando la distancia que sale
        no es la mejor conocida.
        """
        start_i = self.index_of(start)
        end_i = self.index_of(end)
        if start_i is None or end_i is None:
            return None
        total = self.node_count()
        dist = [None] * total
        parent = [None] * total
        dist[start_i] = 0
        heap = MinHeap()
        heap.push(0, start_i)
        while not heap.is_empty():
            popped = heap.pop()
            if popped is None:
                break
            distance, index = popped
            if dist[index] is None or distance != dist[index]:
                continue
            if index == end_i:
                break
            edge = self._adj.get(index).head
            while edge is not None:
                candidate = distance + edge.weight
                if dist[edge.to] is None or candidate < dist[edge.to]:
                    dist[edge.to] = candidate
                    parent[edge.to] = index
                    heap.push(candidate, edge.to)
                edge = edge.next
        if dist[end_i] is None:
            return None
        reversed_indexes = []
        cursor = end_i
        while cursor is not None:
            reversed_indexes.append(cursor)
            if cursor == start_i:
                break
            cursor = parent[cursor]
        if not reversed_indexes or reversed_indexes[-1] != start_i:
            return None
        nodes = []
        i = len(reversed_indexes) - 1
        while i >= 0:
            nodes.append(self._names.get(reversed_indexes[i]))
            i -= 1
        return Route(nodes, dist[end_i])


def municipality_key(record):
    """Clave de nodo. None si falta municipio o estado (fila sucia)."""
    municipality = str(getattr(record, "municipality", "") or "").strip()
    state = str(getattr(record, "state", "") or "").strip()
    if municipality == "" or state == "":
        return None
    return municipality + ", " + state


def _cp_number(record):
    text = str(getattr(record, "cp", "") or "").strip()
    if not text.isdigit() or len(text) > 5:
        return None
    return int(text)


def _contains(values, item):
    i = 0
    while i < len(values):
        if values[i] == item:
            return True
        i += 1
    return False


def _median(values):
    """Mediana inferior: el elemento en (n - 1) // 2 de la lista ordenada.

    Se ordena con el MinHeap de Felipe (n pops), sin sorted() ni heapq.
    """
    n = len(values)
    if n == 0:
        return 0
    heap = MinHeap()
    i = 0
    while i < n:
        heap.push(values[i])
        i += 1
    target = (n - 1) // 2
    last = 0
    i = 0
    while i <= target:
        last = heap.pop()[0]
        i += 1
    return last


def survey(records):
    """Cuenta oficinas que atienden a más de un municipio, sin armar aristas.

    Sirve para decidir el plan A o el B antes de construir. Usa HashTable,
    no dict: es la misma regla que el constructor.
    """
    offices = HashTable()
    seen_nodes = HashTable()
    nodes = 0
    skipped = 0
    for record in records:
        key = municipality_key(record)
        if key is None or _cp_number(record) is None:
            skipped += 1
            continue
        if not seen_nodes.get(key):
            seen_nodes.put(key, nodes)
            nodes += 1
        index = seen_nodes.get(key)[0]
        office = str(getattr(record, "office", "") or "").strip()
        if office == "":
            continue
        members = offices.get(office)
        if not _contains(members, index):
            offices.put(office, index)
    shared = 0
    for _, members in offices.items():
        if len(members) >= 2:
            shared += 1
    report = BuildReport()
    report.records = nodes  # se reescribe en build; aquí es el conteo de nodos
    report.nodes = nodes
    report.skipped = skipped
    report.offices = offices.size()
    report.offices_shared = shared
    report.strategy = choose_strategy(shared)
    return report


def choose_strategy(shared_offices):
    if shared_offices >= MIN_SHARED_OFFICES:
        return "office"
    return "prefix"


def build_from_records(records, strategy="auto"):
    """Arma el grafo. strategy: "office", "prefix" o "auto".

    auto mide cuántas oficinas cruzan municipios y elige. En el catálogo
    completo elige "office".
    """
    graph = Graph()
    cps = HashTable()
    offices = HashTable()
    skipped = 0
    usable = 0
    for record in records:
        key = municipality_key(record)
        number = _cp_number(record)
        if key is None or number is None:
            skipped += 1
            continue
        usable += 1
        index = graph.add_node(key)
        cps.put(key, number)
        office = str(getattr(record, "office", "") or "").strip()
        if office == "":
            continue
        members = offices.get(office)
        if not _contains(members, index):
            offices.put(office, index)

    office_items = offices.items()
    shared = 0
    for _, members in office_items:
        if len(members) >= 2:
            shared += 1
    chosen = strategy
    if strategy == "auto" or strategy not in ("office", "prefix"):
        chosen = choose_strategy(shared)

    medians = [0] * graph.node_count()
    for key, values in cps.items():
        medians[graph.index_of(key)] = _median(values)

    if chosen == "office":
        _link_groups(graph, office_items, medians)
        note = (
            "Arista si comparten oficina postal. Peso = |diferencia de CP medianos|. "
            "%d oficinas atienden a más de un municipio."
            % shared
        )
    else:
        _link_groups(graph, _prefix_groups(records, graph), medians)
        note = (
            "Plan B: arista si comparten el prefijo de 3 dígitos del CP. "
            "Se usó porque solo %d oficinas cruzan municipios "
            "(umbral %d)."
            % (shared, MIN_SHARED_OFFICES)
        )

    isolated = 0
    i = 0
    while i < graph.node_count():
        if graph._adj.get(i).head is None:
            isolated += 1
        i += 1

    report = BuildReport()
    report.strategy = chosen
    report.records = usable
    report.skipped = skipped
    report.nodes = graph.node_count()
    report.edges = graph.edge_count()
    report.isolated = isolated
    report.offices = offices.size()
    report.offices_shared = shared
    report.note = note
    graph.report = report
    return graph


def _link_groups(graph, groups, medians):
    for _, members in groups:
        if len(members) < 2:
            continue
        i = 0
        while i < len(members):
            j = i + 1
            while j < len(members):
                a = members[i]
                b = members[j]
                weight = medians[a] - medians[b]
                if weight < 0:
                    weight = -weight
                graph._connect(a, b, weight)
                j += 1
            i += 1


def _prefix_groups(records, graph):
    """Lista de (prefijo, [índices]) para el plan B."""
    groups = HashTable()
    for record in records:
        key = municipality_key(record)
        number = _cp_number(record)
        if key is None or number is None:
            continue
        index = graph.index_of(key)
        if index is None:
            continue
        prefix = "%05d" % number
        prefix = prefix[:3]
        members = groups.get(prefix)
        if not _contains(members, index):
            groups.put(prefix, index)
    return groups.items()
