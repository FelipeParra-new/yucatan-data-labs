"""AVLTree: BST auto-balanceado (booster de Felipe).

Misma interfaz que BinarySearchTree (insert, search, range_query, height,
size, key_count, comparisons), así que el benchmark y el Engine pueden
usar uno u otro sin cambiar nada. Hereda search, range_query y
keys_in_order del BST: solo cambia cómo se inserta.

Cada nodo guarda su altura. Después de insertar se sube por el camino
recorrido recalculando alturas; si en un nodo el factor de balance
(altura izq. − altura der.) llega a +2 o −2, se aplica una de las cuatro
rotaciones:

    LL  (balance +2, hijo izq. cargado a la izq.)  → rotación a la derecha
    RR  (balance −2, hijo der. cargado a la der.)  → rotación a la izquierda
    LR  (balance +2, hijo izq. cargado a la der.)  → izq. en el hijo, luego der.
    RL  (balance −2, hijo der. cargado a la izq.)  → der. en el hijo, luego izq.

Con eso la altura queda ≤ 1.44 · log₂(n + 2), aunque los CP lleguen
ordenados (donde el BST degenera a altura n).

Complejidad: insert, search O(log n); range_query O(log n + k); height O(1).
Iterativo, sin recursión, sin dict.
"""

from core.bst import BinarySearchTree, BSTNode, _Stack


class AVLNode(BSTNode):
    __slots__ = ("height",)

    def __init__(self, key, record):
        super().__init__(key, record)
        self.height = 1


def _h(node):
    return node.height if node is not None else 0


def _update_height(node):
    left = _h(node.left)
    right = _h(node.right)
    node.height = (left if left > right else right) + 1


def _balance(node):
    return _h(node.left) - _h(node.right)


class AVLTree(BinarySearchTree):
    def __init__(self):
        super().__init__()
        # Contadores para el reporte (cuántas veces se usó cada rotación).
        self.rotations_ll = 0
        self.rotations_rr = 0
        self.rotations_lr = 0
        self.rotations_rl = 0

    # ------------------------------------------------------------------
    # Inserción
    # ------------------------------------------------------------------
    def insert(self, cp, record):
        self._records += 1
        if self.root is None:
            self.root = AVLNode(cp, record)
            self._nodes += 1
            return

        # 1) Bajar como en un BST guardando el camino.
        path = _Stack()
        current = self.root
        while True:
            path.push(current)
            self.comparisons += 1
            if cp < current.key:
                if current.left is None:
                    current.left = AVLNode(cp, record)
                    break
                current = current.left
            elif cp > current.key:
                if current.right is None:
                    current.right = AVLNode(cp, record)
                    break
                current = current.right
            else:
                current.add_record(record)  # CP repetido: la forma no cambia
                return
        self._nodes += 1

        # 2) Subir por el camino: actualizar alturas y rebalancear.
        while not path.is_empty():
            node = path.pop()
            old_height = node.height
            new_root = self._rebalance(node)
            parent = path.peek()
            if parent is None:
                self.root = new_root
            elif parent.left is node:
                parent.left = new_root
            else:
                parent.right = new_root
            # Si no hubo rotación y la altura no cambió, los ancestros
            # tampoco cambian: se puede parar.
            if new_root is node and node.height == old_height:
                break

    # ------------------------------------------------------------------
    # Rotaciones
    # ------------------------------------------------------------------
    def _rebalance(self, node):
        """Recalcula la altura de node y lo rota si hace falta.

        Regresa la nueva raíz de ese subárbol.
        """
        _update_height(node)
        balance = _balance(node)
        if balance > 1:
            if _balance(node.left) >= 0:
                self.rotations_ll += 1
            else:
                self.rotations_lr += 1
                node.left = self._rotate_left(node.left)
            return self._rotate_right(node)
        if balance < -1:
            if _balance(node.right) <= 0:
                self.rotations_rr += 1
            else:
                self.rotations_rl += 1
                node.right = self._rotate_right(node.right)
            return self._rotate_left(node)
        return node

    @staticmethod
    def _rotate_right(y):
        """      y            x
               /   \\        /   \\
              x     C  →   A     y
             / \\                / \\
            A   B              B   C
        """
        x = y.left
        y.left = x.right
        x.right = y
        _update_height(y)
        _update_height(x)
        return x

    @staticmethod
    def _rotate_left(x):
        """    x                y
             /   \\            /   \\
            A     y    →     x     C
                 / \\        / \\
                B   C      A   B
        """
        y = x.right
        x.right = y.left
        y.left = x
        _update_height(x)
        _update_height(y)
        return y

    # ------------------------------------------------------------------
    # Métricas
    # ------------------------------------------------------------------
    def height(self):
        """O(1): la raíz ya sabe su altura. Vacío = 0, solo la raíz = 1."""
        return _h(self.root)

    def rotation_count(self):
        return self.rotations_ll + self.rotations_rr + self.rotations_lr + self.rotations_rl

    def is_balanced(self):
        """Revisa todo el árbol: alturas correctas y |balance| <= 1 en cada nodo.

        O(n); para pruebas, no para el benchmark.
        """
        if self.root is None:
            return True
        # Post-orden iterativo con dos pilas: los hijos se revisan antes que el padre.
        first = _Stack()
        order = _Stack()
        first.push(self.root)
        while not first.is_empty():
            node = first.pop()
            order.push(node)
            if node.left is not None:
                first.push(node.left)
            if node.right is not None:
                first.push(node.right)
        while not order.is_empty():
            node = order.pop()
            left = _h(node.left)
            right = _h(node.right)
            expected = (left if left > right else right) + 1
            if node.height != expected:
                return False
            if left - right > 1 or right - left > 1:
                return False
        return True
