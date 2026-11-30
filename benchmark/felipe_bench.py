"""Parte del benchmark de Felipe: rangos (BST/AVL vs filtro lineal), sorts y Top-K.

Uso:
    python -m benchmark.felipe_bench           # completo (unos minutos)
    python -m benchmark.felipe_bench --quick   # solo n = 1,000 y 1 repetición

Escribe benchmark/results/felipe.csv en formato largo (una medición por
fila) para que el arnés y las gráficas de Gabriel lo junten con lo demás.
También se puede llamar run() desde el arnés.

Lo cuadrático no se mide completo, como QUADRATIC_LIMIT en
sorting_benchmark.py:
- BST degenerado: sus comparaciones se calculan exactas sin construirlo
  (con los CP en orden, insertar el CP número j cuesta j comparaciones).
  Si pasan de BST_COMPARISONS_LIMIT, el tiempo se estima con el costo
  por comparación medido en la construcción más grande que sí se hizo.
- Insertion sort: se mide hasta INSERTION_LIMIT y arriba se estima con
  t(n) = t(límite) · (n / límite)².
Las filas estimadas llevan estimated = 1.

dict, sorted() y list.sort() aparecen aquí solo como línea base o para
preparar datos, nunca dentro de las estructuras.
"""

import argparse
import csv
import gc
import os
import random
import sys
import time
import tracemalloc

from benchmark import data_source
from core.avl import AVLTree
from core.bst import BinarySearchTree
from core.sorts import (compare_first, heap_sort, insertion_sort, merge_sort,
                        municipality_neighborhood_key, sort_by_municipality_neighborhood)
from core.top_k import compare_count_then_name, top_k, top_k_by_sorting

SEED = 26
SIZES = (1_000, 10_000, 50_000, None)    # None = todos los registros
REPEATS = 5
RANGE_QUERIES = 100
RANGE_WIDTH = 300                        # p. ej. 97000–97299
K = 10
BST_COMPARISONS_LIMIT = 30_000_000       # arriba de esto el BST degenerado se estima
INSERTION_LIMIT = 10_000
RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results", "felipe.csv")
FIELDS = ("case", "structure", "n", "metric", "value", "estimated", "source")


# ----------------------------------------------------------------------
# Utilidades de medición
# ----------------------------------------------------------------------
def best_time(fn, repeats):
    """Mejor (mínimo) de repeats corridas, con el recolector de basura apagado
    mientras se mide (como hace timeit): con 145,000 objetos vivos, una
    pasada del recolector a media medición mete saltos de hasta 3×.
    Se toma el mínimo y no la mediana, como recomienda timeit: el ruido
    (otros programas, OneDrive, antivirus) solo puede sumar tiempo."""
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
    """Pico de memoria (bytes) que reserva fn. Se mide aparte del tiempo
    porque tracemalloc hace todo varias veces más lento."""
    tracemalloc.start()
    fn()
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    return peak


def build_tree(cls, rows):
    tree = cls()
    for r in rows:
        tree.insert(r.cp, r)
    return tree


def degenerate_bst_stats(rows):
    """(comparaciones, CP distintos) que costaría el BST con estos rows en
    este orden, sin construirlo. Exacto si los CP vienen en orden
    ascendente: el CP distinto número j (desde 0) queda a profundidad j,
    así que insertarlo cuesta j comparaciones y cada repetido j + 1."""
    comparisons = 0
    distinct = 0
    last = None
    for r in rows:
        if r.cp != last:
            comparisons += distinct
            distinct += 1
            last = r.cp
        else:
            comparisons += distinct
    return comparisons, distinct


def is_ascending(rows):
    i = 1
    while i < len(rows):
        if rows[i].cp < rows[i - 1].cp:
            return False
        i += 1
    return True


def make_ranges(rows, count, rng):
    out = []
    for _ in range(count):
        low = int(rows[rng.randrange(len(rows))].cp)
        out.append(("%05d" % low, "%05d" % min(low + RANGE_WIDTH - 1, 99999)))
    return out


def linear_range(rows, low, high):
    return [r for r in rows if low <= r.cp <= high]


# ----------------------------------------------------------------------
# Casos
# ----------------------------------------------------------------------
def bench_range(rows, n, repeats, ranges, state, add):
    """BST vs AVL vs filtro lineal, insertando en el orden del archivo."""

    def run_queries(tree):
        for low, high in ranges:
            tree.range_query(low, high)

    def run_linear():
        for low, high in ranges:
            linear_range(rows, low, high)

    q = len(ranges)

    # AVL: siempre se mide.
    avl = build_tree(AVLTree, rows)
    add("range", "AVL", n, "build_s", best_time(lambda: build_tree(AVLTree, rows), repeats))
    add("range", "AVL", n, "query_s", best_time(lambda: run_queries(avl), repeats) / q)
    add("range", "AVL", n, "height", avl.height())
    add("range", "AVL", n, "comparisons", avl.comparisons)
    add("range", "AVL", n, "rotations", avl.rotation_count())
    add("range", "AVL", n, "distinct_keys", avl.key_count())
    add("range", "AVL", n, "peak_bytes", peak_memory(lambda: build_tree(AVLTree, rows)))

    # BST: se mide si cabe en el límite; si no, se estima.
    comparisons, distinct = degenerate_bst_stats(rows)
    ascending = is_ascending(rows)
    if not ascending or comparisons <= BST_COMPARISONS_LIMIT:
        build_repeats = repeats if comparisons <= 5_000_000 else 1
        build_s = best_time(lambda: build_tree(BinarySearchTree, rows), build_repeats)
        bst = build_tree(BinarySearchTree, rows)
        query_s = best_time(lambda: run_queries(bst), repeats) / q
        add("range", "BST", n, "build_s", build_s)
        add("range", "BST", n, "query_s", query_s)
        add("range", "BST", n, "height", bst.height())
        add("range", "BST", n, "comparisons", bst.comparisons)
        add("range", "BST", n, "distinct_keys", bst.key_count())
        if comparisons <= 5_000_000:
            add("range", "BST", n, "peak_bytes", peak_memory(lambda: build_tree(BinarySearchTree, rows)))
        if bst.comparisons:
            state["bst_s_per_comparison"] = build_s / bst.comparisons
        state["bst_query_s_per_key"] = query_s / bst.key_count()
        del bst
    else:
        per_comparison = state.get("bst_s_per_comparison")
        per_key = state.get("bst_query_s_per_key")
        if per_comparison is not None:
            add("range", "BST", n, "build_s", comparisons * per_comparison, estimated=True)
        if per_key is not None:
            # Degenerado: la consulta baja por la "lista" hasta low, O(n).
            add("range", "BST", n, "query_s", distinct * per_key, estimated=True)
        add("range", "BST", n, "height", distinct, estimated=True)
        add("range", "BST", n, "comparisons", comparisons, estimated=True)
        add("range", "BST", n, "distinct_keys", distinct)

    add("range", "linear", n, "query_s", best_time(run_linear, repeats) / q)

    # Verificación: el AVL da lo mismo que la fuerza bruta.
    low, high = ranges[0]
    if [r.cp for r in avl.range_query(low, high)] != [r.cp for r in sorted(linear_range(rows, low, high), key=lambda r: r.cp)]:
        raise AssertionError("AVL y filtro lineal no coinciden en %s–%s" % (low, high))


def bench_sorts(rows, n, repeats, state, add, case="sort"):
    """case = "sort" (orden del archivo) o "sort_shuffled" (revuelto con SEED).

    Insertion sort es adaptativo: si la entrada ya viene casi ordenada por
    la clave se acerca a O(n). Por eso arriba de INSERTION_LIMIT solo se
    estima con n² cuando lo medido creció de verdad como n²: si de un
    tamaño medido al siguiente el tiempo creció menos que n¹·⁵, no se
    estima (n² inflaría el número). Con el catálogo real el archivo viene
    ordenado por CP, no por municipio, y en los dos casos sale cuadrático.

    Se ordenan pares (clave normalizada, registro), como hace
    sort_by_municipality_neighborhood. La clave se calcula una vez, fuera de
    la medición: aquí se mide el algoritmo de ordenamiento, no normalize().
    """
    pairs = [(municipality_neighborhood_key(r), r) for r in rows]
    compare = compare_first

    add(case, "merge_sort", n, "sort_s", best_time(lambda: merge_sort(pairs, compare), repeats))
    add(case, "heap_sort", n, "sort_s", best_time(lambda: heap_sort(pairs, compare), repeats))
    add(case, "python_sorted", n, "sort_s",
        best_time(lambda: sorted(pairs, key=lambda p: p[0]), repeats))

    ref_n_key, ref_s_key = case + "_insertion_ref_n", case + "_insertion_ref_s"
    if n <= INSERTION_LIMIT:
        t = best_time(lambda: insertion_sort(pairs, compare), repeats if n <= 1_000 else 1)
        add(case, "insertion_sort", n, "sort_s", t)
        if state.get(ref_n_key, 0) < n:
            if ref_n_key in state and state[ref_s_key] > 0:
                growth = t / state[ref_s_key]
                size_ratio = n / state[ref_n_key]
                state[case + "_insertion_quadratic"] = growth >= size_ratio ** 1.5
            state[ref_n_key] = n
            state[ref_s_key] = t
    elif state.get(case + "_insertion_quadratic"):
        ref_n, ref_s = state[ref_n_key], state[ref_s_key]
        add(case, "insertion_sort", n, "sort_s", ref_s * (n / ref_n) ** 2, estimated=True)

    # Verificación contra sorted() (los dos son estables: mismo orden exacto).
    expected = [p[1] for p in sorted(pairs, key=lambda p: p[0])]
    if sort_by_municipality_neighborhood(rows) != expected:
        raise AssertionError("merge_sort no coincide con sorted() en n = %d" % n)


def bench_top_k(rows, n, repeats, rng, add):
    # Métrica del proyecto: los K municipios con más colonias. El conteo
    # se hace con dict solo para preparar los datos; cuando exista la
    # HashTable de Román, se arma con HashTable.items().
    # La clave es "municipio, estado": en el catálogo real hay nombres
    # repetidos en varios estados (2,337 nombres para 2,478 municipios,
    # p. ej. Benito Juárez); contar solo por nombre los mezclaría.
    counts = {}
    for r in rows:
        key = "%s, %s" % (r.municipality, r.state)
        counts[key] = counts.get(key, 0) + 1
    pairs = [(c, m) for m, c in counts.items()]
    m = len(pairs)
    add("top_k_municipalities", "heap", m, "topk_s",
        best_time(lambda: top_k(pairs, K, compare_count_then_name), repeats))
    add("top_k_municipalities", "sort_all", m, "topk_s",
        best_time(lambda: top_k_by_sorting(pairs, K, compare_count_then_name), repeats))

    # Escalamiento: Top-K sobre n pares, para ver O(n log K) vs O(n log n).
    scaled = [(rng.randint(1, 1000), "item%06d" % i) for i in range(n)]
    add("top_k_scaling", "heap", n, "topk_s",
        best_time(lambda: top_k(scaled, K, compare_count_then_name), repeats))
    add("top_k_scaling", "sort_all", n, "topk_s",
        best_time(lambda: top_k_by_sorting(scaled, K, compare_count_then_name), repeats))


# ----------------------------------------------------------------------
# Orquestación
# ----------------------------------------------------------------------
def run(sizes=SIZES, repeats=REPEATS, records=None, source=None, log=print):
    """Corre todos los casos y regresa una lista de filas (dict con FIELDS)."""
    if records is None:
        records, source = data_source.load(seed=SEED)
    log("Fuente: %s, %d registros" % (source, len(records)))

    results = []

    def add(case, structure, n, metric, value, estimated=False):
        results.append({"case": case, "structure": structure, "n": n, "metric": metric,
                        "value": value, "estimated": int(estimated), "source": source})

    state = {}
    for size in sizes:
        n = len(records) if size is None or size > len(records) else size
        rows = records[:n]
        rng = random.Random(SEED)
        ranges = make_ranges(rows, RANGE_QUERIES, rng)
        log("n = %d ..." % n)
        t0 = time.perf_counter()
        bench_range(rows, n, repeats, ranges, state, add)
        bench_sorts(rows, n, repeats, state, add)
        shuffled = list(rows)
        random.Random(SEED).shuffle(shuffled)
        bench_sorts(shuffled, n, repeats, state, add, case="sort_shuffled")
        bench_top_k(rows, n, repeats, rng, add)
        log("   listo en %.1f s" % (time.perf_counter() - t0))
    return results


def write_csv(results, path=RESULTS_PATH):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(results)
    return path


def print_summary(results, log=print):
    def fmt(row):
        v = row["value"]
        if row["metric"].endswith("_s"):
            text = "%.3f ms" % (v * 1000) if v < 1 else "%.2f s" % v
        else:
            text = "{:,}".format(int(v))
        return text + (" (est.)" if row["estimated"] else "")

    log("")
    log("%-22s %-15s %8s %-14s %s" % ("caso", "estructura", "n", "métrica", "valor"))
    for row in results:
        if row["metric"] in ("build_s", "query_s", "height", "sort_s", "topk_s"):
            log("%-22s %-15s %8d %-14s %s" % (row["case"], row["structure"], row["n"],
                                               row["metric"], fmt(row)))


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")  # acentos en la consola de Windows
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--quick", action="store_true", help="solo n = 1,000 y 1 repetición")
    args = parser.parse_args()
    sizes, repeats = ((1_000,), 1) if args.quick else (SIZES, REPEATS)
    results = run(sizes=sizes, repeats=repeats)
    path = write_csv(results)
    print_summary(results)
    print("\nCSV: %s" % os.path.relpath(path))


if __name__ == "__main__":
    main()
