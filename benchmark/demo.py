"""Demo en vivo (3 minutos). La corre Gabriel; cada bloque lo explica su dueño.

    python -m benchmark.demo

Antes del reloj carga el catálogo, construye el Engine, imprime «Listo» y
espera Enter. Cada bloque imprime el nombre, espera Enter y muestra sus
consultas: el tiempo en milisegundos y a lo más cinco líneas. El tiempo
total es la suma de esas consultas y no incluye las esperas ni la carga.

`wait` es un callable sin argumentos. En vivo es `input`. Las pruebas pasan
registros sintéticos y su propia espera, y no tocan el catálogo.
"""

import time

from core.history import BatchQueue, QueryHistory
from core.record import load_records
from engine import Engine

DATA = "data/CPdescarga.txt"
MAX_LINES = 5

HISTORY = (
    ("search_cp", "97000"),
    ("autocomplete", "merid", 5),
    ("top_k", 5),
)

BATCH = (
    ("search_cp", "97000"),
    ("rout", "Mérida, Yucatán", "Kanasín, Yucatán"),
    ("route", "Mérida, Yucatán", "Kanasín, Yucatán"),
)


def format_ms(elapsed_ms):
    """El tiempo medido. Si tres decimales redondean un valor positivo a
    0.000, se agregan hasta seis para que la cifra no salga en cero."""
    decimals = 3
    while True:
        text = "%.*f" % (decimals, elapsed_ms)
        if elapsed_ms == 0 or text != "0.000" or decimals >= 6:
            return text
        decimals += 1


def format_call(name, args):
    shown = []
    for arg in args:
        if isinstance(arg, str):
            shown.append('"%s"' % arg)
        else:
            shown.append(str(arg))
    return "%s(%s)" % (name, ", ".join(shown))


def format_query(query):
    return format_call(query[0], query[1:])


def record_line(record):
    return "%s  %s  %s, %s" % (
        record.cp, record.neighborhood, record.municipality, record.state)


def counted(n, singular, plural):
    if n == 1:
        return "1 %s" % singular
    return "%d %s" % (n, plural)


def summarize(result):
    """Una línea para el historial y el lote, sacada del resultado."""
    if result is None:
        return "None"
    if isinstance(result, tuple) and len(result) == 2 and isinstance(result[1], list):
        distance, path = result
        return "%s  %s" % (distance, " → ".join(path))
    if isinstance(result, list):
        return counted(len(result), "resultado", "resultados")
    return str(result)


class _Total:
    def __init__(self):
        self.ms = 0.0

    def add(self, elapsed_ms):
        shown = format_ms(elapsed_ms)
        self.ms += float(shown)
        return shown


def _first(items, n):
    out = []
    i = 0
    while i < len(items) and len(out) < n:
        out.append(items[i])
        i += 1
    return out


def _show(emit, total, label, fn, lines_of, note=None):
    start = time.perf_counter()
    result = fn()
    elapsed_ms = (time.perf_counter() - start) * 1000.0
    suffix = ""
    if note is not None:
        suffix = "  · %s" % note(result)
    emit("%s  %s ms%s" % (label, total.add(elapsed_ms), suffix))
    count = 0
    for line in lines_of(result):
        if count >= MAX_LINES:
            break
        emit("  %s" % line)
        count += 1


def _list_lines(result, render, limit):
    lines = []
    for item in _first(result, limit):
        lines.append(render(item))
    return lines


def _roman(engine, emit, total):
    _show(
        emit, total, format_call("search_cp", ("97000",)),
        lambda: engine.search_cp("97000"),
        lambda result: _list_lines(result, record_line, MAX_LINES),
        lambda result: counted(len(result), "resultado", "resultados"),
    )
    _show(
        emit, total, format_call("search_cp", ("6700",)),
        lambda: engine.search_cp("6700"),
        lambda result: _list_lines(result, record_line, MAX_LINES),
        lambda result: counted(len(result), "resultado", "resultados"),
    )
    _show(
        emit, total, format_call("autocomplete", ("merid", 5)),
        lambda: engine.autocomplete("merid", 5),
        lambda result: _list_lines(result, record_line, MAX_LINES),
        lambda result: counted(len(result), "resultado", "resultados"),
    )

    def fuzzy_line(pair):
        return "%d  %s" % (pair[0], record_line(pair[1]))

    _show(
        emit, total, format_call("fuzzy", ("Garcis", 1)),
        lambda: engine.fuzzy("Garcis", 1),
        lambda result: _list_lines(result, fuzzy_line, MAX_LINES),
        lambda result: counted(len(result), "resultado", "resultados"),
    )


def _felipe(engine, emit, total):
    _show(
        emit, total, format_call("range_cp", ("97000", "97299")),
        lambda: engine.range_cp("97000", "97299"),
        lambda result: _list_lines(result, record_line, 3),
        lambda result: counted(len(result), "registro", "registros"),
    )

    def top_line(pair):
        return "%d  %s" % (pair[0], pair[1])

    _show(
        emit, total, format_call("top_k", (5,)),
        lambda: engine.top_k(5),
        lambda result: _list_lines(result, top_line, MAX_LINES),
        lambda result: counted(len(result), "resultado", "resultados"),
    )


def _route_lines(result):
    if result is None:
        return ["sin camino"]
    distance, path = result
    return ["%s" % distance, " → ".join(path)]


def _snapshot_lines(snap):
    if snap is None:
        return ["None"]
    return ["%s  %s" % (format_query(snap.query), summarize(snap.result))]


def _gabriel(engine, emit, total):
    _show(
        emit, total, format_call("reachable", ("Mérida, Yucatán", 2)),
        lambda: engine.reachable("Mérida, Yucatán", 2),
        lambda result: _list_lines(result, lambda pair: pair[0], MAX_LINES),
        lambda result: counted(len(result), "municipio", "municipios"),
    )
    _show(
        emit, total, format_call("route", ("Mérida, Yucatán", "Kanasín, Yucatán")),
        lambda: engine.route("Mérida, Yucatán", "Kanasín, Yucatán"),
        _route_lines,
    )
    _show(
        emit, total,
        format_call("route", ("Mérida, Yucatán", "Campeche, Campeche")),
        lambda: engine.route("Mérida, Yucatán", "Campeche, Campeche"),
        _route_lines,
    )

    history = QueryHistory(execute=engine.execute)
    for query in HISTORY:
        _show(
            emit, total, "run %s" % format_query(query),
            lambda q=query: history.run(q),
            lambda result: [summarize(result)],
        )
    _show(emit, total, "undo", history.undo, _snapshot_lines)
    _show(emit, total, "redo", history.redo, _snapshot_lines)

    batch = BatchQueue(execute=engine.execute)
    for query in BATCH:
        batch.enqueue(query)

    def batch_lines(results):
        lines = []
        i = 0
        while i < len(BATCH) and i < len(results):
            lines.append("%s → %s" % (format_query(BATCH[i]), summarize(results[i])))
            i += 1
        return lines

    _show(emit, total, "process_all", batch.process_all, batch_lines)


def run_demo(records, wait, emit=print):
    """Construye el Engine, espera y corre los tres bloques.

    Regresa el total en milisegundos, el mismo número que imprime.
    """
    engine = Engine(records)
    emit("Listo")
    wait()
    total = _Total()
    emit("Román")
    wait()
    _roman(engine, emit, total)
    emit("Felipe")
    wait()
    _felipe(engine, emit, total)
    emit("Gabriel")
    wait()
    _gabriel(engine, emit, total)
    emit("Tiempo total: %.6f ms" % total.ms)
    return total.ms


def main():
    run_demo(load_records(DATA), input)


if __name__ == "__main__":
    main()
