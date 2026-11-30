"""Conteo exploratorio de aristas. Aquí sí se vale dict: no es una estructura del motor.

Cuenta cuántas oficinas postales atienden a más de un municipio y cuántos
pares armaría el plan B (prefijo de 3 dígitos). La decisión que usa el
motor está en core/graph.py (HashTable, sin dict) y tiene que coincidir
con este conteo.

    python scripts/count_offices.py
    python scripts/count_offices.py data/CPdescarga.txt
"""

import sys
from collections import defaultdict

PATH = "data/CPdescarga.txt"


def main(path):
    offices = defaultdict(set)
    prefixes = defaultdict(set)
    municipalities = set()
    names = set()
    rows = 0
    with open(path, encoding="latin-1") as handle:
        header = None
        cp_i = mun_i = state_i = office_i = None
        for line in handle:
            line = line.rstrip("\r\n")
            if header is None:
                if "d_codigo" in line.lower() and "|" in line:
                    header = [part.strip().lower() for part in line.split("|")]

                    def column(name, default):
                        return header.index(name) if name in header else default

                    cp_i = column("d_codigo", 0)
                    mun_i = column("d_mnpio", 3)
                    state_i = column("d_estado", 4)
                    office_i = column("c_oficina", 8)
                continue
            if line.strip() == "":
                continue
            parts = line.split("|")
            if len(parts) <= max(cp_i, mun_i, state_i, office_i):
                continue
            raw = parts[cp_i].strip()
            if not raw.isdigit() or len(raw) > 5:
                continue
            cp = raw.zfill(5)
            municipality = parts[mun_i].strip()
            state = parts[state_i].strip()
            office = parts[office_i].strip()
            if municipality == "" or state == "":
                continue
            key = "%s, %s" % (municipality, state)
            rows += 1
            municipalities.add(key)
            names.add(municipality)
            prefixes[cp[:3]].add(key)
            if office != "":
                offices[office].add(key)

    def clique_edges(groups):
        total = 0
        for members in groups:
            k = len(members)
            if k >= 2:
                total += k * (k - 1) // 2
        return total

    shared = [members for members in offices.values() if len(members) >= 2]
    covered = set()
    for members in shared:
        covered |= members
    print("filas útiles: %d" % rows)
    print("municipios (municipio, estado): %d" % len(municipalities))
    print("nombres de municipio distintos: %d" % len(names))
    print("oficinas: %d" % len(offices))
    print("oficinas con 2+ municipios: %d" % len(shared))
    print("municipios cubiertos por una de esas: %d" % len(covered))
    print("pares si cada oficina fuera un clique (cuenta repetidos): %d" % clique_edges(offices.values()))
    multi_prefix = [members for members in prefixes.values() if len(members) >= 2]
    print("prefijos de 3 dígitos con 2+ municipios: %d" % len(multi_prefix))
    print("pares del plan B (cuenta repetidos): %d" % clique_edges(prefixes.values()))
    if len(shared) >= 30:
        print("decisión: plan A, arista por oficina compartida")
    else:
        print("decisión: plan B, arista por prefijo de 3 dígitos")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else PATH)
