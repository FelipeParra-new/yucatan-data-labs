"""Engine: la fachada del proyecto (Román).

Construye todos los índices una sola vez y expone las consultas. La demo, el
historial de Gabriel y el benchmark solo hablan con el Engine.

    engine = Engine(load_records("data/CPdescarga.txt"))
    engine.search_cp("97000")                  # HashTable: O(1) promedio
    engine.range_cp("97000", "97299")          # AVLTree: O(log n + r)
    engine.autocomplete("merid", 10)           # Trie: O(L + k)
    engine.fuzzy("Garcis", 1)                  # Trie podado con Levenshtein
    engine.top_k(5)                            # conteo en HashTable + Top-K
    engine.reachable("Mérida, Yucatán", 2)     # BFS por saltos
    engine.route("Mérida, Yucatán", "Kanasín, Yucatán")   # Dijkstra

Regla del enunciado: una consulta sobre un dato inexistente o con argumentos
inválidos regresa [] o None; nunca truena.

Índices extra (ronda sorpresa: consulta por ciudad, estado, tipo de
asentamiento): una línea,

    engine.add_index("zone", lambda r: r.zone)   # "zone" no viene de fábrica
    engine.by_index("zone", "Urbano")            # solo funciona después de add_index

De fábrica ya existen "city", "state" y "settlement_type".
"""

from core.avl import AVLTree
from core.dynamic_array import DynamicArray
from core.fuzzy import fuzzy_search
from core.graph import build_municipality_graph, municipality_key
from core.hash_table import HashTable
from core.text import normalize, normalize_cp
from core.top_k import top_municipalities
from core.trie import Trie


def _is_int(value):
    """bool es subclase de int: True/False no cuentan como números."""
    return isinstance(value, int) and not isinstance(value, bool)


# (nombre, mínimo de argumentos, máximo) de lo que execute acepta.
QUERIES = (
    ("search_cp", 1, 1), ("range_cp", 2, 2), ("autocomplete", 1, 2),
    ("fuzzy", 1, 3), ("top_k", 1, 1), ("reachable", 2, 2),
    ("route", 2, 2), ("by_index", 2, 2),
)


class SecondaryIndex:
    """Un índice extra: nombre, función que saca la clave de un Record y la
    HashTable clave normalizada -> registros."""

    def __init__(self, name, key_func):
        self.name = name
        self.key_func = key_func
        self.table = HashTable()


class Engine:
    def __init__(self, records, with_graph=True):
        """records: DynamicArray (o cualquier cosa con len() e índice).

        Una pasada por los n registros arma hash por CP, AVL por CP, trie por
        colonia, conteo por municipio y los índices extra: O(n) pasos más el
        costo propio de cada estructura (el AVL es O(n log n)). El grafo se
        arma aparte (~2 s con el catálogo completo); with_graph=False lo
        omite y reachable / route regresan [] / None.
        """
        self.records = records
        self.by_cp = HashTable()
        self.avl = AVLTree()
        self.trie = Trie()
        self.municipality_counts = HashTable()
        self.indexes = DynamicArray()
        self.graph = None

        # Índices extra de fábrica: consulta por ciudad, estado y tipo.
        self.add_index("city", lambda r: r.city, rebuild=False)
        self.add_index("state", lambda r: r.state, rebuild=False)
        self.add_index("settlement_type", lambda r: r.settlement_type, rebuild=False)

        for i in range(len(records)):
            self._index_record(records[i])
        if with_graph:
            self.graph = build_municipality_graph(records)

    # ------------------------------------------------------------------
    # Construcción
    # ------------------------------------------------------------------
    def _index_record(self, record):
        self.by_cp.put(record.cp, record)
        self.avl.insert(record.cp, record)
        self.trie.insert(record.neighborhood, record)
        # Cada registro suma 1 al municipio; el conteo es len(valores).
        self.municipality_counts.put(municipality_key(record), 1)
        for i in range(len(self.indexes)):
            index = self.indexes[i]
            index.table.put(normalize(index.key_func(record)), record)

    def add_index(self, name, key_func, rebuild=True):
        """Agrega un índice por la clave que saque key_func(record).

        Si ya hay registros cargados (rebuild=True) los recorre una vez:
        O(n). Un nombre repetido no hace nada y regresa False.
        """
        if self._find_index(name) is not None:
            return False
        index = SecondaryIndex(name, key_func)
        self.indexes.append(index)
        if rebuild:
            for i in range(len(self.records)):
                record = self.records[i]
                index.table.put(normalize(key_func(record)), record)
        return True

    def _find_index(self, name):
        for i in range(len(self.indexes)):
            if self.indexes[i].name == name:
                return self.indexes[i]
        return None

    # ------------------------------------------------------------------
    # Consultas
    # ------------------------------------------------------------------
    def search_cp(self, cp):
        """Colonias de un CP exacto. "6700" se completa a "06700". [] si no
        existe o no es un CP válido."""
        cp = normalize_cp(cp) if cp is not None else None
        if cp is None:
            return []
        return self.by_cp.get(cp)

    def range_cp(self, low, high):
        """Registros con low <= CP <= high, ordenados por CP (AVL)."""
        low = normalize_cp(low) if low is not None else None
        high = normalize_cp(high) if high is not None else None
        if low is None or high is None:
            return []
        return self.avl.range_query(low, high)

    def autocomplete(self, prefix, k=10):
        """Hasta k colonias que empiezan con prefix, en orden alfabético."""
        if not isinstance(prefix, str) or not _is_int(k) or k <= 0:
            return []
        return self.trie.autocomplete(prefix, k)

    def fuzzy(self, query, max_dist=1, k=None):
        """[(distancia, Record)] de colonias a lo más max_dist ediciones de
        query, las más cercanas primero."""
        if not isinstance(query, str):
            return []
        return fuzzy_search(self.trie, query, max_dist, k)

    def top_k(self, k):
        """Los k municipios con más colonias: [(conteo, "municipio, estado")]."""
        if not _is_int(k) or k <= 0:
            return []
        pairs = DynamicArray()
        for key, values in self.municipality_counts.items():
            pairs.append((len(values), key))
        return top_municipalities(pairs, k)

    def reachable(self, municipality, hops):
        """[(municipio, saltos)] a `hops` saltos o menos. [] si no existe."""
        if self.graph is None or not isinstance(municipality, str):
            return []
        return self.graph.bfs_hops(municipality, hops)

    def route(self, origin, destination):
        """(distancia, [municipios]) o None si no existe o no hay camino."""
        if self.graph is None or not isinstance(origin, str) \
                or not isinstance(destination, str):
            return None
        return self.graph.shortest_path(origin, destination)

    def by_index(self, name, value):
        """Registros cuya clave en el índice `name` coincide con `value`
        (sin importar acentos ni mayúsculas). [] si no hay índice o valor."""
        index = self._find_index(name)
        if index is None or value is None:
            return []
        return index.table.get(normalize(value))

    # ------------------------------------------------------------------
    # Para el historial y la cola por lotes de Gabriel
    # ------------------------------------------------------------------
    def execute(self, query):
        """Corre una consulta escrita como tupla: (nombre, argumentos...).

            ("search_cp", "97000")      ("range_cp", "97000", "97299")
            ("autocomplete", "merid", 5)  ("top_k", 5)
            ("route", "Mérida, Yucatán", "Kanasín, Yucatán")

        Una consulta desconocida o mal formada regresa None. Se usa como
        QueryHistory(execute=engine.execute).
        """
        if not isinstance(query, (tuple, list)) or len(query) == 0:
            return None
        name = query[0]
        n_args = len(query) - 1
        for allowed, low, high in QUERIES:
            if name == allowed:
                if n_args < low or n_args > high:
                    return None     # número de argumentos equivocado
                # Sin try/except: un TypeError real dentro del método debe verse.
                return getattr(self, name)(*query[1:])
        return None
