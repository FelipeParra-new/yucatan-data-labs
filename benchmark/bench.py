"""Arnés del benchmark (Gabriel).

Mide construcción y consulta por separado, con las mismas consultas
aleatorias (SEED = 26), n = 1,000 / 10,000 / 50,000 / todo y el mejor
de 5 repeticiones. La línea base es el recorrido lineal. dict, sorted()
y list solo aparecen aquí, nunca dentro de las estructuras.

    python -m benchmark.bench            # completo
    python -m benchmark.bench --quick    # n = 1,000, una repetición

Escribe benchmark/results/gabriel.csv (formato largo, el mismo de Felipe)
y, si existe benchmark/felipe_bench.py, no lo vuelve a correr: sus números
ya viven en benchmark/results/felipe.csv. El punto de equilibrio es

    consultas para pagar el índice = construcción / (lineal − índice)

por consulta. Si el índice no es más rápido, no hay punto de equilibrio.
"""

import argparse
import csv
import gc
import math
import os
import random
import sys
import time
import tracemalloc

from core.avl import AVLTree
from core.graph import MIN_SHARED_OFFICES, build_from_records, municipality_key, survey
from core.hash_table import HashTable
from core.heap import MinHeap
from core.lru import LRUCache
from core.record import load_records
from core.text import normalize
from core.trie import Trie

SEED = 26
SIZES = (1_000, 10_000, 50_000, None)
REPEATS = 5
QUERY_COUNT = 100
RANGE_WIDTH = 300
AUTOCOMPLETE_K = 10
TOP_K = 10
LRU_CAPACITY = 64
LRU_STREAM = 2_000
HOT_FRACTION = 0.02
HOT_PROBABILITY = 0.80
RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results", "gabriel.csv")
DATA_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "CPdescarga.txt")
FIELDS = ("case", "structure", "n", "metric", "value", "estimated", "source")

# Pendiente teórica en la gráfica log-log (tiempo de consulta vs n).
THEORY = {
    ("exact", "hash"): 0.0,
    ("exact", "linear"): 1.0,
    ("autocomplete", "trie"): 0.0,
    ("autocomplete", "linear"): 1.0,
    ("range", "AVL"): 0.0,
    ("range", "linear"): 1.0,
    ("top_k", "heap"): 1.0,
    ("top_k", "sort_all"): 1.0,
}


def best_time(fn, repeats):
    """Mínimo de `repeats` corridas, con el recolector apagado mientras se mide."""
    times = []
    for _ in range(repeats):
        gc.collect()
        gc.disable()
        try:
            start = time.perf_counter()
            fn()
            times.append(time.perf_counter() - start)
        finally:
            gc.enable()
    return min(times)


def peak_memory(fn):
    tracemalloc.start()
    fn()
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    return peak


def breakeven_queries(build_s, indexed_s, linear_s):
    """Cuántas consultas pagan la construcción. None si el índice no ahorra."""
    if build_s is None or indexed_s is None or linear_s is None:
        return None
    saving = linear_s - indexed_s
    if saving <= 0:
        return None
    return build_s / saving


def loglog_slope(small_n, small_t, large_n, large_t):
    if small_n <= 0 or large_n <= small_n or small_t <= 0 or large_t <= 0:
        return None
    return math.log(large_t / small_t) / math.log(large_n / small_n)


def _slice(records, n):
    if n is None or n >= len(records):
        return records
    out = []
    i = 0
    while i < n:
        out.append(records[i])
        i += 1
    return out


def _sample(rng, rows, count, attr):
    out = []
    if len(rows) == 0:
        return out
    i = 0
    while i < count:
        out.append(getattr(rows[rng.randrange(len(rows))], attr))
        i += 1
    return out


def linear_cp(rows, cp):
    found = []
    for record in rows:
        if record.cp == cp:
            found.append(record)
    return found


def linear_prefix(rows, prefix, k):
    needle = normalize(prefix)
    found = []
    if needle == "" or k <= 0:
        return found
    for record in rows:
        if normalize(record.neighborhood).startswith(needle):
            found.append(record)
            if len(found) >= k:
                break
    return found


def linear_range(rows, low, high):
    found = []
    for record in rows:
        if low <= record.cp <= high:
            found.append(record)
    return found


def _counts(rows):
    """(count, "municipio, estado") con la HashTable de Román."""
    table = HashTable()
    for record in rows:
        key = municipality_key(record)
        if key is not None:
            table.put(key, 1)
    pairs = []
    for key, values in table.items():
        pairs.append((len(values), key))
    return pairs


def _compare_count_then_name(a, b):
    if a[0] != b[0]:
        return -1 if a[0] < b[0] else 1
    if a[1] != b[1]:
        return 1 if a[1] < b[1] else -1
    return 0


def heap_top_k(pairs, k):
    """Mismo esquema que core/top_k.py: min-heap de tamaño K."""
    n = len(pairs)
    if k <= 0 or n == 0:
        return []
    heap = MinHeap(compare=_compare_count_then_name)
    i = 0
    while i < n:
        item = pairs[i]
        if heap.size() < k:
            heap.push(item)
        elif _compare_count_then_name(item, heap.peek()[0]) > 0:
            heap.pop()
            heap.push(item)
        i += 1
    return heap.size()


def sort_top_k(pairs, k):
    """Línea base del benchmark: sorted() de Python. No vive en core/."""
    if k <= 0 or len(pairs) == 0:
        return []
    ordered = sorted(pairs, key=lambda item: (-item[0], item[1]))
    return ordered[:k]


def realistic_stream(keys, rng, count):
    """Pocas claves calientes y muchas raras. 80% sale del 2% más frecuente."""
    n = len(keys)
    if n == 0 or count <= 0:
        return []
    hot_n = n if n < 2 else max(1, int(n * HOT_FRACTION))
    hot = keys[:hot_n]
    stream = []
    i = 0
    while i < count:
        if rng.random() < HOT_PROBABILITY:
            stream.append(hot[rng.randrange(len(hot))])
        else:
            stream.append(keys[rng.randrange(n)])
        i += 1
    return stream


def _build_hash(rows):
    table = HashTable()
    for record in rows:
        table.put(record.cp, record)
    return table


def _build_trie(rows):
    trie = Trie()
    for record in rows:
        trie.insert(record.neighborhood, record)
    return trie


def _build_avl(rows):
    tree = AVLTree()
    for record in rows:
        tree.insert(record.cp, record)
    return tree


def run(records=None, sizes=SIZES, repeats=REPEATS, queries=QUERY_COUNT,
        source=None, log=print):
    """Corre los casos de Gabriel y regresa filas listas para el CSV."""
    if records is None:
        records, source = load_catalog()
    if source is None:
        source = "registros en memoria"
    # Una sola decisión de arista, con todo el archivo, para que n chico
    # no caiga en el plan B por tener pocas oficinas.
    edge = survey(records)
    strategy = edge.strategy
    log("Fuente: %s, %d registros" % (source, len(records)))
    log("Aristas: %s (%d oficinas compartidas, umbral %d)"
        % (strategy, edge.offices_shared, MIN_SHARED_OFFICES))

    results = []

    def add(case, structure, n, metric, value, estimated=False):
        results.append({
            "case": case,
            "structure": structure,
            "n": n,
            "metric": metric,
            "value": value,
            "estimated": int(bool(estimated)),
            "source": source,
        })

    add("graph_survey", strategy, len(records), "offices_shared", edge.offices_shared)
    add("graph_survey", strategy, len(records), "offices", edge.offices)
    add("graph_survey", strategy, len(records), "nodes_seen", edge.nodes)

    for size in sizes:
        n = len(records) if size is None or size > len(records) else size
        rows = _slice(records, n)
        rng = random.Random(SEED)
        cps = _sample(rng, rows, queries, "cp")
        prefixes = []
        for name in _sample(rng, rows, queries, "neighborhood"):
            prefixes.append(name[:3])
        lows = _sample(rng, rows, queries, "cp")
        ranges = []
        for low in lows:
            start = int(low)
            ranges.append(("%05d" % start, "%05d" % min(start + RANGE_WIDTH - 1, 99999)))
        log("n = %d ..." % n)
        t0 = time.perf_counter()
        _bench_exact(rows, n, repeats, cps, add)
        _bench_autocomplete(rows, n, repeats, prefixes, add)
        _bench_range(rows, n, repeats, ranges, add)
        _bench_top_k(rows, n, repeats, add)
        _bench_graph(rows, n, repeats, rng, strategy, add)
        _bench_lru(rows, n, rng, add)
        log("   listo en %.1f s" % (time.perf_counter() - t0))

    _add_slopes(results, add)
    _add_breakeven(results, add)
    return results


def _bench_exact(rows, n, repeats, cps, add):
    table = _build_hash(rows)

    def queries():
        for cp in cps:
            table.get(cp)

    def linear():
        for cp in cps:
            linear_cp(rows, cp)

    q = max(1, len(cps))
    add("exact", "hash", n, "build_s", best_time(lambda: _build_hash(rows), repeats))
    add("exact", "hash", n, "query_s", best_time(queries, repeats) / q)
    add("exact", "hash", n, "peak_bytes", peak_memory(lambda: _build_hash(rows)))
    add("exact", "linear", n, "query_s", best_time(linear, repeats) / q)
    if cps:
        hashed = [record.cp for record in table.get(cps[0])]
        scanned = [record.cp for record in linear_cp(rows, cps[0])]
        if hashed != scanned:
            raise AssertionError("hash y recorrido lineal no coinciden en %s" % cps[0])


def _bench_autocomplete(rows, n, repeats, prefixes, add):
    trie = _build_trie(rows)

    def queries():
        for prefix in prefixes:
            trie.autocomplete(prefix, AUTOCOMPLETE_K)

    def linear():
        for prefix in prefixes:
            linear_prefix(rows, prefix, AUTOCOMPLETE_K)

    q = max(1, len(prefixes))
    add("autocomplete", "trie", n, "build_s", best_time(lambda: _build_trie(rows), repeats))
    add("autocomplete", "trie", n, "query_s", best_time(queries, repeats) / q)
    add("autocomplete", "trie", n, "peak_bytes", peak_memory(lambda: _build_trie(rows)))
    add("autocomplete", "linear", n, "query_s", best_time(linear, repeats) / q)


def _bench_range(rows, n, repeats, ranges, add):
    tree = _build_avl(rows)

    def queries():
        for low, high in ranges:
            tree.range_query(low, high)

    def linear():
        for low, high in ranges:
            linear_range(rows, low, high)

    q = max(1, len(ranges))
    add("range", "AVL", n, "build_s", best_time(lambda: _build_avl(rows), repeats))
    add("range", "AVL", n, "query_s", best_time(queries, repeats) / q)
    add("range", "AVL", n, "height", tree.height())
    add("range", "AVL", n, "peak_bytes", peak_memory(lambda: _build_avl(rows)))
    add("range", "linear", n, "query_s", best_time(linear, repeats) / q)


def _bench_top_k(rows, n, repeats, add):
    pairs = _counts(rows)
    m = len(pairs)
    add("top_k", "heap", m, "topk_s", best_time(lambda: heap_top_k(pairs, TOP_K), repeats))
    add("top_k", "sort_all", m, "topk_s", best_time(lambda: sort_top_k(pairs, TOP_K), repeats))
    # Escalamiento limpio: n pares, para ver la pendiente n log K contra n log n.
    # El conteo real de municipios casi no crece dentro de un estado y la
    # pendiente saldría engañosa.
    rng = random.Random(SEED)
    scaled = []
    i = 0
    while i < n:
        scaled.append((rng.randint(1, 1000), "item%06d" % i))
        i += 1
    add("top_k_scaling", "heap", n, "topk_s",
        best_time(lambda: heap_top_k(scaled, TOP_K), repeats))
    add("top_k_scaling", "sort_all", n, "topk_s",
        best_time(lambda: sort_top_k(scaled, TOP_K), repeats))


def _bench_graph(rows, n, repeats, rng, strategy, add):
    graph = build_from_records(rows, strategy=strategy)
    names = []
    i = 0
    while i < graph.node_count():
        names.append(graph.name_of(i))
        i += 1
    starts = []
    ends = []
    if names:
        i = 0
        while i < min(20, len(names)):
            starts.append(names[rng.randrange(len(names))])
            ends.append(names[rng.randrange(len(names))])
            i += 1

    def bfs():
        for name in starts:
            graph.bfs_hops(name, 2)

    def routes():
        i = 0
        while i < len(starts):
            graph.shortest_path(starts[i], ends[i])
            i += 1

    add("graph", strategy, n, "build_s", best_time(lambda: build_from_records(rows, strategy=strategy), repeats))
    add("graph", strategy, n, "nodes", graph.node_count())
    add("graph", strategy, n, "edges", graph.edge_count())
    add("graph", strategy, n, "isolated", graph.report.isolated)
    if starts:
        add("graph", "bfs", n, "query_s", best_time(bfs, repeats) / len(starts))
        add("graph", "dijkstra", n, "query_s", best_time(routes, repeats) / len(starts))
    add("graph", strategy, n, "peak_bytes", peak_memory(lambda: build_from_records(rows, strategy=strategy)))


def _bench_lru(rows, n, rng, add):
    table = _build_hash(rows)
    keys = _sample(rng, rows, min(500, max(1, len(rows))), "cp")
    stream = realistic_stream(keys, rng, min(LRU_STREAM, max(1, n)))
    cache = LRUCache(LRU_CAPACITY)

    def replay():
        local = LRUCache(LRU_CAPACITY)
        for key in stream:
            if local.get(key) is None:
                local.put(key, table.get(key))

    for key in stream:
        found = cache.get(key)
        if found is None:
            cache.put(key, table.get(key))
    add("lru", "lru", n, "hit_rate", cache.hit_rate())
    add("lru", "lru", n, "stream", len(stream))
    add("lru", "lru", n, "replay_s", best_time(replay, 1))


def _rows_for(results, case, structure, metric):
    found = []
    for row in results:
        if row["case"] == case and row["structure"] == structure and row["metric"] == metric and not row["estimated"]:
            found.append(row)
    found.sort(key=lambda row: row["n"])
    return found


def _add_slopes(results, add):
    seen = []
    for row in results:
        if row["metric"] not in ("query_s", "topk_s"):
            continue
        key = (row["case"], row["structure"], row["metric"])
        if key in seen:
            continue
        seen.append(key)
        series = _rows_for(results, row["case"], row["structure"], row["metric"])
        if len(series) < 2:
            continue
        slope = loglog_slope(series[0]["n"], series[0]["value"], series[-1]["n"], series[-1]["value"])
        if slope is None:
            continue
        add(row["case"], row["structure"], series[-1]["n"], "slope", slope)


def _add_breakeven(results, add):
    pairs = (
        ("exact", "hash", "linear", "query_s"),
        ("autocomplete", "trie", "linear", "query_s"),
        ("range", "AVL", "linear", "query_s"),
        ("top_k", "heap", "sort_all", "topk_s"),
        ("top_k_scaling", "heap", "sort_all", "topk_s"),
    )
    for case, fast, slow, metric in pairs:
        builds = _rows_for(results, case, fast, "build_s")
        fast_q = _rows_for(results, case, fast, metric)
        slow_q = _rows_for(results, case, slow, metric)
        by_n_fast = {}
        for row in fast_q:
            by_n_fast[row["n"]] = row["value"]
        by_n_slow = {}
        for row in slow_q:
            by_n_slow[row["n"]] = row["value"]
        for n, indexed in by_n_fast.items():
            if n not in by_n_slow or indexed <= 0:
                continue
            add(case, fast, n, "speedup", by_n_slow[n] / indexed)
        for build in builds:
            n = build["n"]
            if n not in by_n_fast or n not in by_n_slow:
                continue
            indexed = by_n_fast[n]
            linear = by_n_slow[n]
            queries = breakeven_queries(build["value"], indexed, linear)
            if queries is None:
                continue
            add(case, fast, n, "breakeven_queries", queries)


def load_catalog():
    if os.path.exists(DATA_PATH):
        records = load_records(DATA_PATH, None)
        rows = []
        i = 0
        while i < len(records):
            rows.append(records[i])
            i += 1
        return rows, "CPdescarga.txt"
    return _synthetic(), "sintético (no hay data/CPdescarga.txt)"


def _synthetic(total=2_000):
    rng = random.Random(SEED)
    rows = []
    cp = 97000
    i = 0
    while i < total:
        municipality = "Municipio %03d" % (i % 40)
        office = "%05d" % (97000 + (i % 40) // 2)
        rows.append(_Synthetic("%05d" % cp, "Colonia %d" % (i % 17), municipality, "Yucatán", office))
        cp += 1
        i += 1
    return rows


class _Synthetic:
    __slots__ = ("cp", "neighborhood", "municipality", "state", "office",
                 "settlement_type", "city", "zone")

    def __init__(self, cp, neighborhood, municipality, state, office):
        self.cp = cp
        self.neighborhood = neighborhood
        self.municipality = municipality
        self.state = state
        self.office = office
        self.settlement_type = "Colonia"
        self.city = municipality
        self.zone = "Urbano"


def write_csv(results, path=RESULTS_PATH):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(results)
    return path


def print_summary(results, log=print):
    log("")
    log("%-16s %-12s %8s %-20s %s" % ("caso", "estructura", "n", "métrica", "valor"))
    for row in results:
        if row["metric"] not in ("build_s", "query_s", "topk_s", "breakeven_queries",
                                 "hit_rate", "slope", "edges", "nodes", "isolated"):
            continue
        value = row["value"]
        if row["metric"] in ("build_s", "query_s", "topk_s"):
            text = "%.3f ms" % (value * 1000) if value < 1 else "%.2f s" % value
        elif row["metric"] == "breakeven_queries":
            text = "%.1f consultas" % value
        elif row["metric"] in ("hit_rate", "slope"):
            text = "%.3f" % value
        else:
            text = "{:,}".format(int(value))
        log("%-16s %-12s %8d %-20s %s" % (
            row["case"], row["structure"], row["n"], row["metric"], text))


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Benchmark de Gabriel")
    parser.add_argument("--quick", action="store_true", help="solo n = 1,000 y 1 repetición")
    args = parser.parse_args()
    if args.quick:
        results = run(sizes=(1_000,), repeats=1, queries=20)
    else:
        results = run()
    path = write_csv(results)
    print_summary(results)
    print("\nCSV: %s" % os.path.relpath(path))


if __name__ == "__main__":
    main()
