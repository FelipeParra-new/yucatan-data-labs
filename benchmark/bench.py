"""Arnés del benchmark (Gabriel): junta todas las mediciones del proyecto.

Uso, desde la raíz del repositorio:
    python -m benchmark.bench                # completo (unos minutos)
    python -m benchmark.bench --quick        # solo n = 1,000 y 1 repetición
    python -m benchmark.bench --no-felipe    # solo los casos de este archivo

Qué hace:
1. Carga el catálogo una sola vez (benchmark/data_source.py).
2. Corre los casos de este archivo: búsqueda exacta por CP (HashTable de
   Román) y autocompletar por colonia (Trie de Román), cada uno contra
   fuerza bruta sobre la lista.
3. Llama al run() de Felipe (rangos BST/AVL, sorts y Top-K) con los mismos
   registros, en la misma corrida.
4. Llama al run() de benchmark/lru_bench.py: tasa de aciertos del LRU
   (metric = "hit_rate") con los mismos registros y tamaños.
5. Calcula el punto de equilibrio de cada índice contra su versión lineal
   (las filas del LRU no tienen línea base y no entran).
6. Escribe benchmark/results/felipe.csv (las filas de Felipe, para sus
   gráficas) y benchmark/results/bench.csv (todas las filas). Mismo formato
   largo que Felipe: una medición por fila, columnas FIELDS.

Construcción y consulta se miden por separado: build_s es lo que cuesta armar
el índice una vez; query_s es el costo de UNA consulta (el total del lote
dividido entre el número de consultas).

Punto de equilibrio = build_s / (query_s lineal − query_s con índice): cuántas
consultas hacen falta para que lo que se ahorra en cada una pague la
construcción. Si el índice no es más rápido que la búsqueda lineal, no hay
número: el índice nunca se paga y el resumen lo dice.

dict, set y sorted() aparecen aquí solo como línea base o para preparar
datos, nunca dentro de las estructuras.
"""

import argparse
import csv
import os
import random
import sys

from benchmark import data_source
from benchmark import felipe_bench
from benchmark import lru_bench
from benchmark.felipe_bench import FIELDS, best_time, peak_memory
from core.hash_table import HashTable
from core.text import normalize
from core.trie import Trie

SEED = 26
SIZES = (1_000, 10_000, 50_000, None)    # None = todos los registros
REPEATS = 5
QUERIES = 100                            # consultas por lote, iguales para índice y lineal
PREFIX_LENGTH = 3                        # autocompletar con los primeros 3 caracteres
K = 10                                   # resultados del autocompletado
RESULTS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results")
BENCH_PATH = os.path.join(RESULTS_DIR, "bench.csv")
LINEAR = "linear"


# ----------------------------------------------------------------------
# Búsqueda exacta por CP: HashTable vs recorrer la lista
# ----------------------------------------------------------------------
def build_hash(rows):
    table = HashTable()
    for r in rows:
        table.put(r.cp, r)
    return table


def linear_exact(rows, cp):
    return [r for r in rows if r.cp == cp]


def make_exact_queries(rows, count, rng):
    """CP tomados de los propios registros: toda consulta tiene respuesta."""
    return [rows[rng.randrange(len(rows))].cp for _ in range(count)]


def bench_exact(rows, n, repeats, queries, add):
    table = build_hash(rows)
    q = len(queries)

    def run_hash():
        for cp in queries:
            table.get(cp)

    def run_linear():
        for cp in queries:
            linear_exact(rows, cp)

    add("exact", "HashTable", n, "build_s", best_time(lambda: build_hash(rows), repeats))
    add("exact", "HashTable", n, "query_s", best_time(run_hash, repeats) / q)
    add("exact", "HashTable", n, "peak_bytes", peak_memory(lambda: build_hash(rows)))
    add("exact", "HashTable", n, "max_chain", table.max_chain_length())
    add("exact", LINEAR, n, "query_s", best_time(run_linear, repeats) / q)

    # Verificación: el índice da exactamente lo mismo que la fuerza bruta.
    for cp in queries[:10]:
        if table.get(cp) != linear_exact(rows, cp):
            raise AssertionError("HashTable y búsqueda lineal no coinciden en el CP %s" % cp)


# ----------------------------------------------------------------------
# Autocompletar por colonia: Trie vs filtrar y ordenar la lista
# ----------------------------------------------------------------------
def build_trie(rows):
    trie = Trie()
    for r in rows:
        trie.insert(r.neighborhood, r)
    return trie


def normalized_pairs(rows):
    """(nombre normalizado, registro). Se arma fuera de la medición: la
    línea base no paga normalize() en cada consulta, así la comparación
    mide la estructura y no el costo de normalizar."""
    return [(normalize(r.neighborhood), r) for r in rows]


def linear_autocomplete(pairs, prefix, k):
    """Los k primeros en orden alfabético cuyo nombre empieza con prefix:
    lo mismo que Trie.autocomplete, pero recorriendo todo. sorted() es
    estable, así que los empates quedan en el orden del archivo, igual que
    en el trie."""
    prefix = normalize(prefix)
    matches = [p for p in pairs if p[0].startswith(prefix)]
    return [r for _, r in sorted(matches, key=lambda p: p[0])[:k]]


def make_prefixes(rows, count, rng):
    """count prefijos de PREFIX_LENGTH caracteres, sacados de colonias al
    azar. [] si ninguna colonia llega a PREFIX_LENGTH: sin esa revisión el
    while no terminaría. La revisión no consume números de rng, así que con
    SEED salen los mismos prefijos de siempre."""
    if not any(len(normalize(r.neighborhood)) >= PREFIX_LENGTH for r in rows):
        return []
    out = []
    while len(out) < count:
        name = normalize(rows[rng.randrange(len(rows))].neighborhood)
        if len(name) >= PREFIX_LENGTH:
            out.append(name[:PREFIX_LENGTH])
    return out


def bench_autocomplete(rows, n, repeats, prefixes, add):
    trie = build_trie(rows)
    pairs = normalized_pairs(rows)
    q = len(prefixes)

    def run_trie():
        for p in prefixes:
            trie.autocomplete(p, K)

    def run_linear():
        for p in prefixes:
            linear_autocomplete(pairs, p, K)

    add("autocomplete", "Trie", n, "build_s", best_time(lambda: build_trie(rows), repeats))
    add("autocomplete", "Trie", n, "query_s", best_time(run_trie, repeats) / q)
    add("autocomplete", "Trie", n, "peak_bytes", peak_memory(lambda: build_trie(rows)))
    add("autocomplete", "Trie", n, "nodes", trie.node_count())
    add("autocomplete", LINEAR, n, "query_s", best_time(run_linear, repeats) / q)

    for p in prefixes[:10]:
        if trie.autocomplete(p, K) != linear_autocomplete(pairs, p, K):
            raise AssertionError("Trie y búsqueda lineal no coinciden con el prefijo %r" % p)


# ----------------------------------------------------------------------
# Punto de equilibrio
# ----------------------------------------------------------------------
def break_even(results):
    """Para cada (caso, n) con una línea base lineal, compara cada índice que
    tenga build_s y query_s. Regresa (filas nuevas, notas).

    Filas: metric = "speedup" (query_s lineal / query_s índice) y
    "break_even_queries" (build_s / ahorro por consulta), solo cuando el
    índice sí es más rápido. Notas: texto para el resumen, incluido el caso
    en que el índice nunca se paga. estimated = 1 si alguna de las
    mediciones usadas era estimada (el BST degenerado de Felipe)."""
    values = {}
    for row in results:
        if row["metric"] in ("build_s", "query_s"):
            values[(row["case"], row["structure"], row["n"], row["metric"])] = row

    rows, notes = [], []
    keys = sorted({(case, n) for case, structure, n, metric in values if structure == LINEAR})
    for case, n in keys:
        linear = values[(case, LINEAR, n, "query_s")]
        structures = sorted({s for c, s, size, _ in values if c == case and size == n and s != LINEAR})
        for structure in structures:
            build = values.get((case, structure, n, "build_s"))
            query = values.get((case, structure, n, "query_s"))
            if build is None or query is None:
                continue
            estimated = linear["estimated"] or build["estimated"] or query["estimated"]
            source = linear["source"]
            saving = linear["value"] - query["value"]
            if saving <= 0:
                notes.append("%s, %s, n = %s: el índice no es más rápido que la búsqueda "
                             "lineal; nunca se paga" % (case, structure, format(n, ",")))
                continue
            speedup = linear["value"] / query["value"] if query["value"] > 0 else None
            queries = build["value"] / saving
            for metric, value in (("speedup", speedup), ("break_even_queries", queries)):
                if value is not None:
                    rows.append({"case": case, "structure": structure, "n": n, "metric": metric,
                                 "value": value, "estimated": int(estimated), "source": source})
    return rows, notes


# ----------------------------------------------------------------------
# Orquestación
# ----------------------------------------------------------------------
def run(sizes=SIZES, repeats=REPEATS, records=None, source=None, log=print):
    """Corre los casos de este archivo y regresa una lista de filas (FIELDS)."""
    if records is None:
        records, source = data_source.load(seed=SEED)
    results = []

    def add(case, structure, n, metric, value, estimated=False):
        results.append({"case": case, "structure": structure, "n": n, "metric": metric,
                        "value": value, "estimated": int(estimated), "source": source})

    for size in sizes:
        n = len(records) if size is None or size > len(records) else size
        rows = records[:n]
        rng = random.Random(SEED)    # mismas consultas en cada corrida
        log("n = %s: búsqueda exacta y autocompletar ..." % format(n, ","))
        bench_exact(rows, n, repeats, make_exact_queries(rows, QUERIES, rng), add)
        prefixes = make_prefixes(rows, QUERIES, rng)
        if prefixes:
            bench_autocomplete(rows, n, repeats, prefixes, add)
        else:       # sin prefijos, query_s dividiría entre 0
            log("Ojo: n = %s: ninguna colonia tiene %d caracteres; se omite autocompletar"
                % (format(n, ","), PREFIX_LENGTH))
    return results


def run_all(sizes=SIZES, repeats=REPEATS, records=None, source=None, with_felipe=True,
            with_lru=True, log=print):
    """Todo en una corrida. Regresa (filas de Felipe, todas las filas, notas)."""
    if records is None:
        records, source = data_source.load(seed=SEED)
    felipe_rows = []
    if not with_felipe:      # el run() de Felipe ya imprime la fuente
        log("Fuente: %s, %s registros" % (source, format(len(records), ",")))
    if with_felipe:
        felipe_rows = felipe_bench.run(sizes=sizes, repeats=repeats, records=records,
                                       source=source, log=log)
    own_rows = run(sizes=sizes, repeats=repeats, records=records, source=source, log=log)
    lru_rows = []
    if with_lru:        # sin repeats: la semilla fija la corriente y la tasa
        lru_rows = lru_bench.run(sizes=sizes, records=records, source=source, log=log)
    measured = felipe_rows + own_rows + lru_rows
    extra, notes = break_even(measured)
    return felipe_rows, measured + extra, notes


def write_csv(results, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(results)
    return path


def print_summary(results, notes, log=print):
    log("")
    log("%-14s %-10s %9s %14s %14s %10s %18s" % (
        "caso", "índice", "n", "construir", "consulta", "vs lineal", "equilibrio"))
    cell = {}
    for row in results:
        cell[(row["case"], row["structure"], row["n"], row["metric"])] = row
    shown = sorted({(c, s, n) for c, s, n, m in cell if m == "break_even_queries"})
    for case, structure, n in shown:
        def get(metric):
            row = cell.get((case, structure, n, metric))
            return None if row is None else row["value"]
        estimated = cell[(case, structure, n, "break_even_queries")]["estimated"]
        speedup = get("speedup")    # None si query_s del índice fue 0 (ver break_even)
        log("%-14s %-10s %9s %11.3f ms %11.4f ms %10s %13s cons.%s" % (
            case, structure, format(n, ","), get("build_s") * 1000, get("query_s") * 1000,
            "—" if speedup is None else "%.1f×" % speedup,
            format(int(round(get("break_even_queries"))), ","),
            " (est.)" if estimated else ""))
    for note in notes:
        log("Ojo: " + note)


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")  # acentos en la consola de Windows
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--quick", action="store_true", help="solo n = 1,000 y 1 repetición")
    parser.add_argument("--no-felipe", action="store_true",
                        help="no correr rangos, sorts ni Top-K (más rápido)")
    parser.add_argument("--no-lru", action="store_true", help="no medir la tasa de aciertos del LRU")
    args = parser.parse_args()
    sizes, repeats = ((1_000,), 1) if args.quick else (SIZES, REPEATS)
    felipe_rows, results, notes = run_all(sizes=sizes, repeats=repeats,
                                          with_felipe=not args.no_felipe,
                                          with_lru=not args.no_lru)
    if felipe_rows:
        print("\nCSV: %s" % os.path.relpath(felipe_bench.write_csv(felipe_rows)))
    print("CSV: %s" % os.path.relpath(write_csv(results, BENCH_PATH)))
    print_summary(results, notes)


if __name__ == "__main__":
    main()
