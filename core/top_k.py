"""Top-K con un min-heap de tamaño K (Felipe).

Idea: recorrer los n elementos una vez guardando solo los K mejores en
un MinHeap. La raíz del heap es el PEOR de los K mejores; si llega uno
mejor que la raíz, se saca la raíz y entra el nuevo.

    top_k             O(n log K) tiempo, O(K) memoria
    top_k_by_sorting  O(n log n) tiempo, O(n) memoria   (línea base del benchmark)

Con K = 10 y n ≈ 2,500 municipios, log K ≈ 3.3 contra log n ≈ 11.3.

Métrica propuesta: los K municipios con más colonias. Los conteos salen
de la HashTable de Román (municipio → número de colonias); aquí se
reciben ya contados como pares (count, municipality).
"""

from core.heap import MinHeap
from core.sorts import merge_sort


def default_compare(a, b):
    if a < b:
        return -1
    if a > b:
        return 1
    return 0


def top_k(items, k, compare=None):
    """Los k elementos "más grandes" según compare, del mejor al peor.

    items: list o cualquier cosa con len() y acceso por índice.
    compare(a, b): -1, 0 o 1; mayor = mejor.
    k <= 0 o items vacío → []. k > n → todos, ordenados.
    """
    if compare is None:
        compare = default_compare
    n = len(items)
    if k <= 0 or n == 0:
        return []

    heap = MinHeap(compare=compare, capacity=k)
    i = 0
    while i < n:
        item = items[i]
        if heap.size() < k:
            heap.push(item)
        elif compare(item, heap.peek()[0]) > 0:
            heap.pop()
            heap.push(item)
        i += 1

    # El heap sale del peor al mejor; se llena el resultado al revés.
    m = heap.size()
    out = [None] * m
    j = m - 1
    while j >= 0:
        out[j] = heap.pop()[0]
        j -= 1
    return out


def top_k_by_sorting(items, k, compare=None):
    """Línea base: ordenar todo con merge sort y tomar los primeros k."""
    if compare is None:
        compare = default_compare
    if k <= 0 or len(items) == 0:
        return []

    def descending(a, b):
        return compare(b, a)

    ordered = merge_sort(items, descending)
    m = k if k < len(ordered) else len(ordered)
    out = [None] * m
    i = 0
    while i < m:
        out[i] = ordered[i]
        i += 1
    return out


def compare_count_then_name(a, b):
    """Para pares (count, name): más colonias es mejor; si empatan, gana
    el nombre que va primero alfabéticamente. Así el resultado es el
    mismo en cada corrida aunque haya empates.
    """
    if a[0] != b[0]:
        return -1 if a[0] < b[0] else 1
    if a[1] != b[1]:
        return 1 if a[1] < b[1] else -1
    return 0


def top_municipalities(counts, k):
    """Los k municipios con más colonias.

    counts: secuencia de pares (count, municipality), por ejemplo armada
    a partir de la HashTable de Román. Regresa [(count, municipality), ...]
    del que tiene más al que tiene menos.
    """
    return top_k(counts, k, compare_count_then_name)
