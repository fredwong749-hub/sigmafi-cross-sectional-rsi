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
- `src/evaluator/` — IC/ICIR, cost model, acceptance thresholds, placebo tests
- `src/ledger/` — trial ledger schema and counting rules
- `src/dsl/` — factor DSL grammar and validation
- `src/data/` — PIT panel builders, entity resolution, text scoring
- `configs/` — universe, evaluator thresholds, experiment configs
- `tests/` — time-travel, label-shuffle, leakage tests

## Status

Phase 0: corpus audit, entity resolution v1, evaluator + ledger + placebo
calibration. Data team joins in ~2 weeks for universe expansion and vendor
procurement (see `docs/data-sources.md`).
