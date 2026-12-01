"""Tasa de aciertos del LRU (Gabriel, nivel 3).

Uso:
    python -m benchmark.lru_bench
    python -m benchmark.lru_bench --quick

run(sizes, records, source, log) regresa filas con los FIELDS de
felipe_bench. sizes es el tamaño del catálogo, como en el arnés (None =
todos los registros). Por cada tamaño mide la tasa de aciertos con
capacidad 10, 100 y 1_000, sobre una corriente sesgada y sobre una uniforme.
Una capacidad mayor o igual que los CP distintos se omite: el caché no
desaloja nada y la tasa solo contaría los fallos de la primera vez.

La tasa incluye el arranque en frío. La primera consulta de cada CP es un
fallo inevitable (el caché empieza vacío) y entra en aciertos + fallos.
No es la tasa de régimen, después de llenar el caché.

Corriente sesgada, con SEED = 26: popular_cps baraja los CP distintos y
toma el 2 % (piso de n * 2 // 100, y al menos uno si hay CP). Cada
consulta cae en ese grupo con probabilidad 0.8 y, si no, en cualquier CP
del tramo, incluidos los populares. La uniforme sortea cualquier CP con
la misma semilla. Las capacidades que sí se miden ven las mismas
10_000 consultas. La semilla fija la lista, así que repetirla sobre un
caché vacío da la misma tasa: no hay parámetro de repeticiones.
"""

import argparse
import random
import sys

from benchmark import data_source
from benchmark.felipe_bench import FIELDS
from core.lru import LRUCache

SEED = 26
CAPACITIES = (10, 100, 1_000)
POPULAR_PROBABILITY = 0.8
QUERY_COUNT = 10_000


def popular_count(n):
    """Cuántos CP son populares: el 2 % hacia abajo, y uno si hay alguno."""
    if n <= 0:
        return 0
    count = (n * 2) // 100
    if count < 1:
        return 1
    if count > n:
        return n
    return count


def popular_cps(cps):
    """El 2 % de los CP, elegidos con SEED. El orden de cps no cambia."""
    if not cps:
        return []
    order = list(cps)
    random.Random(SEED).shuffle(order)
    return order[:popular_count(len(cps))]


def make_queries(cps, biased, count):
    """Lista de CP. biased usa el grupo popular; si no, cualquier CP."""
    if not cps or count <= 0:
        return []
    rng = random.Random(SEED)
    if not biased:
        return [cps[rng.randrange(len(cps))] for _ in range(count)]
    popular = popular_cps(cps)
    queries = []
    for _ in range(count):
        if rng.random() < POPULAR_PROBABILITY:
            queries.append(popular[rng.randrange(len(popular))])
        else:
            queries.append(cps[rng.randrange(len(cps))])
    return queries


def distinct_cps(records):
    """CP distintos en el orden de la primera aparición."""
    seen = set()
    cps = []
    for record in records:
        cp = record.cp
        if cp not in seen:
            seen.add(cp)
            cps.append(cp)
    return cps


def hit_rate(capacity, queries):
    """Aciertos del LRU: un fallo guarda el CP para la siguiente consulta."""
    cache = LRUCache(capacity)
    for cp in queries:
        if cache.get(cp) is None:
            cache.put(cp, cp)
    return cache.hit_rate()


def run(sizes=(None,), records=None, source=None, log=print):
    """Corre las capacidades y regresa una lista de filas (FIELDS)."""
    if records is None:
        records, source = data_source.load(seed=SEED)
    if source is None:
        source = ""

    results = []

    def add(case, capacity, n, value):
        results.append({
            "case": case,
            "structure": "lru_%d" % capacity,
            "n": n,
            "metric": "hit_rate",
            "value": value,
            "estimated": 0,
            "source": source,
        })

    for size in sizes:
        n = len(records) if size is None or size > len(records) else size
        cps = distinct_cps(records[:n])
        log("n = %d, %d CP distintos, %d populares" % (n, len(cps), popular_count(len(cps))))
        streams = (
            ("biased", make_queries(cps, True, QUERY_COUNT)),
            ("uniform", make_queries(cps, False, QUERY_COUNT)),
        )
        for capacity in CAPACITIES:
            if capacity >= len(cps):
                log("   capacidad %d: se omite (>= %d CP distintos)" % (capacity, len(cps)))
                continue
            for case, queries in streams:
                rate = hit_rate(capacity, queries)
                add(case, capacity, n, rate)
                log("   %s, capacidad %d: %.4f" % (case, capacity, rate))
    return results


def print_summary(results, log=print):
    log("")
    log("%-10s %-12s %8s %s" % ("corriente", "estructura", "n", "tasa"))
    for row in results:
        log("%-10s %-12s %8d %.4f" % (row["case"], row["structure"], row["n"], row["value"]))


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Tasa de aciertos del LRU")
    parser.add_argument("--quick", action="store_true", help="solo los primeros 1,000 registros")
    args = parser.parse_args()
    sizes = (1_000,) if args.quick else (None,)
    rows = run(sizes=sizes, log=print)
    print_summary(rows)
    missing = [name for name in FIELDS if rows and name not in rows[0]]
    if missing:
        raise SystemExit("faltan columnas: %s" % ", ".join(missing))


if __name__ == "__main__":
    main()
