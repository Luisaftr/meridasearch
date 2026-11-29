"""Strategic booster: an LRU cache in front of the engine.

Why it helps: real users repeat queries (the same postal code, the same
"san" prefix). A cache turns a repeated query into O(1) work.

How it is built (as the assignment asks): our own HashTable maps a key to a
node, and a doubly linked list keeps the recency order. The head is the most
recently used node, the tail is the least recently used one. On a miss we
evict the tail, so the cache never grows past its capacity.
"""

from module_a_storage_indexes.hash_table import HashTable


class _Node:
    __slots__ = ("key", "value", "prev", "next")

    def __init__(self, key, value):
        self.key = key
        self.value = value
        self.prev = None
        self.next = None


class LRUCache:
    def __init__(self, capacity):
        if capacity <= 0:
            raise ValueError("capacity must be positive")
        self.capacity = capacity
        self._map = HashTable()
        # Two sentinels remove every "is it the first/last node?" special case.
        self._head = _Node(None, None)
        self._tail = _Node(None, None)
        self._head.next = self._tail
        self._tail.prev = self._head
        self.hits = 0
        self.misses = 0

    def __len__(self):
        return len(self._map)

    def get(self, key):
        node = self._map.get(key)
        if node is None:
            self.misses += 1
            return None
        self.hits += 1
        self._move_to_front(node)
        return node.value

    def put(self, key, value):
        node = self._map.get(key)
        if node is not None:
            node.value = value
            self._move_to_front(node)
            return
        if len(self._map) >= self.capacity:
            victim = self._tail.prev
            self._unlink(victim)
            self._map.remove(victim.key)
        node = _Node(key, value)
        self._map.put(key, node)
        self._link_front(node)

    def hit_rate(self):
        total = self.hits + self.misses
        return 0.0 if total == 0 else self.hits / total

    def reset_stats(self):
        self.hits = 0
        self.misses = 0

    # ----- linked-list helpers -----
    def _link_front(self, node):
        node.prev = self._head
        node.next = self._head.next
        self._head.next.prev = node
        self._head.next = node

    def _unlink(self, node):
        node.prev.next = node.next
        node.next.prev = node.prev
        node.prev = node.next = None

    def _move_to_front(self, node):
        self._unlink(node)
        self._link_front(node)
