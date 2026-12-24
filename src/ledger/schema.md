# Trial Ledger Schema

Append-only. Every evaluation counts as a trial, including rejected proposals,
window variants, sign flips, subsample looks, and holdout looks.

## Fields

- `trial_id` — monotonic integer
- `ts` — UTC timestamp of evaluation
- `generation` — hill-climbing generation
- `parent_trial_id` — lineage
- `hypothesis` — economic mechanism (locked before evaluation)
- `dsl_expression` — canonical AST serialization
- `ast_hash` — dedup / variant detection
- `expected_sign`, `expected_horizon_days`, `failure_conditions`
- `data_snapshot_id`, `evaluator_version`, `universe_id`
- `split` — train / validation / holdout
- `metrics` — mean_ic, icir, t_nw, net_sharpe, turnover, cost_share
- `verdict` — accepted / rejected
- `failure_code` — SIGN_FLIP / NONMONOTONE / COST_EATEN / BORROW_ILLUSION /
  EXPOSURE_PROXY / REGIME_LOTTERY / TAIL_DRIVEN / TOO_CORRELATED / OTHER
- `notes`

## Rules

- No row is ever edited or deleted; corrections are new rows referencing the old.
- Quarterly trial budget is set in advance; exhaustion stops the loop until new
  data arrives.
- Feedback to the proposer is aggregated tiers only, rate-limited per generation.
