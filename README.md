# MeridaSearch

A search engine for Mexico's postal code catalog (159,527 rows from Correos de
México), built by **Group 11** for **Yucatán Data Labs**. The pitch is simple:
the right data structure beats brute force, and we measured it.

## Quick start

```bash
# 1. the catalog lives in data_source/CPdescarga.txt (already in the repo)
# 2. the live demo (interactive menu)
python demo.py

# 3. the scripted tour (no typing, good for the pitch)
python demo.py --pitch

# 4. the tests
python -m unittest discover -t . -s . -v

# 5. the benchmark and its charts
python -m benchmark.runner
python -m benchmark.make_charts
```

Only the Python standard library is used by the engine. `matplotlib» is needed
**only** to draw the charts (`pip install -r requirements.txt»).

## What is inside

| Module | Requirement | Our answer | File |
|---|---|---|---|
| A · Storage | Linear structure of our own design | `DynamicArray», a growable array that doubles when full | `module_a_storage_indexes/records.py» |
| A · Hash table | Exact lookup by postal code | Separate chaining, hand-written FNV-1a hash, resize at load 0.75 | `module_a_storage_indexes/hash_table.py» |
| A · BST | Range queries (97000–97299) | Plain BST, iterative insert/search/range | `module_a_storage_indexes/bst.py» |
| A · Trie | Autocomplete by neighborhood | Accent- and case-insensitive, children in linear lists | `module_a_storage_indexes/trie.py» |
| B · Sorting | Three families | Insertion (quadratic), merge (divide and conquer), heap (heap-based) | `module_b_sorting_ranking/sorting.py» |
| B · Multi-key | Sort by municipality, then neighborhood | `make_key("municipality", "neighborhood")» | `module_b_sorting_ranking/sorting.py» |
| B · Top-K | Ranking with a heap | Size-K min-heap, O(n log K) | `module_b_sorting_ranking/ranking.py» |
| C · Graph | Neighborhoods/municipalities as a graph | 2,478 municipalities, postal-zone edges | `module_c_graph/graph.py» |
| C · BFS | Everything within N hops | `bfs_within(graph, start, max_hops)» | `module_c_graph/algorithms.py» |
| C · Shortest path | Weighted route | Dijkstra on our own `MinHeap» | `module_c_graph/algorithms.py» |
| D · Stack | Undo/redo of queries | `Stack» + `QueryHistory» (undo and redo stacks) | `module_d_history/history.py» |
| D · Queue | Batch of pending queries | Circular `Queue», `run_pending()» | `module_d_history/pending_queue.py» |
| Booster | LRU cache with measured hit rate | Hash table + doubly linked list | `booster/lru_cache.py» |
| Benchmark | Brute force vs indexes, 4 sizes, 3 query types | Time and peak memory | `benchmark/runner.py» |

`engine.py» wires everything together, and `demo.py» is the live demo.

## Benchmark (the heart of the project)

Same query set, same data, two implementations: a full scan (the old system)
and our index. Times are microseconds per query, best of 3 runs.

| n | Exact: brute | Exact: hash | Range: brute | Range: BST | Prefix: brute | Prefix: trie |
|---:|---:|---:|---:|---:|---:|---:|
| 1,000 | 50.7 µs | 0.60 µs | 91.3 µs | 22.9 µs | 1,100.9 µs | 24.4 µs |
| 10,000 | 510.6 µs | 0.59 µs | 917.1 µs | 105.2 µs | 6,938.6 µs | 25.5 µs |
| 50,000 | 2,668.2 µs | 0.61 µs | 4,581.2 µs | 250.0 µs | 15,195.4 µs | 24.5 µs |
| 159,527 | 8,690.0 µs | 0.66 µs | 14,531.7 µs | 322.0 µs | 23,801.7 µs | 21.6 µs |

At the full catalog the index is **~13,000× faster** for exact lookup,
**~45×** for range queries and **~1,100×** for autocomplete. Brute force grows
with n; the index stays flat.

Charts (pink, as requested):

| File | What it shows |
|---|---|
| `benchmark/figures/exact.png» | Brute force vs hash table, log-log |
| `benchmark/figures/range.png» | Brute force vs BST |
| `benchmark/figures/prefix.png» | Brute force vs trie |
| `benchmark/figures/speedup_full.png» | Speedup at the full catalog |
| `benchmark/figures/memory.png» | Peak memory per structure |
| `benchmark/figures/bst_height.png» | Sorted vs shuffled BST height |
| `module_c_graph/figures/*.png» | BFS reach, BFS rings, Dijkstra route |

## Booster: LRU cache

`booster/lru_cache.py» puts a cache in front of the engine: our `HashTable»
maps a key to a node, and a doubly linked list keeps recency order. On a
realistic workload (600 range queries, 95% from a hot set of 100) it reaches a
**95.5% hit rate** and a **3.3× speedup**. On exact lookups the hash is already
O(1), so the cache adds overhead there; we measured that too and say so in the
report.

## Project layout

```
demo.py                  live demo (menu + --pitch)
engine.py                one facade over modules A-D and the cache
module_a_storage_indexes/  DynamicArray, hash table, BST, trie
module_b_sorting_ranking/  three sorts, multi-key, Top-K heap
module_c_graph/            municipality graph, BFS, Dijkstra, figures
module_d_history/          stack, queue, undo/redo
booster/                   LRU cache
benchmark/                 brute force, runner, charts, results.json
tests/                     module A and B tests
REPORT.md                  technical report (max 6 pages)
AI_LOG.md                  where and how AI was used
src/                       early prototype of modules A and B (kept for history)
```

## Data

`data_source/CPdescarga.txt» is the official Correos de México catalog
(pipe-separated, Latin-1, 159,527 rows). See `data_source/SOURCE.md».

**License note:** Correos de México allows private use but not redistribution.
The catalog is committed here for the course; keep the repository private and
do not publish the data file.

## Fun facts

- The file is already sorted by postal code, so a plain BST fed in file order
  becomes a straight line (height 31,860). We insert in a seeded random order
  instead, which gives a height of 33.
- 159,527 rows, 31,860 distinct postal codes, 32 states, 2,478 municipalities.
- Longest collision chain in our hash table: 5.
