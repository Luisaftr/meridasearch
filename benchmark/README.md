# Benchmark

Brute force vs our indexes, on the same data and the same query set.

```bash
python -m benchmark.runner        # writes benchmark/results.json
python -m benchmark.make_charts   # writes benchmark/figures/*.png
```

## What is measured

- **Sizes:** n = 1,000 / 10,000 / 50,000 / full catalog (159,527).
- **Query types:** exact postal code (hash table), code range (BST),
  neighborhood prefix (trie).
- **Time:** best of 3 runs, microseconds per query.
- **Memory:** `tracemalloc» peak while building each structure alone.

## Fairness rules

- Both sides see the same records and the same queries.
- Brute force does one full pass per query, with no preprocessing.
- The BST is built from a seeded shuffle, because the catalog arrives sorted.
- Prefix scans get a smaller query budget (they are the most expensive), but
  both sides still use the same query set.

## Files

| File | Role |
|---|---|
| `brute_force.py» | The naive baselines |
| `runner.py» | Builds indexes, times queries, measures memory |
| `make_charts.py» | Pink charts from `results.json» |
| `results.json» | Last run, committed so the demo works offline |
