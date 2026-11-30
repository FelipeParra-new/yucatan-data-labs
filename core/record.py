"""Registro del catálogo de SEPOMEX y su lector (Román).

    load_records(path, limit)   O(n) en las líneas leídas; se detiene al juntar `limit`

El archivo `CPdescarga.txt` viene en latin-1, separado por `|`. Las primeras
líneas son el aviso legal y después el encabezado (d_codigo|d_asenta|...).
Las columnas se buscan por nombre en el encabezado; si alguna falta se usan
las posiciones estándar del catálogo.

Reglas de limpieza:
  - CP siempre texto de 5 dígitos: "6700" -> "06700" (nunca int, para no
    perder el cero a la izquierda).
  - Los espacios sobrantes de cada campo se recortan.
  - Una fila mal formada (pocas columnas, CP vacío o que no son dígitos) no
    truena: se cuenta en el reporte y se sigue con la siguiente.
"""

from core.dynamic_array import DynamicArray
from core.text import normalize_cp

# Nombre de columna en el encabezado -> posición estándar si no se encuentra.
COL_CP = ("d_codigo", 0)
COL_NEIGHBORHOOD = ("d_asenta", 1)
COL_SETTLEMENT_TYPE = ("d_tipo_asenta", 2)
COL_MUNICIPALITY = ("d_mnpio", 3)
COL_STATE = ("d_estado", 4)
COL_CITY = ("d_ciudad", 5)
COL_OFFICE = ("c_oficina", 8)
COL_ZONE = ("d_zona", 13)

HEADER_MARKER = "d_codigo"


class Record:
    __slots__ = (
        "cp",
        "neighborhood",
        "settlement_type",
        "municipality",
        "state",
        "city",
        "zone",
        "office",
    )

    def __init__(self, cp, neighborhood, settlement_type, municipality,
                 state, city, zone, office):
        self.cp = cp
        self.neighborhood = neighborhood
        self.settlement_type = settlement_type
        self.municipality = municipality
        self.state = state
        self.city = city
        self.zone = zone
        self.office = office

    def __repr__(self):
        return "Record(%s, %s, %s)" % (self.cp, self.neighborhood, self.municipality)


class LoadReport:
    """Qué pasó al cargar: líneas de datos leídas, filas buenas y filas malas.

    Se pasa a load_records si se quiere saber cuántas filas se saltaron
    (ronda sorpresa: "valores sucios").
    """

    def __init__(self):
        self.read = 0       # filas de datos vistas después del encabezado
        self.loaded = 0     # filas que se volvieron Record
        self.skipped = 0    # filas mal formadas
        self.padded_cp = 0  # CP al que se le rellenaron ceros ("6700")


def _find_column(header, column):
    """Posición de la columna en el encabezado (sin importar mayúsculas)."""
    name, default = column
    name = name.lower()
    i = 0
    while i < len(header):
        if header[i].strip().lower() == name:
            return i
        i += 1
    return default


def load_records(path, limit=None, report=None):
    """Lee el catálogo y regresa un DynamicArray con los primeros `limit` Records.

    limit=None -> todos. limit<=0 -> arreglo vacío.
    report: LoadReport opcional para contar filas leídas/saltadas.
    """
    records = DynamicArray()
    if report is None:
        report = LoadReport()
    if limit is not None and limit <= 0:
        return records

    cols = None  # posiciones de columnas; se fijan al encontrar el encabezado
    with open(path, encoding="latin-1") as f:
        for line in f:
            line = line.rstrip("\r\n")
            if cols is None:
                # Antes del encabezado: aviso legal y líneas vacías.
                if HEADER_MARKER in line.lower() and "|" in line:
                    header = line.split("|")
                    cols = (
                        _find_column(header, COL_CP),
                        _find_column(header, COL_NEIGHBORHOOD),
                        _find_column(header, COL_SETTLEMENT_TYPE),
                        _find_column(header, COL_MUNICIPALITY),
                        _find_column(header, COL_STATE),
                        _find_column(header, COL_CITY),
                        _find_column(header, COL_ZONE),
                        _find_column(header, COL_OFFICE),
                    )
                    needed = 0
                    for c in cols:
                        if c + 1 > needed:
                            needed = c + 1
                continue

            if line.strip() == "":
                continue
            report.read += 1

            try:
                parts = line.split("|")
                if len(parts) < needed:
                    raise ValueError("pocas columnas")
                raw_cp = parts[cols[0]]
                cp = normalize_cp(raw_cp)
                if cp is None:
                    raise ValueError("CP inválido")
                if cp != raw_cp.strip():
                    report.padded_cp += 1
                record = Record(
                    cp,
                    parts[cols[1]].strip(),
                    parts[cols[2]].strip(),
                    parts[cols[3]].strip(),
                    parts[cols[4]].strip(),
                    parts[cols[5]].strip(),
                    parts[cols[6]].strip(),
                    parts[cols[7]].strip(),
                )
            except (ValueError, IndexError):
                report.skipped += 1
                continue

            records.append(record)
            report.loaded += 1
            if limit is not None and report.loaded >= limit:
                break

    return records
