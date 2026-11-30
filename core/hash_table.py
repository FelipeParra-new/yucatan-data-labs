class HashNode:
    def __init__(self, key, value):
        self.key = key
        self.values = [value]
        self.next = None


class HashTable:
    def __init__(self, capacity=16, max_load=0.75):
        self.capacity = capacity
        self.max_load = max_load
        self.buckets = [None] * capacity
        self.count = 0

    def hash_key(self, key):
        result = 0
        for character in key:
            result = (result * 31 + ord(character)) % 2147483647
        return result

    def put(self, key, value):
        key = str(key)
        index = self.hash_key(key) % self.capacity
        current = self.buckets[index]
        while current is not None:
            if current.key == key:
                current.values.append(value)
                return
            current = current.next
        node = HashNode(key, value)
        node.next = self.buckets[index]
        self.buckets[index] = node
        self.count += 1
        if self.count / self.capacity > self.max_load:
            self.rehash()

    def get(self, key):
        key = str(key)
        current = self.buckets[self.hash_key(key) % self.capacity]
        while current is not None:
            if current.key == key:
                return current.values[:]
            current = current.next
        return []

    def rehash(self):
        new_capacity = self.capacity * 2
        new_buckets = [None] * new_capacity
        for i in range(self.capacity):
            current = self.buckets[i]
            while current is not None:
                following = current.next
                index = self.hash_key(current.key) % new_capacity
                current.next = new_buckets[index]
                new_buckets[index] = current
                current = following
        self.buckets = new_buckets
        self.capacity = new_capacity

    def items(self):
        pairs = []
        for i in range(self.capacity):
            current = self.buckets[i]
            while current is not None:
                pairs.append((current.key, current.values[:]))
                current = current.next
        return pairs

    def delete(self, key):
        """Quita la clave y regresa sus valores, o None si no estaba.

        O(1) promedio: solo recorre la cadena de esa casilla. Se guarda el
        nodo anterior para saltarse al borrado (si es la cabeza de la cadena,
        la casilla apunta directo al siguiente). No encoge la tabla.
        """
        key = str(key)
        index = self.hash_key(key) % self.capacity
        previous = None
        current = self.buckets[index]
        while current is not None:
            if current.key == key:
                if previous is None:
                    self.buckets[index] = current.next
                else:
                    previous.next = current.next
                self.count -= 1
                return current.values[:]
            previous = current
            current = current.next
        return None

    def size(self):
        return self.count

    def chain_length(self, index):
        length = 0
        current = self.buckets[index]
        while current is not None:
            length += 1
            current = current.next
        return length

    def max_chain_length(self):
        longest = 0
        for i in range(self.capacity):
            length = self.chain_length(i)
            if length > longest:
                longest = length
        return longest

    def average_chain_length(self):
        used = 0
        total = 0
        for i in range(self.capacity):
            length = self.chain_length(i)
            if length > 0:
                used += 1
                total += length
        if used == 0:
            return 0
        return total / used
