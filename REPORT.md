# MeridaSearch — Technical Report

**Group 11 · Yucatán Data Labs** · November 2026

## 1. The problem

Yucatán Data Labs needs to search Mexico's postal code catalog (159,527 rows
from Correos de México) without scanning every row per query. The old system
does exactly that: one full pass per query. Our goal was to prove, with real
numbers, that the right data structure beats brute force.

## 2. Architecture

The engine is a thin facade (`engine.py») over four modules and one booster:

```
catalog (CPdescarga.txt)
        │
        ▼
DynamicArray ──► HashTable (exact)   BST (range)   Trie (autocomplete)
        │
        ├──► MinHeap ──► Top-K ranking
        ├──► Graph ────► BFS (N hops) + Dijkstra (weighted route)
        ├──► Stack + Queue ──► undo/redo and pending batches
        └──► LRU cache (HashTable + doubly linked list)
```

Every structure stores **indices** into the `DynamicArray», never copies of the
records. That keeps memory predictable and lets one record be reached from
several indexes.

## 3. Design decisions

### 3.1 Module A — storage and indexes

- **DynamicArray.** A growable array that doubles its capacity when full, so
  appends are O(1) amortized. It is the backbone of every other structure.
- **Hash table.** Separate chaining (a linked list per bucket), a hand-written
  FNV-1a hash, and a resize when the load factor passes 0.75. We never call
  Python's `hash()». Longest chain on the full catalog: **5**.
- **BST.** Plain, iterative insert/search/range. The catalog arrives **sorted by
  postal code**, so inserting in file order degenerates into a list: at n =
  3,000 the height is **1,460** (one node per distinct code). We insert in a
  seeded random order instead: height **23** at n = 3,000 and **33** on the full
  catalog. This is exactly the trade-off the AVL booster would remove.
- **Trie.** Accent- and case-insensitive (NFD normalization), children kept in
  small linear lists instead of `dict». About 690k nodes on the full catalog.

### 3.2 Module B — sorting and ranking

Three families, all returning a new array so the input is untouched:

| Algorithm | Family | Time | Space | Stable |
|---|---|---|---|---|
| Insertion sort | quadratic | O(n²) | O(1) | yes |
| Merge sort | divide and conquer | O(n log n) | O(n) | yes |
| Heap sort | heap-based | O(n log n) | O(1) | no |

Multi-key sorting uses `make_key("municipality", "neighborhood")», which
normalizes accents and case. Top-K keeps a **min-heap of size K**: when a better
candidate arrives it replaces the weakest, so the cost is O(n log K) instead of
O(n log n).

### 3.3 Module C — graph

Nodes are the **2,478 municipalities** (labelled "Municipality, State", because
names repeat across states). The catalog has no coordinates, so postal codes are
our proxy for geography:

| Edge | Rule | Weight |
|---|---|---|
| Same zone | Two municipalities share the first 3 digits of a postal code | 1 |
| Next zone | A code is followed, in numeric order, by a code of another municipality | 2 + gap // 100 |

The weight is the cost of moving through the postal system: 1 inside a zone,
2 or more across a border. The "next zone" edges also make the graph connected.
We tried and dropped two alternatives: "share a delivery office" split the
country into 724 islands, and "only consecutive codes" produced a single chain
where BFS was meaningless.

BFS answers "everything within N hops"; Dijkstra (on our own `MinHeap», with
lazy deletion) answers the cheapest weighted route. Full graph: 2,478 nodes,
10,437 edges, built in about 2.7 s.

### 3.4 Module D — history

- **Stack** on the `DynamicArray»: undo and redo are two stacks. Running a new
  query clears the redo stack, like a text editor.
- **Queue**: a circular buffer that doubles when full, so enqueue and dequeue
  are O(1) amortized. `run_pending()» drains the batch oldest first.
- The history receives an `executor» function, so it does not know how to
  search; the engine plugs in without changing the module.

### 3.5 Booster — LRU cache

Our own `HashTable» maps a key to a node and a doubly linked list keeps recency
(head = most recent, tail = least recent). On a miss with a full cache, the tail
is evicted and removed from the table. Two sentinel nodes remove the
"first/last node" special cases.

## 4. Complexity

| Structure | Operation | Average | Worst |
|---|---|---|---|
| DynamicArray | append | O(1) amortized | O(n) on resize |
| Hash table | put / get / remove | O(1) | O(n) |
| BST | insert / search | O(log n) | O(n) on sorted input |
| BST | range query | O(log n + k) | O(n) |
| Trie | insert / autocomplete | O(L) / O(L + k) | same |
| Insertion sort | sort | O(n²) | O(n²) |
| Merge sort | sort | O(n log n) | O(n log n) |
| Heap sort | sort | O(n log n) | O(n log n) |
| Top-K heap | rank | O(n log K) | O(n log K) |
| BFS | reach within N hops | O(V + E) | O(V + E) |
| Dijkstra | shortest path | O((V + E) log V) | O((V + E) log V) |
| LRU cache | get / put | O(1) | O(1) |
| Brute force | exact / range / prefix | O(n) / O(n) / O(n·L) | same |

(n = rows, k = results, L = word length, V = municipalities, E = edges.)

## 5. Benchmark

### 5.1 Method

For each size n we build the three indexes on the first n rows, then run the
**same query set** twice: once with a full scan (brute force) and once with the
index. Queries are drawn from the data itself (real codes, real ranges, real
prefixes). Time is the best of 3 runs, in microseconds per query. Memory is the
`tracemalloc» peak while building each structure **alone**.

Sizes: n = 1,000 / 10,000 / 50,000 / full catalog (159,527).

### 5.2 Time

| n | Exact: brute | Exact: hash | Range: brute | Range: BST | Prefix: brute | Prefix: trie |
|---:|---:|---:|---:|---:|---:|---:|
| 1,000 | 50.7 µs | 0.60 µs | 91.1 µs | 22.9 µs | 1,105.9 µs | 23.6 µs |
| 10,000 | 514.1 µs | 0.60 µs | 911.7 µs | 102.0 µs | 6,896.9 µs | 25.5 µs |
| 50,000 | 2,611.0 µs | 0.60 µs | 4,581.0 µs | 237.2 µs | 14,779.9 µs | 25.0 µs |
| 159,527 | 8,542.6 µs | 0.60 µs | 14,513.1 µs | 322.8 µs | 23,574.2 µs | 22.0 µs |

At the full catalog: **14,139×** faster for exact lookup, **45×** for range
queries and **1,073×** for autocomplete. Brute force grows with n; the index
stays flat.

![Brute force vs indexes](benchmark/figures/overview.png)

![Speedup](benchmark/figures/speedup_full.png)

### 5.3 Memory (full catalog)

| Structure | Peak memory |
|---|---:|
| DynamicArray (records) | 3.0 MB |
| Hash table | 14.3 MB |
| BST | 16.2 MB |
| Trie | 202.0 MB |

The trie is the memory hog: one node per character of every neighborhood name.
That is the price of O(L + k) autocomplete. If memory mattered more than speed,
a sorted array + binary search would be the cheaper alternative.

![Memory](benchmark/figures/memory.png)

### 5.4 The sorted-input trap

![BST height](benchmark/figures/bst_height.png)

A plain BST on sorted input is a linked list. We avoid it with a seeded shuffle;
an AVL tree would remove the need for the shuffle entirely.

## 6. Booster results

600 range queries, 95% drawn from a hot set of 100, cache capacity 256:

| Metric | Value |
|---|---:|
| Hit rate | 95.5% |
| With cache | 16.4 ms |
| Without cache | 53.6 ms |
| Speedup | 3.3× |

On **exact** lookups the hash table is already O(1), so the cache adds overhead
(measured, not assumed). A cache pays off when the query is expensive and
repeated; that is the honest conclusion.

## 7. Limitations

- **Postal codes are not geography.** Mérida appears next to Uxpanapa, Veracruz,
  because Veracruz's last codes (96xxx) come right before Yucatán's first
  (97xxx), while real neighbors such as Campeche are not linked. Real
  coordinates would fix it.
- **The BST is not balanced.** It depends on a seeded shuffle. Sorted input
  degenerates to O(n) per operation.
- **The trie costs 202 MB** on the full catalog.
- **The graph is built at load time** (about 2.7 s), which is fine for a demo
  but not for a cold start.
- **The benchmark is single-threaded** and measures Python objects, not RSS.

## 8. What we would improve

1. Replace the plain BST with an **AVL tree** (the natural next booster) and
   compare rotations against the shuffle.
2. Add a **file-based index** so the 202 MB trie does not have to live in RAM.
3. Add **fuzzy search** with edit distance, pruned by the trie.
4. Cache the graph queries too (BFS and Dijkstra are milliseconds).
5. Measure RSS with `resource» in addition to `tracemalloc».

## 9. Surprise round readiness

The engine rebuilds every index from whatever file it is given
(`SearchEngine(path=...)»), `load_catalog» skips malformed short lines, and the
demo accepts `--limit». A dirty or larger file changes the numbers, not the
code paths. The benchmark is parameterized by size and query budget, so it can
be re-run on a new file in one command.

## 10. AI log

See `AI_LOG.md». In short: AI assisted with scaffolding, tests, charts and
documentation; the design decisions and the original modules A–D are the team's.
Every number in this report is reproducible with `python -m benchmark.runner».
