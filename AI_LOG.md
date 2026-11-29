# AI log (appendix)

The assignment allows AI tools as long as we can explain our own code. This is
an honest record of where AI was used.

## Tools

- **Claude Code / dl assistant** (agentic coding assistant) for scaffolding,
  refactors, documentation and chart styling.
- No AI-generated code was merged without a test and a manual read-through.

## Where AI was used

| Area | AI contribution | Human contribution |
|---|---|---|
| Modules A–D | Reviewed and documented; small additions (`HashTable.remove») | Original design and implementation by the team |
| Benchmark (`benchmark/») | Wrote the harness, the brute-force baselines and the charts | Chose the query types, the sizes and the fairness rules |
| LRU booster (`booster/») | Wrote the cache and its tests | Chose the booster and the workload |
| Live demo (`demo.py») | Wrote the menu, the pitch mode and the pink theme | Chose the narrative and the numbers to show |
| Report and README | Drafted from the measured results | Verified every number against `benchmark/results.json» |

## How to verify the AI-assisted parts

Every claim in the report is reproducible:

```bash
python -m unittest discover -t . -s . -v   # all tests
python -m benchmark.runner                 # regenerates results.json
python -m benchmark.make_charts            # regenerates the pink charts
python demo.py --pitch                     # runs the whole demo
```

## What we can explain without AI

- Why separate chaining and FNV-1a, and why we resize at load 0.75.
- Why the BST is fed in shuffled order, and what happens if it is not.
- Why the trie normalizes accents and keeps children in linear lists.
- Why the graph uses postal-zone edges and what the weights mean.
- Why the LRU cache helps range queries but not exact lookups.
- Why the benchmark uses the same query set for both implementations.

## Known AI mistakes we caught

- The first memory measurement built all three indexes at once, so every
  structure reported the same peak. Fixed by measuring each builder alone.
- The first cache demo used tuple keys, which our text-only hash rejected.
  Fixed by using string keys.
- The first cache workload generated ranges that spanned the whole catalog,
  which made the cache look slower. Fixed by using fixed-width ranges.
