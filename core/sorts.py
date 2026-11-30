"""Tres algoritmos de ordenamiento de familias distintas (Felipe).

    insertion_sort  cuadrático        O(n²) peor/promedio, O(n) si ya viene ordenado   estable
    merge_sort      divide y vencerás O(n log n) siempre, O(n) memoria extra          estable
    heap_sort       basado en heap    O(n log n) siempre, O(n) memoria (el MinHeap)   NO estable

Los tres reciben compare(a, b) que regresa -1, 0 o 1 (como en la Activity 25)
y regresan una lista NUEVA ordenada; la entrada no se modifica. data puede
ser una list o cualquier cosa con len() y acceso por índice (el DynamicArray
de Román). Sin sorted(), list.sort(), heapq ni bisect.

Estabilidad y multi-clave: un sort estable deja en su orden original a los
elementos que compare considera iguales. Por eso, con merge sort se puede
ordenar por colonia y después por municipio y el resultado queda ordenado
por (municipio, colonia). Con heap sort eso no funciona: el segundo pase
revuelve los empates del primero, así que hay que usar una sola función
que compare las dos claves (compare_municipality_neighborhood).
"""

from core.heap import MinHeap


def default_compare(a, b):
    if a < b:
        return -1
    if a > b:
        return 1
    return 0


def _copy(data):
    n = len(data)
    out = [None] * n
    i = 0
    while i < n:
        out[i] = data[i]
        i += 1
    return out


# ----------------------------------------------------------------------
# Insertion sort
# ----------------------------------------------------------------------
def insertion_sort(data, compare=None):
    """O(n²). Medir solo hasta n = 10,000; arriba se estima."""
    if compare is None:
        compare = default_compare
    out = _copy(data)
    n = len(out)
    i = 1
    while i < n:
        current = out[i]
        j = i - 1
        # > 0 (y no >= 0) es lo que lo hace estable.
        while j >= 0 and compare(out[j], current) > 0:
            out[j + 1] = out[j]
            j -= 1
        out[j + 1] = current
        i += 1
    return out


# ----------------------------------------------------------------------
# Merge sort
# ----------------------------------------------------------------------
def merge_sort(data, compare=None):
    """O(n log n). Recursión de profundidad log₂ n (~17 con 145,000 filas)."""
    if compare is None:
        compare = default_compare
    out = _copy(data)
    if len(out) > 1:
        buffer = [None] * len(out)
        _merge_sort(out, buffer, 0, len(out), compare)
    return out


def _merge_sort(arr, buffer, lo, hi, compare):
    """Ordena arr[lo:hi] usando buffer como espacio auxiliar."""
    if hi - lo < 2:
        return
    mid = (lo + hi) // 2
    _merge_sort(arr, buffer, lo, mid, compare)
    _merge_sort(arr, buffer, mid, hi, compare)
    if compare(arr[mid - 1], arr[mid]) <= 0:
        return  # las dos mitades ya están en orden
    i, j, k = lo, mid, lo
    while i < mid and j < hi:
        # <= 0 toma primero el de la izquierda en un empate: estable.
        if compare(arr[i], arr[j]) <= 0:
            buffer[k] = arr[i]
            i += 1
        else:
            buffer[k] = arr[j]
            j += 1
        k += 1
    while i < mid:
        buffer[k] = arr[i]
        i += 1
        k += 1
    while j < hi:
        buffer[k] = arr[j]
        j += 1
        k += 1
    k = lo
    while k < hi:
        arr[k] = buffer[k]
        k += 1


# ----------------------------------------------------------------------
# Heap sort
# ----------------------------------------------------------------------
def heap_sort(data, compare=None):
    """O(n log n): heapify en O(n) y n pops de O(log n) con el MinHeap."""
    heap = MinHeap.heapify(data, compare=compare)
    n = len(data)
    out = [None] * n
    i = 0
    while i < n:
        out[i] = heap.pop()[0]
        i += 1
    return out


# ----------------------------------------------------------------------
# Comparadores
# ----------------------------------------------------------------------
def compare_by(*key_funcs):
    """Arma un compare multi-clave a partir de funciones que extraen cada clave.

    compare_by(lambda r: r.state, lambda r: r.municipality) compara por
    estado y, si empata, por municipio. Sirve para la ronda sorpresa
    (nuevo criterio de orden en una línea).
    """
    def compare(a, b):
        for key in key_funcs:
            ka = key(a)
            kb = key(b)
            if ka < kb:
                return -1
            if ka > kb:
                return 1
        return 0
    return compare


def compare_municipality_neighborhood(a, b):
    """Compara por municipio y, si empata, por colonia.

    Supone que Record tiene los atributos municipality y neighborhood.
    Si Román los nombra distinto, solo se cambian estas dos líneas.
    Compara el texto tal cual; cuando exista normalize() conviene
    comparar las versiones normalizadas (sin acentos ni mayúsculas).
    """
    if a.municipality != b.municipality:
        return -1 if a.municipality < b.municipality else 1
    if a.neighborhood != b.neighborhood:
        return -1 if a.neighborhood < b.neighborhood else 1
    return 0
