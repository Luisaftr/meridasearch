"""Unified search engine: one facade over modules A-D plus the LRU booster.

The demo and the benchmark both talk to this class, so the wiring lives in
exactly one place.
"""

import random

from module_a_storage_indexes.records import load_catalog
from module_a_storage_indexes.hash_table import HashTable
from module_a_storage_indexes.bst import BST
from module_a_storage_indexes.trie import Trie
from module_b_sorting_ranking.ranking import (
    count_neighborhoods_by_municipality, collect_counts, top_k)
from module_c_graph.graph import build_municipality_graph
from module_c_graph.algorithms import bfs_within, dijkstra
from module_d_history.history import Query, QueryHistory
from booster.lru_cache import LRUCache

DEFAULT_PATH = "data_source/CPdescarga.txt"


class SearchEngine:
    """Loads the catalog once and answers every query type."""

    def __init__(self, path=DEFAULT_PATH, limit=None, cache_size=256,
                 build_graph=True, seed=42):
        self.records = load_catalog(path, limit)
        self.table = HashTable()
        self.tree = BST()
        self.trie = Trie()
        self._build_indexes(seed)
        self.cache = LRUCache(cache_size)
        self.graph = build_municipality_graph(self.records) if build_graph else None
        self.history = QueryHistory(self.execute)

    def _build_indexes(self, seed):
        for i in range(len(self.records)):
            self.table.add_to_group(self.records[i].postal_code, i)
        # The catalog is sorted by code, so a plain BST would become a list.
        order = list(range(len(self.records)))
        random.Random(seed).shuffle(order)
        for i in order:
            self.tree.insert(int(self.records[i].postal_code), i)
        for i in range(len(self.records)):
            self.trie.insert(self.records[i].neighborhood, i)

    # ----- queries -----
    def exact(self, code):
        ids = self.table.get(code)
        if ids is None:
            return []
        return [self.records[i] for i in ids]

    def range(self, low, high):
        ids = self.tree.range_query(low, high)
        return [self.records[i] for i in ids]

    def autocomplete(self, prefix, limit=10):
        ids = self.trie.autocomplete(prefix, limit)
        return [self.records[i] for i in ids]

    def top_municipalities(self, k=5):
        pairs = collect_counts(count_neighborhoods_by_municipality(self.records))
        return [(count, label) for count, label in top_k(pairs, k)]

    # ----- cache -----
    def _cached(self, key, compute):
        cached = self.cache.get(key)
        if cached is not None:
            return cached
        value = compute()
        self.cache.put(key, value)
        return value

    def cached_exact(self, code):
        # Our HashTable hashes text, so the cache key is a string.
        return self._cached("code:" + code, lambda: self.exact(code))

    def cached_range(self, low, high):
        return self._cached("range:" + str(low) + "-" + str(high),
                            lambda: self.range(low, high))

    def cached_autocomplete(self, prefix, limit=10):
        return self._cached("prefix:" + prefix + ":" + str(limit),
                            lambda: self.autocomplete(prefix, limit))

    # ----- graph -----
    def reachable(self, label, hops):
        node = self.graph.id_of(label)
        if node is None:
            return []
        return [(self.graph.names[n], h)
                for n, h in bfs_within(self.graph, node, hops)]

    def shortest_route(self, start_label, goal_label):
        start = self.graph.id_of(start_label)
        goal = self.graph.id_of(goal_label)
        if start is None or goal is None:
            return None, []
        total, path = dijkstra(self.graph, start, goal)
        if path is None:
            return None, []
        return total, [self.graph.names[n] for n in path]

    # ----- module D adapter -----
    def execute(self, query):
        if query.kind == "code":
            return self.cached_exact(query.argument)
        if query.kind == "range":
            argument = query.argument
            if isinstance(argument, str):
                low, high = argument.split("-")
            else:
                low, high = argument
            return self.cached_range(int(low), int(high))
        if query.kind == "prefix":
            return self.cached_autocomplete(query.argument, 10)
        raise ValueError("unknown query kind: " + str(query.kind))

    def stats(self):
        return {
            "records": len(self.records),
            "codes": len(self.table),
            "bst_keys": len(self.tree),
            "bst_height": self.tree.height(),
            "trie_nodes": self.trie.node_count,
            "municipalities": self.graph.node_count() if self.graph else 0,
            "edges": self.graph.edge_count if self.graph else 0,
        }
