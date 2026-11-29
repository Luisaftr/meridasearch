"""Brute force baselines: scan every row, exactly like the old system.

These functions are the "before" side of the benchmark. They are deliberately
naive: no index, no preprocessing, one full pass per query.
"""

from module_a_storage_indexes.records import DynamicArray
from module_a_storage_indexes.trie import normalize


def brute_exact(records, code):
    """Every record whose postal code is exactly `code`."""
    found = DynamicArray()
    for i in range(len(records)):
        if records[i].postal_code == code:
            found.append(i)
    return found


def brute_range(records, low, high):
    """Every record whose postal code is between `low` and `high`."""
    found = DynamicArray()
    for i in range(len(records)):
        code = int(records[i].postal_code)
        if low <= code <= high:
            found.append(i)
    return found


def brute_prefix(records, prefix, limit=10):
    """First `limit` records whose neighborhood starts with `prefix`."""
    wanted = normalize(prefix)
    found = DynamicArray()
    for i in range(len(records)):
        if normalize(records[i].neighborhood).startswith(wanted):
            found.append(i)
            if len(found) >= limit:
                break
    return found
