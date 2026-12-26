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
- `src/mining/dsl.py` — constrained T1 compiler and point-in-time interpreter
- `src/data/` — PIT panel builders, entity resolution, text scoring
- `configs/` — universe, evaluator thresholds, experiment configs
- `tests/` — time-travel, label-shuffle, leakage tests

## Phase 0 · formal mining blocked

See the [development queue and release gates](docs/opus-task-queue.md) and
[59-case manifest](configs/mining_queue.csv). From a full checkout, run

```sh
python -m pip install -e '.[test]'
python -m pytest -q
PYTHONPATH=src python -m mining.inventory
PYTHONPATH=src python -m mining.single --fixture panel --example V06
PYTHONPATH=src python -m mining.preflight --synthetic-only
PYTHONPATH=src python -m mining.preflight
```

The last command exits 2 without reviewed evidence. Passing synthetic tests
does not authorize search, holdout access or trading. The [P00–P05 acceptance report](docs/acceptance/p00-p05.md) covers all 24
examples, the synthetic execution ledger and the unresolved production checks.
A diagnostic run can complete with negative net P&L. Review cost and fill flags
separately. Real data, production isolation and independent full-policy
validation remain open.

## Statistical checks and sealed synthetic evaluation

The [P06a and P07 report](docs/acceptance/p06a-p07.md) describes the
statistical receipts, single-round selection and separate validation ledger.
These runs use planted examples. A successful process exit only confirms a
replay. Missing batch evidence suppresses both final counts.

```sh
PYTHONPATH=src python -m mining.pipeline --scenario cohort
PYTHONPATH=src python -m mining.pipeline --scenario cohort --arm control
PYTHONPATH=src python -m mining.intake
```

With no pinned D43 delivery, the third command exits 2. Keep all evidence
packages, private receipts and SQLite journals outside the repository.

## P08a synthetic hill climbing

[Search acceptance and limitations](docs/acceptance/p08a.md) covers a paid
synthetic two-arm replay, exact rank duplicates and recovery. Seed expressions
and mutations are scripted. The default runs two rounds per arm, using no
network, external model, real market data or trading account.

```sh
PYTHONPATH=src python -m mining.search
```

Use a new private SQLite path for each frozen configuration. A repeated command
on the same journal verifies its committed schedule without fresh label reads.
Full traces, scores and database files are for local audit only.
