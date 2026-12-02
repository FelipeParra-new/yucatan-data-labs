"""Parte del benchmark de Román: búsqueda exacta, autocompletar y fuzzy.

Uso:
    python -m benchmark.roman_bench           # completo (unos minutos)
    python -m benchmark.roman_bench --quick   # solo n = 1,000 y 1 repetición

Casos (cada uno contra su línea base sin estructura):
    exact_search   HashTable.get(cp) y AVL.search(cp)  vs  recorrer todo comparando el CP
    autocomplete   Trie.autocomplete(prefijo, k)       vs  recorrer todo comparando el inicio
    fuzzy          fuzzy_search podado con el trie     vs  edit_distance contra todos los nombres
    build          costo (tiempo y memoria) de armar el hash y el trie (el AVL: ver felipe_bench)

Escribe benchmark/results/roman.csv en el mismo formato largo que
felipe.csv (case, structure, n, metric, value, estimated, source), para
que el arnés y las gráficas de Gabriel lo junten con lo demás.

Justicia de las comparaciones:
- Las líneas base no pagan normalize() en cada consulta: los nombres se
  normalizan una vez, fuera de la medición. Así el trie se compara contra
  el recorrido lineal más rápido que se puede escribir.
- El autocompletar lineal es un "recorrido con corte en k": se detiene en
  cuanto junta k resultados, más favorable para la línea base que recorrerlo
  todo, así que la ventaja del trie es una cota inferior.
- Método de medición: mínimo de REPEATS = 5 corridas. Excepción por costo: el
  fuzzy lineal arriba de 10,000 registros usa 1 corrida de FUZZY_SCAN_QUERIES
  = 2 consultas (cada una tarda ~8 s con todo el catálogo); el resto, 5
  corridas. Quien cite esos números debe decirlo.
- Antes de medir cada caso se verifica que la estructura y la línea base
  den lo mismo; si no coinciden se lanza AssertionError.

dict, sorted() y startswith aparecen aquí solo como línea base o para
preparar datos, nunca dentro de las estructuras.
"""

import argparse
import csv
import os
import random
import sys
import time

from benchmark import data_source
from benchmark.felipe_bench import best_time, build_tree, peak_memory
from core.avl import AVLTree
from core.fuzzy import FuzzyStats, fuzzy_scan, fuzzy_search
from core.hash_table import HashTable
from core.record import load_records
from core.text import normalize
from core.trie import Trie

SEED = 26
SIZES = (1_000, 10_000, 50_000, None)   # None = todos los registros
REPEATS = 5
EXACT_QUERIES = 200          # consultas del hash / AVL
EXACT_LINEAR_QUERIES = 20    # el recorrido lineal es lento: menos consultas
AUTOCOMPLETE_QUERIES = 100
AUTOCOMPLETE_LINEAR_QUERIES = AUTOCOMPLETE_QUERIES   # los mismos prefijos: con el corte en k el costo varía mucho de uno a otro
PREFIX_LENGTH = 3
K = 10
FUZZY_TOLERANCES = (1, 2)
FUZZY_QUERIES = 20
FUZZY_SCAN_QUERIES = 2       # cada consulta lineal cuesta ~8 s con todo el catálogo
RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results", "roman.csv")
FIELDS = ("case", "structure", "n", "metric", "value", "estimated", "source")


# ----------------------------------------------------------------------
# Construcción de índices
# ----------------------------------------------------------------------
def build_hash(rows):
    table = HashTable()
    for r in rows:
        table.put(r.cp, r)
    return table


def build_trie(rows):
    trie = Trie()
    for r in rows:
        trie.insert(r.neighborhood, r)
    return trie


def chain_stats(table):
    """(cadena más larga, promedio de las cubetas ocupadas, factor de carga)."""
    return (table.max_chain_length(), table.average_chain_length(),
            table.size() / table.capacity)


# ----------------------------------------------------------------------
# Líneas base
# ----------------------------------------------------------------------
def linear_exact(rows, cp):
    out = []
    for r in rows:
        if r.cp == cp:
            out.append(r)
    return out


def linear_autocomplete(rows, names, prefix, k):
    out = []
    i = 0
    n = len(names)
    while i < n:
        if names[i].startswith(prefix):
            out.append(rows[i])
            if len(out) >= k:
                break
        i += 1
    return out


# ----------------------------------------------------------------------
# Consultas de prueba (todas con SEED)
# ----------------------------------------------------------------------
def pick_cps(rows, count, rng):
    return [rows[rng.randrange(len(rows))].cp for _ in range(count)]


def pick_prefixes(names, count, rng):
    """`count` prefijos de PREFIX_LENGTH letras tomados de nombres al azar.

    Primero se juntan los nombres elegibles (una pasada, O(n)) y luego se
    sortea entre ellos: si no hay ninguno regresa [] en vez de quedarse en un
    ciclo sin fin (datos sucios en la ronda sorpresa). No terminan en
    espacio: el trie normaliza el prefijo (le quita los espacios de los
    extremos) y la línea base compara el texto tal cual."""
    eligible = []
    for name in names:
        if len(name) >= PREFIX_LENGTH and name[PREFIX_LENGTH - 1] != " ":
            eligible.append(name)
    out = []
    if not eligible:
        return out
    while len(out) < count:
        out.append(eligible[rng.randrange(len(eligible))][:PREFIX_LENGTH])
    return out


def pick_typos(names, count, rng):
    """Nombres reales con una letra cambiada: lo que escribiría un usuario.
    [] si ningún nombre tiene 5 letras o más (mismo motivo que arriba)."""
    eligible = []
    for name in names:
        if len(name) >= 5:
            eligible.append(name)
    out = []
    if not eligible:
        return out
    while len(out) < count:
        name = eligible[rng.randrange(len(eligible))]
        pos = rng.randrange(len(name))
        out.append(name[:pos] + "x" + name[pos + 1:])
    return out


def keys(records):
    """Identidad estable de una lista de registros, para compararlas."""
    out = []
    for r in records:
        out.append((r.cp, r.neighborhood, r.municipality))
    return sorted(out)


# ----------------------------------------------------------------------
# Casos
# ----------------------------------------------------------------------
def bench_exact(rows, n, repeats, rng, add):
    table = build_hash(rows)
    avl = build_tree(AVLTree, rows)
    cps = pick_cps(rows, EXACT_QUERIES, rng)
    linear_cps = cps[:EXACT_LINEAR_QUERIES]

    # Verificación: las tres respuestas coinciden.
    for cp in cps[:5]:
        expected = keys(linear_exact(rows, cp))
        if keys(table.get(cp)) != expected or keys(avl.search(cp)) != expected:
            raise AssertionError("búsqueda exacta no coincide para %s" % cp)
    if table.get("00000-no-existe") != [] or linear_exact(rows, "99999x") != []:
        raise AssertionError("un CP inexistente debe regresar []")

    def run_hash():
        for cp in cps:
            table.get(cp)

    def run_avl():
        for cp in cps:
            avl.search(cp)

    def run_linear():
        for cp in linear_cps:
            linear_exact(rows, cp)

    add("exact_search", "hash", n, "query_s", best_time(run_hash, repeats) / len(cps))
    add("exact_search", "avl", n, "query_s", best_time(run_avl, repeats) / len(cps))
    add("exact_search", "linear", n, "query_s",
        best_time(run_linear, repeats) / len(linear_cps))

    longest, average, load = chain_stats(table)
    add("exact_search", "hash", n, "max_chain", longest)
    add("exact_search", "hash", n, "avg_chain", average)
    add("exact_search", "hash", n, "load_factor", load)
    add("exact_search", "hash", n, "distinct_keys", table.size())


def bench_autocomplete(rows, names, n, repeats, rng, trie, add, log=print):
    prefixes = pick_prefixes(names, AUTOCOMPLETE_QUERIES, rng)
    if not prefixes:
        log("   aviso: ningún nombre tiene %d letras; se salta autocompletar (n = %d)" % (PREFIX_LENGTH, n))
        return
    linear_prefixes = prefixes[:AUTOCOMPLETE_LINEAR_QUERIES]

    # Verificación: mismas colonias (el trie las da en orden alfabético y la
    # línea base en el del archivo; con k = todo coinciden como conjunto).
    for p in prefixes[:5]:
        expected = keys(linear_autocomplete(rows, names, p, n))
        if keys(trie.autocomplete(p, n)) != expected:
            raise AssertionError("autocompletar no coincide para %r" % p)

    def run_trie():
        for p in prefixes:
            trie.autocomplete(p, K)

    def run_linear():
        for p in linear_prefixes:
            linear_autocomplete(rows, names, p, K)

    add("autocomplete", "trie", n, "query_s", best_time(run_trie, repeats) / len(prefixes))
    add("autocomplete", "linear", n, "query_s",
        best_time(run_linear, repeats) / len(linear_prefixes))


def bench_fuzzy(rows, names, n, repeats, rng, trie, add, log=print):
    typos = pick_typos(names, FUZZY_QUERIES, rng)
    if not typos:
        log("   aviso: ningún nombre tiene 5 letras o más; se salta fuzzy (n = %d)" % n)
        return
    checked = min(5, len(typos))
    scan_typos = typos[:FUZZY_SCAN_QUERIES]
    for tol in FUZZY_TOLERANCES:
        case = "fuzzy_d%d" % tol

        # Verificación y fracción de nodos visitados.
        visited = 0
        for q in typos[:checked]:
            stats = FuzzyStats()
            pruned = fuzzy_search(trie, q, tol, stats=stats)
            visited += stats.visited
            expected = fuzzy_scan(rows, q, tol)
            if sorted(keys([r for _, r in pruned])) != sorted(keys([r for _, r in expected])):
                raise AssertionError("fuzzy no coincide para %r (d=%d)" % (q, tol))

        def run_trie():
            for q in typos:
                fuzzy_search(trie, q, tol)

        def run_scan():
            for q in scan_typos:
                fuzzy_scan(rows, q, tol)

        add(case, "trie_pruned", n, "query_s", best_time(run_trie, repeats) / len(typos))
        add(case, "trie_pruned", n, "visited_fraction",
            visited / (checked * trie.node_count()))
        scan_repeats = repeats if n <= 10_000 else 1
        add(case, "linear", n, "query_s",
            best_time(run_scan, scan_repeats) / len(scan_typos))


def bench_build(rows, n, repeats, add):
    add("build", "hash", n, "build_s", best_time(lambda: build_hash(rows), repeats))
    add("build", "trie", n, "build_s", best_time(lambda: build_trie(rows), repeats))
    # El AVL no se repite aquí: su construcción y memoria ya salen una sola vez
    # en felipe_bench (caso range), con la misma build_tree y los mismos tamaños.
    add("build", "hash", n, "peak_bytes", peak_memory(lambda: build_hash(rows)))
    add("build", "trie", n, "peak_bytes", peak_memory(lambda: build_trie(rows)))
    trie = build_trie(rows)
    add("build", "trie", n, "nodes", trie.node_count())
    add("build", "trie", n, "distinct_names", trie.word_count())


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

    path = data_source.DATA_PATH
    if os.path.exists(path):
        loaded = load_records(path, None)      # n real del catálogo, no el de la fuente
        add("build", "load_records", len(loaded), "build_s",
            best_time(lambda: load_records(path, None), min(repeats, 3)))

    for size in sizes:
        n = len(records) if size is None or size > len(records) else size
        rows = records[:n]
        names = [normalize(r.neighborhood) for r in rows]   # fuera de la medición
        rng = random.Random(SEED)
        log("n = %d ..." % n)
        t0 = time.perf_counter()
        bench_build(rows, n, repeats, add)
        trie = build_trie(rows)
        bench_exact(rows, n, repeats, rng, add)
        bench_autocomplete(rows, names, n, repeats, rng, trie, add, log)
        bench_fuzzy(rows, names, n, repeats, rng, trie, add, log)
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
            return "%.4f ms" % (v * 1000) if v < 1 else "%.2f s" % v
        if row["metric"] in ("visited_fraction", "load_factor"):
            return "%.4f" % v
        if row["metric"] == "avg_chain":
            return "%.2f" % v
        return "{:,}".format(int(v))

    log("")
    log("%-14s %-13s %8s %-17s %s" % ("caso", "estructura", "n", "métrica", "valor"))
    for row in results:
        log("%-14s %-13s %8d %-17s %s" % (row["case"], row["structure"], row["n"],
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
    print("\nEscrito en %s" % path)


if __name__ == "__main__":
    main()
