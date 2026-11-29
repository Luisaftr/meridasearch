"""Benchmark harness: brute force vs our indexes.

For every size n we build the three indexes on the first n rows, then run the
same query set twice: once with a full scan (brute force) and once with the
index. We report seconds per query and peak memory per structure.

Run it from the repo root:
    python -m benchmark.runner
"""

import json
import random
import time
import tracemalloc

from module_a_storage_indexes.records import DynamicArray, load_catalog
from module_a_storage_indexes.hash_table import HashTable
from module_a_storage_indexes.bst import BST
from module_a_storage_indexes.trie import Trie, normalize
from benchmark.brute_force import brute_exact, brute_range, brute_prefix

SIZES = (1000, 10000, 50000, None)      # None means "the full catalog"
DEFAULT_PATH = "data_source/CPdescarga.txt"


def build_hash(records):
    table = HashTable()
    for i in range(len(records)):
        table.add_to_group(records[i].postal_code, i)
    return table


def build_bst(records, seed=42):
    """The BST is fed in a seeded random order: the catalog arrives sorted by
    postal code, and a plain BST on sorted input degenerates into a list."""
    tree = BST()
    order = list(range(len(records)))
    random.Random(seed).shuffle(order)
    for i in order:
        tree.insert(int(records[i].postal_code), i)
    return tree


def build_trie(records):
    trie = Trie()
    for i in range(len(records)):
        trie.insert(records[i].neighborhood, i)
    return trie


def build_indexes(records, seed=42):
    """Build the hash table, the BST and the trie for `records`."""
    return (build_hash(records), build_bst(records, seed), build_trie(records))


def make_queries(records, count, seed=7):
    """Draw `count` realistic queries of each type from the data itself."""
    rng = random.Random(seed)
    n = len(records)
    codes, ranges, prefixes = [], [], []
    for _ in range(count):
        record = records[rng.randrange(n)]
        codes.append(record.postal_code)
        start = int(record.postal_code)
        ranges.append((start, start + rng.choice((99, 299, 999))))
        name = normalize(record.neighborhood)
        cut = rng.randint(2, max(2, min(6, len(name))))
        prefixes.append(name[:cut])
    return codes, ranges, prefixes


def _time_per_query(run, queries, repeats):
    """Best-of-`repeats` seconds per query (best filters out OS noise)."""
    best = float("inf")
    for _ in range(repeats):
        start = time.perf_counter()
        for query in queries:
            run(query)
        elapsed = time.perf_counter() - start
        best = min(best, elapsed / len(queries))
    return best


def _peak_memory(build):
    """Peak bytes allocated while `build()` runs (Python objects only)."""
    tracemalloc.start()
    build()
    peak = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    return peak


def _query_budget(n, work=2_000_000):
    """Enough queries to measure, few enough that brute force stays quick."""
    return max(5, min(200, work // n))


def _slice(records, n):
    part = DynamicArray()
    for i in range(n):
        part.append(records[i])
    return part


def run_benchmark(sizes=SIZES, queries=None, repeats=3, verbose=True,
                  path=DEFAULT_PATH, records=None):
    full = records if records is not None else load_catalog(path)
    total = len(full)
    result = {
        "sizes": [],
        "exact": {"brute": [], "index": []},
        "range": {"brute": [], "index": []},
        "prefix": {"brute": [], "index": []},
        "memory": {"records": [], "hash": [], "bst": [], "trie": []},
        "queries": [],
    }

    for size in sizes:
        n = total if size is None else min(size, total)
        part = _slice(full, n)
        count = queries if queries is not None else _query_budget(n)
        codes, ranges, prefixes = make_queries(part, count)
        table, tree, trie = build_indexes(part)

        result["sizes"].append(n)
        result["queries"].append(count)

        result["exact"]["brute"].append(
            _time_per_query(lambda q: brute_exact(part, q), codes, repeats))
        result["exact"]["index"].append(
            _time_per_query(lambda q: table.get(q), codes, repeats))

        result["range"]["brute"].append(
            _time_per_query(lambda q: brute_range(part, q[0], q[1]), ranges, repeats))
        result["range"]["index"].append(
            _time_per_query(lambda q: tree.range_query(q[0], q[1]), ranges, repeats))

        # Prefix scans are the most expensive brute force, so they get a
        # smaller budget; the index side is still measured on the same set.
        prefix_count = max(3, min(count, _query_budget(n, work=600_000)))
        prefix_queries = prefixes[:prefix_count]
        result["prefix"]["brute"].append(
            _time_per_query(lambda q: brute_prefix(part, q), prefix_queries, repeats))
        result["prefix"]["index"].append(
            _time_per_query(lambda q: trie.autocomplete(q, 10), prefix_queries, repeats))

        result["memory"]["records"].append(
            _peak_memory(lambda: _slice(full, n)))
        result["memory"]["hash"].append(
            _peak_memory(lambda: build_hash(part)))
        result["memory"]["bst"].append(
            _peak_memory(lambda: build_bst(part)))
        result["memory"]["trie"].append(
            _peak_memory(lambda: build_trie(part)))

        if verbose:
            print(f"  n = {n:>7,}  ({count} queries/type)")

    if verbose:
        _print_table(result)
    return result


def _print_table(result):
    print()
    print(f"{'n':>9} | {'exact brute':>12} {'exact hash':>12} | "
          f"{'range brute':>12} {'range BST':>12} | {'prefix brute':>13} {'prefix trie':>12}")
    print("-" * 108)
    for i, n in enumerate(result["sizes"]):
        print(f"{n:>9,} | "
              f"{result['exact']['brute'][i]*1e6:>10.1f}us {result['exact']['index'][i]*1e6:>10.1f}us | "
              f"{result['range']['brute'][i]*1e6:>10.1f}us {result['range']['index'][i]*1e6:>10.1f}us | "
              f"{result['prefix']['brute'][i]*1e6:>11.1f}us {result['prefix']['index'][i]*1e6:>10.1f}us")


def save_results(result, path="benchmark/results.json"):
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(result, handle, indent=2)
    return path


def load_results(path="benchmark/results.json"):
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


if __name__ == "__main__":
    print("Benchmark: brute force vs our indexes")
    data = run_benchmark()
    print("\nsaved to", save_results(data))
