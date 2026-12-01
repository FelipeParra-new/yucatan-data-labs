"""Guardia de las reglas del enunciado en core/ (Gabriel).

CLAUDE.md prohíbe dentro de las estructuras: dict, set, heapq, bisect,
sorted(), list.sort(), queue y deque. Esta prueba recorre el árbol sintáctico
(ast) de cada archivo de core/, así que los comentarios y las docstrings que
mencionan esos nombres no cuentan: solo el código.

Sirve para atrapar lo que se cuela con autocompletado o ediciones rápidas,
que no siempre cargan las reglas del proyecto.
"""

import ast
import os
import unittest

CORE_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "core")
FORBIDDEN_CALLS = ("dict", "set", "sorted")
FORBIDDEN_MODULES = ("heapq", "bisect", "queue", "collections")
FORBIDDEN_NODES = (ast.Dict, ast.Set, ast.DictComp, ast.SetComp)


def violations(source, filename):
    """Lista de (línea, motivo) con lo prohibido que aparece en el código."""
    found = []
    for node in ast.walk(ast.parse(source, filename)):
        if isinstance(node, FORBIDDEN_NODES):
            found.append((node.lineno, "literal o comprensión de dict/set"))
        elif isinstance(node, ast.Call):
            func = node.func
            if isinstance(func, ast.Name) and func.id in FORBIDDEN_CALLS:
                found.append((node.lineno, "%s()" % func.id))
            elif isinstance(func, ast.Attribute) and func.attr == "sort":
                found.append((node.lineno, ".sort()"))
        elif isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name.split(".")[0] in FORBIDDEN_MODULES:
                    found.append((node.lineno, "import %s" % alias.name))
        elif isinstance(node, ast.ImportFrom):
            if (node.module or "").split(".")[0] in FORBIDDEN_MODULES:
                found.append((node.lineno, "from %s import ..." % node.module))
    return found


class CoreRulesTest(unittest.TestCase):
    def test_core_uses_no_forbidden_structures(self):
        report = []
        for name in sorted(os.listdir(CORE_DIR)):
            if not name.endswith(".py"):
                continue
            path = os.path.join(CORE_DIR, name)
            with open(path, encoding="utf-8") as f:
                for line, reason in violations(f.read(), path):
                    report.append("core/%s:%d %s" % (name, line, reason))
        self.assertEqual(report, [], "\n" + "\n".join(report))

    def test_detector_catches_each_rule(self):
        sample = (
            "import heapq\n"
            "from collections import deque\n"
            "a = {}\n"
            "b = {1, 2}\n"
            "c = dict()\n"
            "d = sorted([3, 1])\n"
            "e = [2, 1]\n"
            "e.sort()\n"
            "f = {k: 1 for k in e}\n"
        )
        lines = sorted(line for line, _ in violations(sample, "<muestra>"))
        self.assertEqual(lines, [1, 2, 3, 4, 5, 6, 8, 9])

    def test_comments_and_docstrings_do_not_count(self):
        sample = '"""No usa dict, set, heapq ni sorted()."""\n# x = sorted(y)\nz = [1]\n'
        self.assertEqual(violations(sample, "<muestra>"), [])


if __name__ == "__main__":
    unittest.main()
