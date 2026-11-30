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

Acentos y mayúsculas: los comparadores de municipio y colonia comparan el
texto pasado por normalize() de Román (core/text.py), así que "Ábalos",
"abalos" y "ABALOS" quedan juntos, en el lugar de la "a". Normalizar
cuesta ~2.5 µs por texto; dentro del compare se haría en cada una de las
~n log n comparaciones. Para ordenar muchos registros conviene
sort_by_municipality_neighborhood, que normaliza una sola vez por registro
(decorar, ordenar, quitar la decoración).
"""

from core.heap import MinHeap
from core.text import normalize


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


def municipality_neighborhood_key(record):
    """Clave normalizada (municipio, colonia): sin acentos, en minúsculas y
    sin espacios de más. Es lo que comparan los dos ordenamientos de abajo."""
    return (normalize(record.municipality), normalize(record.neighborhood))


def compare_municipality_neighborhood(a, b):
    """Compara dos Record por municipio y, si empata, por colonia, sin
    importar acentos ni mayúsculas.

    Normaliza en cada llamada: correcto para cualquier sort, pero lento con
    muchos registros. Para el catálogo completo usar
    sort_by_municipality_neighborhood.
    """
    ka = municipality_neighborhood_key(a)
    kb = municipality_neighborhood_key(b)
    if ka < kb:
        return -1
    if ka > kb:
        return 1
    return 0


def compare_first(a, b):
    """Compara pares (clave, valor) solo por la clave; el valor nunca se
    compara (puede ser un Record, que no se puede comparar con <)."""
    if a[0] < b[0]:
        return -1
    if a[0] > b[0]:
        return 1
    return 0


def sort_by_municipality_neighborhood(data, sort=None):
    """Ordena Record por municipio y colonia normalizados, con el sort que
    se elija (merge_sort por defecto). Regresa una lista nueva.

    Decorar-ordenar-quitar decoración: arma pares (clave normalizada,
    registro) normalizando n veces en vez de ~n log n, ordena los pares con
    compare_first y saca los registros. Con merge_sort o insertion_sort el
    resultado es estable: los empates quedan en el orden del archivo.
    """
    if sort is None:
        sort = merge_sort
    n = len(data)
    pairs = [None] * n
    i = 0
    while i < n:
        pairs[i] = (municipality_neighborhood_key(data[i]), data[i])
        i += 1
    ordered = sort(pairs, compare_first)
    out = [None] * n
    i = 0
    while i < n:
        out[i] = ordered[i][1]
        i += 1
    return out
