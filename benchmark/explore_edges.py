"""Exploración con datos reales: ¿qué es una arista del grafo? (Gabriel)

Uso, desde la raíz del repositorio:
    python -m benchmark.explore_edges

Prioridad 1 de docs/plan/gabriel.md: antes de escribir core/graph.py, contar
con el catálogo real cuántas oficinas postales (c_oficina) reparten en más de
un municipio. Si son pocas, el plan B une los municipios que comparten el
prefijo de 3 dígitos del CP. Se imprimen las dos opciones y su unión, con la
conectividad que dejan, porque BFS y Dijkstra solo sirven dentro de una
misma componente conexa.

Es un script exploratorio: usa dict, set y sorted(), que el plan permite
fuera de core/. No lo usa el Engine.

Supuestos (se declaran en el reporte):
- Nodo = municipio, con clave "municipio, estado": hay nombres repetidos en
  varios estados (p. ej. Benito Juárez).
- Peso de una arista = |CP mediano de un municipio - CP mediano del otro|.
  El CP mediano es la mediana baja de los CP distintos del municipio: con un
  número par se toma el menor de los dos centrales, así el peso es entero.
"""

import os
import sys

from core.record import LoadReport, load_records

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_PATH = os.path.join(ROOT, "data", "CPdescarga.txt")
FOCUS = "Mérida, Yucatán"
TOP = 5
SIZE_BINS = ((1, 1, "1"), (2, 2, "2"), (3, 5, "3-5"), (6, 10, "6-10"),
             (11, 10**9, "más de 10"))


def municipality_key(record):
    """Clave del nodo: 'municipio, estado'."""
    return "%s, %s" % (record.municipality, record.state)


def group_records(records):
    """Una sola pasada: CP distintos y estado de cada municipio, municipios
    por oficina y municipios por prefijo de 3 dígitos del CP."""
    cps, state_of, by_office, by_prefix = {}, {}, {}, {}
    missing_office = 0
    for r in records:
        key = municipality_key(r)
        cps.setdefault(key, set()).add(r.cp)
        state_of[key] = r.state
        by_prefix.setdefault(r.cp[:3], set()).add(key)
        if r.office:
            by_office.setdefault(r.office, set()).add(key)
        else:
            missing_office += 1
    return cps, state_of, by_office, by_prefix, missing_office


def lower_median(values):
    ordered = sorted(values)
    return ordered[(len(ordered) - 1) // 2]


def clique_edges(groups):
    """Un grupo de k municipios aporta sus k(k - 1)/2 pares. Un par que se
    repite en varios grupos es una sola arista."""
    edges = set()
    for members in groups.values():
        ordered = sorted(members)
        for i in range(len(ordered)):
            for j in range(i + 1, len(ordered)):
                edges.add((ordered[i], ordered[j]))
    return edges


def components(nodes, edges):
    """Unión-búsqueda con compresión de caminos. Regresa los tamaños de las
    componentes, de mayor a menor, y el tamaño de la componente de cada nodo.
    Un municipio aislado es una componente de 1."""
    parent = {node: node for node in nodes}

    def find(node):
        while parent[node] != node:
            parent[node] = parent[parent[node]]
            node = parent[node]
        return node

    for a, b in edges:
        root_a, root_b = find(a), find(b)
        if root_a != root_b:
            parent[root_a] = root_b
    count = {}
    for node in nodes:
        root = find(node)
        count[root] = count.get(root, 0) + 1
    size_of = {node: count[find(node)] for node in nodes}
    return sorted(count.values(), reverse=True), size_of


def size_histogram(groups):
    parts = []
    for low, high, label in SIZE_BINS:
        count = sum(1 for members in groups.values() if low <= len(members) <= high)
        parts.append("%s: %s" % (label, format(count, ",")))
    return " · ".join(parts)


def pct(part, whole):
    return 100.0 * part / whole if whole else 0.0


def describe_groups(groups, log):
    shared = sum(1 for members in groups.values() if len(members) > 1)
    log("Grupos: %s; con 2 o más municipios: %s (%.1f %%)" % (
        format(len(groups), ","), format(shared, ","), pct(shared, len(groups))))
    log("Municipios por grupo -> %s" % size_histogram(groups))
    biggest = sorted(groups.items(), key=lambda item: (-len(item[1]), item[0]))[:TOP]
    for name, members in biggest:
        sample = "; ".join(sorted(members)[:3])
        log("  %s: %d municipios (%s; ...)" % (name, len(members), sample))


def describe_graph(edges, medians, state_of, log):
    """Conectividad y pesos del grafo que dejan estas aristas."""
    nodes = list(medians)
    degree = {}
    for a, b in edges:
        degree[a] = degree.get(a, 0) + 1
        degree[b] = degree.get(b, 0) + 1
    cross_state = sum(1 for a, b in edges if state_of[a] != state_of[b])
    log("Aristas: %s (entre estados distintos: %s)" % (
        format(len(edges), ","), format(cross_state, ",")))
    isolated = len(nodes) - len(degree)
    log("Municipios aislados (grado 0): %s de %s (%.1f %%)" % (
        format(isolated, ","), format(len(nodes), ","), pct(isolated, len(nodes))))
    if degree:
        hub = max(degree, key=lambda node: (degree[node], node))
        log("Grado máximo: %d (%s)" % (degree[hub], hub))
    sizes, size_of = components(nodes, edges)
    non_trivial = sum(1 for s in sizes if s > 1)
    log("Componentes conexas: %s (%s con 2 o más municipios); la mayor: %s (%.1f %%)" % (
        format(len(sizes), ","), format(non_trivial, ","), format(sizes[0], ","),
        pct(sizes[0], len(nodes))))
    if FOCUS in size_of:
        log("La componente de %s tiene %s municipios" % (FOCUS, format(size_of[FOCUS], ",")))
    weights = sorted(abs(medians[a] - medians[b]) for a, b in edges)
    if weights:
        zero = sum(1 for w in weights if w == 0)
        log("Peso |dif. de CP mediano|: mínimo %s, mediana %s, máximo %s; con peso 0: %d" % (
            format(weights[0], ","), format(weights[(len(weights) - 1) // 2], ","),
            format(weights[-1], ","), zero))


def main(path=DATA_PATH, log=print):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")  # acentos en la consola de Windows
    report = LoadReport()
    records = load_records(path, None, report)
    cps, state_of, by_office, by_prefix, missing_office = group_records(records)
    medians = {key: int(lower_median(values)) for key, values in cps.items()}

    log("Catálogo: %s registros cargados, %s saltados; %s municipios, %s estados" % (
        format(report.loaded, ","), format(report.skipped, ","),
        format(len(cps), ","), format(len(set(state_of.values())), ",")))
    log("Registros sin oficina: %s" % format(missing_office, ","))

    office_edges = clique_edges(by_office)
    prefix_edges = clique_edges(by_prefix)
    options = (
        ("Opción A: comparten oficina (c_oficina)", by_office, office_edges),
        ("Plan B: comparten prefijo de 3 dígitos del CP", by_prefix, prefix_edges),
        ("A o B: comparten oficina o prefijo", None, office_edges | prefix_edges),
    )
    for title, groups, edges in options:
        log("")
        log("== %s ==" % title)
        if groups is not None:
            describe_groups(groups, log)
        describe_graph(edges, medians, state_of, log)
    log("")
    log("Aristas en A y B a la vez: %s; solo en A: %s; solo en B: %s" % (
        format(len(office_edges & prefix_edges), ","),
        format(len(office_edges - prefix_edges), ","),
        format(len(prefix_edges - office_edges), ",")))


if __name__ == "__main__":
    main()
