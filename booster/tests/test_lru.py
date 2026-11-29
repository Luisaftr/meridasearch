"""Tests for the LRU cache booster (written before the implementation)."""

import unittest

from module_a_storage_indexes.hash_table import HashTable
from booster.lru_cache import LRUCache


class TestHashTableRemove(unittest.TestCase):
    def test_remove_deletes_key_and_keeps_others(self):
        table = HashTable()
        table.put("a", 1)
        table.put("b", 2)
        self.assertTrue(table.remove("a"))
        self.assertIsNone(table.get("a"))
        self.assertEqual(table.get("b"), 2)
        self.assertEqual(len(table), 1)

    def test_remove_missing_key_returns_false(self):
        table = HashTable()
        self.assertFalse(table.remove("nope"))


class TestLRUCache(unittest.TestCase):
    def test_put_then_get_returns_value(self):
        cache = LRUCache(2)
        cache.put("a", 1)
        self.assertEqual(cache.get("a"), 1)

    def test_missing_key_returns_none_and_counts_miss(self):
        cache = LRUCache(2)
        self.assertIsNone(cache.get("x"))
        self.assertEqual(cache.misses, 1)
        self.assertEqual(cache.hits, 0)

    def test_evicts_least_recently_used(self):
        cache = LRUCache(2)
        cache.put("a", 1)
        cache.put("b", 2)
        cache.get("a")          # "a" becomes the most recent
        cache.put("c", 3)       # "b" is the least recent, so it leaves
        self.assertIsNone(cache.get("b"))
        self.assertEqual(cache.get("a"), 1)
        self.assertEqual(cache.get("c"), 3)

    def test_updating_existing_key_does_not_grow(self):
        cache = LRUCache(2)
        cache.put("a", 1)
        cache.put("a", 9)
        self.assertEqual(len(cache), 1)
        self.assertEqual(cache.get("a"), 9)

    def test_capacity_one_keeps_only_last(self):
        cache = LRUCache(1)
        cache.put("a", 1)
        cache.put("b", 2)
        self.assertIsNone(cache.get("a"))
        self.assertEqual(cache.get("b"), 2)

    def test_hit_rate(self):
        cache = LRUCache(2)
        cache.put("a", 1)
        cache.get("a")          # hit
        cache.get("zzz")        # miss
        self.assertAlmostEqual(cache.hit_rate(), 0.5)

    def test_zero_capacity_is_rejected(self):
        with self.assertRaises(ValueError):
            LRUCache(0)
