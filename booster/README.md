# Booster: LRU cache

A cache in front of the engine, built exactly as the assignment suggests:
**our own hash table + a doubly linked list**.

```python
from booster.lru_cache import LRUCache

cache = LRUCache(256)
cache.put("code:97000", rows)
cache.get("code:97000")     # hit
cache.hit_rate()            # hits / (hits + misses)
```

## How it works

- `HashTable» maps a key to a node, so lookup is O(1).
- The doubly linked list keeps recency: head = most recent, tail = least recent.
- On a miss with a full cache, the tail is evicted and removed from the table.
- Two sentinel nodes remove the "first/last node" special cases.

## Measured

600 range queries, 95% drawn from a hot set of 100, capacity 256:

- hit rate: **95.5%**
- cached: 16.4 ms vs plain: 53.6 ms
- speedup: **3.3×**

On exact lookups the hash table is already O(1), so the cache adds overhead.
That is a real finding, not a bug: a cache pays off when the query is expensive
and repeated.
