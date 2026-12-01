"""Arnés del benchmark (Gabriel): junta todas las mediciones del proyecto.

Uso, desde la raíz del repositorio:
    python -m benchmark.bench                # completo (unos minutos)
    python -m benchmark.bench --quick        # solo n = 1,000 y 1 repetición
    python -m benchmark.bench --no-felipe    # sin rangos, sorts ni Top-K (más rápido)
    python -m benchmark.bench --no-lru       # sin la tasa de aciertos del LRU

Qué hace:
1. Carga el catálogo una sola vez (benchmark/data_source.py).
2. Llama al run() de Felipe (rangos BST/AVL, sorts y Top-K) y al de Román
   (búsqueda exacta con hash y AVL, autocompletar y fuzzy con el trie, y la
   construcción del hash y del trie) con los mismos registros, tamaños y
   repeticiones. Cada dueño mide sus estructuras; sus filas entran tal cual.
3. Llama al run() de benchmark/lru_bench.py: tasa de aciertos del LRU
   (metric = "hit_rate") con los mismos registros y tamaños.
4. Calcula el punto de equilibrio de cada índice contra su versión lineal
   (las filas del LRU no tienen línea base y no entran).
5. Escribe benchmark/results/felipe.csv (las filas de Felipe, para sus
   gráficas) y benchmark/results/bench.csv (todas las filas). Mismo formato
   largo que Felipe: una medición por fila, columnas FIELDS.

Construcción y consulta se miden por separado: build_s es lo que cuesta armar
el índice una vez; query_s es el costo de UNA consulta (el total del lote
dividido entre el número de consultas).

Punto de equilibrio = build_s / (query_s lineal − query_s con índice): cuántas
consultas hacen falta para que lo que se ahorra en cada una pague la
construcción. La línea base es la fila "linear" del mismo caso y n; el
build_s sale de BUILD_SOURCE (Román mide la construcción en el caso
"build", el AVL la mide Felipe en "range"). Si el índice no es más rápido
que la búsqueda lineal, no hay número: el índice nunca se paga y el resumen
lo dice.

dict, set y sorted() aparecen aquí solo para preparar datos u ordenar
resultados, fuera de la medición; nunca dentro de las estructuras.
"""

import argparse
import csv
import os
import sys

from benchmark import data_source
from benchmark import felipe_bench
from benchmark import lru_bench
from benchmark import roman_bench
from benchmark.felipe_bench import FIELDS

SEED = 26
SIZES = (1_000, 10_000, 50_000, None)    # None = todos los registros
REPEATS = 5
RESULTS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results")
BENCH_PATH = os.path.join(RESULTS_DIR, "bench.csv")
LINEAR = "linear"

# (caso, estructura) de la consulta -> (caso, estructura) de donde sale su build_s.
# Lo que no está aquí usa su propio caso (los rangos de Felipe).
BUILD_SOURCE = {
    ("exact_search", "hash"): ("build", "hash"),
    ("exact_search", "avl"): ("range", "AVL"),
    ("autocomplete", "trie"): ("build", "trie"),
    ("fuzzy_d1", "trie_pruned"): ("build", "trie"),
    ("fuzzy_d2", "trie_pruned"): ("build", "trie"),
}
FUZZY_SINGLE_RUN_ABOVE = 10_000     # roman_bench: el fuzzy lineal arriba de esto es de 1 corrida


def build_source(case, structure):
    return BUILD_SOURCE.get((case, structure), (case, structure))


# ----------------------------------------------------------------------
# Punto de equilibrio
# ----------------------------------------------------------------------
def break_even(results):
    """Para cada (caso, n) con una línea base lineal, compara cada índice que
    tenga query_s y un build_s (el de BUILD_SOURCE, en el mismo n). Regresa
    (filas nuevas, notas).

    Filas: metric = "speedup" (query_s lineal / query_s índice) y
    "break_even_queries" (build_s / ahorro por consulta), solo cuando el
    índice sí es más rápido. Notas: texto para el resumen, incluido el caso
    en que el índice nunca se paga y las advertencias del método de Román.
    estimated = 1 si alguna de las mediciones usadas era estimada (el BST
    degenerado de Felipe)."""
    values = {}
    for row in results:
        if row["metric"] in ("build_s", "query_s"):
            values[(row["case"], row["structure"], row["n"], row["metric"])] = row

    rows, notes = [], []
    keys = sorted({(case, n) for case, structure, n, metric in values
                   if structure == LINEAR and metric == "query_s"})
    for case, n in keys:
        linear = values[(case, LINEAR, n, "query_s")]
        structures = sorted({s for c, s, size, m in values
                             if c == case and size == n and s != LINEAR and m == "query_s"})
        for structure in structures:
            build = values.get(build_source(case, structure) + (n, "build_s"))
            query = values[(case, structure, n, "query_s")]
            if build is None:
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

    cases = {case for case, n in keys}
    if "autocomplete" in cases:
        notes.append("autocomplete: el punto de equilibrio es cota superior. La línea base "
                     "es un recorrido con corte en k (para al juntar k resultados), así que "
                     "el ahorro medido por consulta es el mínimo")
    fuzzy_big = sorted({n for case, n in keys
                        if case.startswith("fuzzy") and n > FUZZY_SINGLE_RUN_ABOVE})
    if fuzzy_big:
        notes.append("fuzzy lineal con n = %s: 1 corrida de %d consultas, no el mejor de "
                     "varias (roman_bench, por costo)"
                     % (", ".join(format(n, ",") for n in fuzzy_big),
                        roman_bench.FUZZY_SCAN_QUERIES))
    return rows, notes


# ----------------------------------------------------------------------
# Orquestación
# ----------------------------------------------------------------------
def run_all(sizes=SIZES, repeats=REPEATS, records=None, source=None, with_felipe=True,
            with_lru=True, log=print):
    """Todo en una corrida. Regresa (filas de Felipe, todas las filas, notas)."""
    if records is None:
        records, source = data_source.load(seed=SEED)
    felipe_rows = []        # el run() de Román imprime la fuente
    if with_felipe:
        felipe_rows = felipe_bench.run(sizes=sizes, repeats=repeats, records=records,
                                       source=source, log=log)
    roman_rows = roman_bench.run(sizes=sizes, repeats=repeats, records=records,
                                 source=source, log=log)
    lru_rows = []
    if with_lru:        # sin repeats: la semilla fija la corriente y la tasa
        lru_rows = lru_bench.run(sizes=sizes, records=records, source=source, log=log)
    measured = felipe_rows + roman_rows + lru_rows
    extra, notes = break_even(measured)
    return felipe_rows, measured + extra, notes


def write_csv(results, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(results)
    return path


def format_queries(value):
    """Consultas del punto de equilibrio: enteras desde 10; abajo, con un
    decimal, para que 0.2 no salga como 0 (el fuzzy se paga en la primera)."""
    if value >= 10:
        return format(int(round(value)), ",")
    return "%.1f" % value


def print_summary(results, notes, log=print):
    log("")
    log("%-14s %-12s %9s %14s %14s %10s %18s" % (
        "caso", "índice", "n", "construir", "consulta", "vs lineal", "equilibrio"))
    cell = {}
    for row in results:
        cell[(row["case"], row["structure"], row["n"], row["metric"])] = row
    shown = sorted({(c, s, n) for c, s, n, m in cell if m == "break_even_queries"})
    for case, structure, n in shown:
        def get(metric, key=(case, structure)):
            row = cell.get(key + (n, metric))
            return None if row is None else row["value"]
        estimated = cell[(case, structure, n, "break_even_queries")]["estimated"]
        speedup = get("speedup")    # None si query_s del índice fue 0 (ver break_even)
        build = get("build_s", build_source(case, structure))
        log("%-14s %-12s %9s %11.3f ms %11.4f ms %10s %13s cons.%s" % (
            case, structure, format(n, ","), build * 1000, get("query_s") * 1000,
            "—" if speedup is None else "%.1f×" % speedup,
            format_queries(get("break_even_queries")),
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
