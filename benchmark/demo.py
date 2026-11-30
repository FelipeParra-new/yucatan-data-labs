"""Guion ejecutable de la demo (3 minutos). Gabriel lo corre; cada quien
explica la consulta de su pilar.

    python -m benchmark.demo

Carga el catálogo, construye hash, trie, AVL y el grafo, y deja en pantalla
una consulta de cada pilar más un undo. No imprime las 150 mil filas.
"""

import time

from core.avl import AVLTree
from core.graph import build_municipality_graph
from core.hash_table import HashTable
from core.history import QueryHistory
from core.record import load_records
from core.trie import Trie

DATA = "data/CPdescarga.txt"
CP = "97000"
LOW, HIGH = "97000", "97299"
PREFIX = "merid"
ORIGIN = "Mérida, Yucatán"
HOPS = 2


def _list(records):
    rows = []
    i = 0
    while i < len(records):
        rows.append(records[i])
        i += 1
    return rows


def main():
    print("Yucatán Data Labs — demo")
    started = time.perf_counter()
    rows = _list(load_records(DATA, None))
    print("Catálogo: %d registros en %.2f s" % (len(rows), time.perf_counter() - started))

    table = HashTable()
    trie = Trie()
    tree = AVLTree()
    for record in rows:
        table.put(record.cp, record)
        trie.insert(record.neighborhood, record)
        tree.insert(record.cp, record)
    graph = build_municipality_graph(rows)
    print("Índices listos en %.2f s" % (time.perf_counter() - started))
    isolated = 0
    i = 0
    while i < graph.node_count():
        if graph.degree(graph.name_of(i)) == 0:
            isolated += 1
        i += 1
    print("Grafo (oficina o prefijo de 3 dígitos): %d municipios · %d aristas · %d aislados"
          % (graph.node_count(), graph.edge_count(), isolated))
    print()

    # Román — búsqueda exacta
    found = table.get(CP)
    print("1. CP %s → %d colonias (hash). La primera: %s, %s"
          % (CP, len(found), found[0].neighborhood if found else "—",
             found[0].municipality if found else ""))

    # Román — autocompletar
    names = trie.autocomplete(PREFIX, 5)
    shown = []
    for record in names:
        label = record.neighborhood
        if label not in shown:
            shown.append(label)
    print("2. Autocompletar %r → %s" % (PREFIX, ", ".join(shown) if shown else "(sin resultados)"))

    # Felipe — rango
    ranged = tree.range_query(LOW, HIGH)
    print("3. CP entre %s y %s → %d registros (AVL, altura %d)"
          % (LOW, HIGH, len(ranged), tree.height()))

    # Gabriel — grafo
    # bfs_hops regresa [(municipio, saltos)], con el origen primero.
    hops = [name for name, _ in graph.bfs_hops(ORIGIN, HOPS)]
    print("4. A %d saltos o menos de %s: %d municipios además del origen. Ejemplos: %s"
          % (HOPS, ORIGIN, len(hops) - 1, ", ".join(hops[1:7])))
    destination = "Kanasín, Yucatán"
    if destination not in hops and len(hops) > 1:
        destination = hops[-1]
    if len(hops) > 1:
        route = graph.shortest_path(ORIGIN, destination)
        if route is not None:
            distance, path = route
            print("   Ruta a %s: %s (peso %s, diferencia de CP medianos)"
                  % (destination, " → ".join(path), distance))
    missing = graph.shortest_path(ORIGIN, "No existe, Ningún estado")
    print("   Municipio inexistente → %s" % missing)

    # Gabriel — historial
    history = QueryHistory(lambda query: table.get(query))
    history.run("97000")
    history.run("01000")
    back = history.undo()
    print("5. Historial: después de 97000 y 01000, undo regresa a %s (%d colonias)"
          % (back.query, len(back.result)))
    history.run("99999")
    print("   Una consulta nueva vacía el rehacer → %s" % history.redo())
    print()
    print("Listo en %.2f s" % (time.perf_counter() - started))


if __name__ == "__main__":
    main()
