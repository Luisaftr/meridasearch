"""Tests for the benchmark harness (written before the implementation)."""

import unittest

from module_a_storage_indexes.records import DynamicArray, Record
from benchmark.brute_force import brute_exact, brute_range, brute_prefix
from benchmark.runner import build_indexes, make_queries, run_benchmark


def sample_records():
    rows = [
        ("01000", "San Angel", "Colonia", "Alvaro Obregon", "Ciudad de Mexico", "Ciudad de Mexico", "Urbano"),
        ("01010", "Guadalupe Inn", "Colonia", "Alvaro Obregon", "Ciudad de Mexico", "Ciudad de Mexico", "Urbano"),
        ("01020", "Florida", "Colonia", "Alvaro Obregon", "Ciudad de Mexico", "Ciudad de Mexico", "Urbano"),
        ("97000", "Centro", "Colonia", "Merida", "Yucatan", "Merida", "Urbano"),
        ("97070", "Garcia Gineres", "Colonia", "Merida", "Yucatan", "Merida", "Urbano"),
        ("97200", "San Ramon", "Colonia", "Merida", "Yucatan", "Merida", "Urbano"),
        ("97299", "Chuburna", "Colonia", "Merida", "Yucatan", "Merida", "Urbano"),
        ("97300", "Centro", "Colonia", "Progreso", "Yucatan", "Progreso", "Urbano"),
    ]
    records = DynamicArray()
    for row in rows:
        records.append(Record(*row))
    return records


class TestBruteForceMatchesIndexes(unittest.TestCase):
    def setUp(self):
        self.records = sample_records()
        self.table, self.tree, self.trie = build_indexes(self.records)

    def test_exact_lookup(self):
        for code in ("01000", "97000", "99999"):
            brute = sorted(brute_exact(self.records, code))
            indexed = sorted(self.table.get(code) or [])
            self.assertEqual(brute, indexed)

    def test_range_query(self):
        for low, high in ((97000, 97299), (1000, 1099), (0, 99999)):
            brute = sorted(brute_range(self.records, low, high))
            indexed = sorted(self.tree.range_query(low, high))
            self.assertEqual(brute, indexed)

    def test_prefix_autocomplete(self):
        for prefix in ("san", "centro", "zzz"):
            brute = sorted(brute_prefix(self.records, prefix, limit=10))
            indexed = sorted(self.trie.autocomplete(prefix, limit=10))
            self.assertEqual(brute, indexed)


class TestQueries(unittest.TestCase):
    def test_queries_are_deterministic(self):
        records = sample_records()
        first = make_queries(records, 5, seed=1)
        second = make_queries(records, 5, seed=1)
        self.assertEqual(first, second)

    def test_query_count(self):
        codes, ranges, prefixes = make_queries(sample_records(), 7, seed=1)
        self.assertEqual(len(codes), 7)
        self.assertEqual(len(ranges), 7)
        self.assertEqual(len(prefixes), 7)


class TestRunner(unittest.TestCase):
    def test_covers_every_size_and_query_type(self):
        result = run_benchmark(sizes=(8, 16), queries=3, repeats=1, verbose=False)
        self.assertEqual(result["sizes"], [8, 16])
        for kind in ("exact", "range", "prefix"):
            self.assertEqual(len(result[kind]["brute"]), 2)
            self.assertEqual(len(result[kind]["index"]), 2)
        self.assertEqual(len(result["memory"]["records"]), 2)

    def test_index_is_faster_than_brute_force(self):
        result = run_benchmark(sizes=(200,), queries=20, repeats=2, verbose=False)
        self.assertLess(result["exact"]["index"][0], result["exact"]["brute"][0])
