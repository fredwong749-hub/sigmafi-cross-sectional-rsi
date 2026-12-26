# SigmaFi Cross-Sectional RSI

LLM-driven cross-sectional equity factor discovery with evaluator-first discipline.
Weekly rebalance, 5-trading-day holding, interpretable DSL factors, text/research
signals as primary alpha source.

## Principles

- LLM proposes (hypothesis + DSL expression + failure conditions); the
  deterministic evaluator judges. The model never changes grading criteria.
- KPI = number of factors passing four gates: point-in-time data, net of
  costs/borrow, multiple-testing correction, post-cutoff holdout.
- Append-only trial ledger counts everything: rejected proposals, variants,
  sign flips, holdout looks.
- Universe is config, not code. Phase 1 runs the existing 234-name core pool;
  expansion to ~2,734 names swaps the data layer only.

## Layout

- `docs/` — architecture, research notes, data source selection
- `src/mining/` — PIT, redundancy, trial accounting, calibration and preflight checks
- `src/ledger/` — trial ledger schema and counting rules
- `docs/dsl-spec-final.md` — factor DSL implementation requirements
- `src/data/` — PIT panel builders, entity resolution, text scoring
- `configs/` — universe, evaluator thresholds, experiment configs
- `tests/` — time-travel, label-shuffle, leakage tests

## Phase 0 · formal mining blocked

See the [development queue and release gates](docs/opus-task-queue.md) and
[59-case manifest](configs/mining_queue.csv). From a full checkout, run

```sh
python -m pip install -e '.[test]'
python -m pytest -q
PYTHONPATH=src python -m mining.preflight --synthetic-only
PYTHONPATH=src python -m mining.preflight
```

The last command exits 2 without reviewed evidence. Passing synthetic tests
does not authorize search, holdout access or trading. The full DSL, production
evaluator and independent full-policy validation remain open.
