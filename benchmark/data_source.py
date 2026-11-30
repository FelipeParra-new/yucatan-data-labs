"""De dónde salen los registros para medir (temporal, mientras Román sube su lector).

Orden de preferencia:
1. load_records de Román (core/record.py) sobre data/CPdescarga.txt.
2. Un lector mínimo propio sobre data/CPdescarga.txt (solo para medir).
3. Datos sintéticos con la misma forma que el archivo real.

Cuando core/record.py exista, este archivo se puede borrar y usar
load_records directo; el resto del benchmark no cambia porque solo lee
r.cp, r.municipality y r.neighborhood.
"""

import os
import random

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_PATH = os.path.join(ROOT, "data", "CPdescarga.txt")


class BenchRecord:
    __slots__ = ("cp", "neighborhood", "municipality", "state")

    def __init__(self, cp, neighborhood, municipality, state):
        self.cp = cp
        self.neighborhood = neighborhood
        self.municipality = municipality
        self.state = state


def load(seed=26):
    """Regresa (lista de registros en el orden del archivo, nombre de la fuente)."""
    if os.path.exists(DATA_PATH):
        try:
            from core.record import load_records  # pilar de Román
            records = load_records(DATA_PATH, None)
            return [records[i] for i in range(len(records))], "CPdescarga.txt (load_records)"
        except ImportError:
            return _read_minimal(DATA_PATH), "CPdescarga.txt (lector temporal)"
    return synthetic(seed=seed), "sintético (no hay data/CPdescarga.txt)"


def _read_minimal(path):
    """Lee CP, colonia, municipio y estado. Formato SEPOMEX: latin-1, '|',
    línea 1 = aviso legal, línea 2 = encabezado."""
    out = []
    with open(path, encoding="latin-1") as f:
        f.readline()
        f.readline()
        for line in f:
            parts = line.rstrip("\r\n").split("|")
            if len(parts) < 5 or not parts[0].strip():
                continue
            out.append(BenchRecord(parts[0].strip().zfill(5), parts[1].strip(),
                                   parts[3].strip(), parts[4].strip()))
    return out


def synthetic(total_rows=145_000, seed=26):
    """Imita la forma del archivo real: ~32,000 CP distintos en orden
    ascendente, 1 a 8 colonias por CP (~4.5 en promedio) y municipios
    que ocupan bloques contiguos de CP (~2,450 municipios)."""
    rng = random.Random(seed)
    syllables = ["ca", "lo", "ma", "ri", "to", "san", "jo", "se", "lu", "na",
                 "chu", "bur", "itz", "am", "al", "ta", "bri", "sa", "ki", "xo"]
    rows = []
    cp = 1000
    municipality_id = 0
    left_in_municipality = 0
    state_id = 0
    while len(rows) < total_rows and cp <= 99999:
        if left_in_municipality == 0:
            municipality_id += 1
            left_in_municipality = rng.randint(3, 24)
            if municipality_id % 77 == 0:
                state_id += 1
        municipality = "Municipio %04d" % municipality_id
        state = "Estado %02d" % state_id
        for _ in range(rng.randint(1, 8)):
            name = "".join(rng.choice(syllables) for _ in range(rng.randint(2, 4))).title()
            rows.append(BenchRecord("%05d" % cp, name, municipality, state))
        left_in_municipality -= 1
        cp += rng.randint(1, 4)
    return rows[:total_rows]
