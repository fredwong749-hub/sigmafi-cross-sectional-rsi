# Evaluator Gap Audit — Phase 0 placebo calibration on REAL data

- Date: 2026-12-24 (this loop round, sub-task B)
- Scope read, verbatim: `design-v2.md` §5–§8; `astra-handoff-gaps-20261224.md`; `repo/src/evaluator/{__init__,metrics,costs,thresholds,placebo}.py`, `repo/src/ledger/{__init__,ledger}.py` + `schema.md`, `repo/src/dsl/__init__.py`, `repo/configs/evaluator.yaml`, `repo/tests/test_{metrics,costs,thresholds_placebo_ledger}.py`
- Audit only — no code written or changed.
- Test evidence this round: `repo/.venv/bin/python -m pytest tests/test_metrics.py tests/test_costs.py tests/test_thresholds_placebo_ledger.py -q` → **22 passed in 11.94s** (9 + 5 + 8 tests). Prior handoff-gap audit recorded 40 passed for the full suite; this round did not re-run the ETL/data tests.

---

## 1. What actually exists — and passes conceptually

### 1.1 Metrics — `repo/src/evaluator/metrics.py` (198 lines)

Real, tested implementations:

- `rank_ic_series(factor, forward_returns, min_names=20)` — per-date Spearman Rank IC, pairwise NaN drop, NaN below `min_names` or <2 unique values.
- `newey_west_se(x, lags=4)` / `newey_west_tstat(x, lags=4)` — Bartlett NW long-run variance exactly as design §5.1 requires (weekly, L=4); `ic_summary(ic, nw_lags=4)` returns `mean_ic / std_ic / icir / t_naive / t_nw`.
- `quintile_returns()` / `quintile_summary()` — rank-bucketed quintiles, monotonicity = Spearman(quantile index, mean quantile return), long–short spread.
- `ic_decay(factor, returns_by_horizon, nw_lags=4)`, `turnover_series(weights)` (one-way, first row vs flat book), `sharpe_ratio(returns, periods_per_year=52)`.

Limit of the contract: every function takes already-built `factor` and `forward_returns` panels as inputs. Nothing in this file builds either panel from warehouse/gold data, enforces PIT/as-of, or constructs forward returns.

Tests: `test_metrics.py` covers perfect/reversed IC, a hand-computed Spearman 0.8, NW against manual LRV at lags 0/1, NW penalising autocorrelation, quintile monotonicity/spread, decay, turnover, Sharpe — all on synthetic in-test panels.

### 1.2 Costs — `repo/src/evaluator/costs.py` (132 lines)

Real, tested implementations matching design §5.2's formula:

- `trade_cost_rate(half_spread, sigma_daily, participation, impact_y=0.5, commission=0.0)` — half-spread + `Y·σ·√(Q/ADV)` + commission.
- `trading_cost_drag(weights, half_spread, sigma_daily, adv_dollars, aum, …)` — missing spread/σ/ADV charged at that date's cross-sectional median rate, not zero.
- `borrow_drag(weights, fee_annual, holding_days=5)` — shorts only, missing fee charged at date median among shorts.
- `net_return_series()`, `cost_share_of_gross()` (inf when gross ≤0 and costs >0), `annual_drag_estimate()` (reproduces the §5.2 anchor: 50% weekly one-way × 10 bp = 5.2%/yr; asserted in `test_costs.py::test_annual_drag_anchor`).

Limit: inputs (weights, half-spread, σ, ADV, borrow fee panels, AUM) are all caller-supplied. No code derives them from real PV/borrow data, no liquidity tiers (T1–T5, §5.2), no `participation_cap`, and the borrow ban is not here (see §2.3).

### 1.3 Thresholds — `repo/src/evaluator/thresholds.py` (233 lines)

- `Thresholds` dataclass with the §5.3 starting values (IC ≥0.018, ICIR ≥0.20, t_NW 3.5 screen / 4.0 live, net Sharpe 0.6 screen / 0.5 live, turnover <50%, cost share <50%, DSR 0.95/0.99, PBO 0.35 screen / 0.20 live, monotonicity ≥0.8, |ρ| library <0.7, placebo pass <1%); `Thresholds.from_yaml()` / `from_config()` + a hand-rolled restricted-YAML parser `load_config()`.
- `FactorMetrics` (all fields optional, `None` = not measured) and `evaluate(metrics, thresholds, stage="screen"|"live") -> Verdict` in module-level function `evaluate()` (note: handoff-gaps §1.2 calls it `Thresholds.evaluate`; there is no such method — it is a free function).
- `evaluate()` enforces: headline presence (mean IC / ICIR / t_NW required), sign consistency, the table above, and two derived illusions — gross >0 ≥ net → `COST_EATEN`, borrow drag > gross → `BORROW_ILLUSION`.
- `FailureCode` enum exists, but is **incomplete and partly dead** (see §2.5).

Tests: `test_thresholds_placebo_ledger.py::test_screen_and_live_pass`, `test_failure_codes`, `test_missing_headline_stats_cannot_pass`, `test_config_loads` — all with hand-built `FactorMetrics`, never with metrics produced from data.

### 1.4 Placebo, synthetic only — `repo/src/evaluator/placebo.py` (152 lines)

- `synthetic_returns(n_names, n_weeks, seed)` — iid Normal(0, 2% weekly).
- `run_placebo(n_trials=1000, n_names=234, n_weeks=260, seed=20261224, thresholds, shuffle_labels=False) -> PlaceboResult` — Mode A: fresh random factor vs fixed synthetic returns; Mode B: cross-sectional label shuffle within week. Screen inside `run_placebo` is **only** `mean_ic ≥ min and icir ≥ min and t_nw ≥ screen`, computed inline — it does **not** call `thresholds.evaluate()`, costs, quintiles, borrow, or the ledger.
- CLI `main()`: `python -m evaluator.placebo --trials/--names/--weeks/--seed/--shuffle-labels/--config`.
- Tests `test_placebo_null_pass_rate_nominal` (400 trials) and `test_placebo_label_shuffle` (200 trials) assert pass rate <1% and centred nulls — on the synthetic panel only.

The file's own docstring states the scope honestly: *"Placebo calibration on SYNTHETIC data (no market data involved)."*

### 1.5 Ledger — `repo/src/ledger/ledger.py` (96 lines) + `schema.md`

- `TrialLedger(path, quarterly_budget=None)`: `add_trial(record)` (validates only, appends JSONL, `flush`+`fsync`, assigns monotonic `trial_id` and UTC `ts`, defaults `ast_hash` = sha256 of `dsl_expression`), `trials()`, `count_trials()`, `count_in_quarter(year, quarter)`, `budget_status(when=None)`. Deliberately no edit/delete API — asserted in `test_ledger_append_only` (prefix-preservation, id continuity on reopen, `not hasattr(..., "delete_trial"/"update_trial")`) and `test_ledger_validation`.
- Validation actually enforced in `add_trial`: `REQUIRED_FIELDS = ("hypothesis", "dsl_expression", "split", "verdict")`, `split ∈ {train, validation, holdout}`, `verdict ∈ {accepted, rejected}`. Everything else in `schema.md` is documentation, not enforcement (see §2.6).

### 1.6 DSL — `repo/src/dsl/__init__.py` (1 line)

Exactly one line, in full: `"""Factor DSL grammar and validation (Phase 1)."""` No other file exists under `src/dsl/`. Confirms handoff-gaps §1.8.

---

## 2. What is missing for Phase 0 placebo calibration on REAL data

Design §5.6 requires, before any LLM loop: 1,000 **random DSL expressions** run through the **full pipeline**, pass rate <1%; label-shuffled IC centred at 0; a future-field "cheat" version scoring materially higher (else the normal version already leaks); seed-factor replay at literature magnitudes; OSAP 114 placebos as a ready set; residual-shadow placebo standardisation in the same batch (§6.6). None of these six can run today. blockers, in dependency order:

### 2.1 DSL compiler — the hard blocker (design §4.2, §5.6)

Missing entirely: grammar, parser, AST type, canonical serialisation, compiler/evaluator of an expression against a panel, and every §4.2 freeze rule — field whitelist with unit/direction/PIT-lag/coverage/`licence_class` metadata, windows {5,21,63,126,252}, AST nodes ≤15 / fields ≤3 / free params ≤2 / interactions ≤1, no ticker literals, no `guard`/`resid` primitives, family/island assignment by field set, AlphaAgent-style originality/alignment/complexity pre-screen, |ρ|>0.7 variant rule.

Consequences, specifically:

- No **random-expression generator**, so the §5.6 headline test (1,000 random DSL expressions) has no subject. `placebo.run_placebo` substitutes iid Normal factor panels — it calibrates the three-statistic screen, not the pipeline.
- No **seed-factor library replay** (design §4.4: OSAP 212 predictors / tidy-finance, FF5+momentum attribution) — no seed definitions exist anywhere in `src/evaluator|dsl|ledger`.
- The ETL-side `repo/src/data/etl/registry.py` `FieldSpec`/admission check (per handoff-gaps §1.8) is a data-field registry, **not** the §4.3 DSL field registry v1; nothing bridges the two.
- `ledger.add_trial` hashes the raw `dsl_expression` string; with no canonical AST serialisation, the §7.2/§8.3 duplicate detection (AST-normalised hash, cross-arm duplicates) cannot work — trivially different strings hash differently.

### 2.2 No end-to-end evaluation pipeline (design §5.1, §5.4)

There is no orchestrator function in `src/` that takes a candidate + a real (gold/curated) snapshot and returns a `FactorMetrics`/`Verdict` + a ledger row. Grep confirms `evaluate()` is called only from tests. Missing links, each of which §5.6's "full pipeline" presupposes:

- Forward-return construction from real prices (5-day, next-trading-day VWAP execution per §5.1 design decision, delisting-return treatment, split/total-return column discipline §3.2) — evaluator-side there is none; `metrics.rank_ic_series` assumes the caller already aligned it leak-free.
- Portfolio construction: §5.1 freezes rank-weighted long–short on the tradable subset. No weights builder exists (`costs`/`metrics.turnover_series` consume weights; nothing produces them).
- Cascade (§5.4): legality → correlation gate → train IC → full cost/borrow/regime → validation milestone gate, 20 candidates/round counted — no cascade code, no stage gating, no counting hook into `TrialLedger`.
- Dual reporting (§5.1): core/extended-pool IC, research-universe vs tradable-subset IC, AUM-tier ($10M/$50M/$200M) net Sharpe, exposure attribution (FF5+momentum), regime-conditional IC — none implemented; `metrics.py` has no attribution or subset logic.
- Audit evaluator (§5.5: different costs/sample, anonymised twin, gap-slope Goodhart alarm) — absent.
- Time-travel / PIT tests in CI for the evaluator (§5.5 layer 1) — no such test among the three test files read.

So even hand-writing 1,000 factor panels in a script (bypassing the DSL) would calibrate only `metrics` + the synthetic-style screen, not costs/borrow/thresholds/ledger as §5.6 intends.

### 2.3 DSR / PBO / multiple-testing — thresholds exist, computation does not (design §5.3, §8.2)

This is the sharpest "looks done, isn't" gap:

- `FactorMetrics.dsr` and `.pbo` are **caller-supplied optional inputs**. `evaluate()` only compares them if present: screen DSR check runs `if _present(metrics.dsr) and stage == "screen"`; PBO check runs `if _present(metrics.pbo)`. With `dsr=None, pbo=None` (the default) both checks are silently skipped and a factor can still pass — tests exploit exactly this (`good_metrics(t_nw=3.8, dsr=None)`).
- No computation anywhere in `src/evaluator|ledger|dsl` (grep for `dsr|pbo|deflated|probabilistic_sharpe` returns only the threshold fields/comparisons above): no Deflated Sharpe Ratio (needs trial count N, return skew/kurtosis, Sharpe variance across trials), no PBO/CSCV, no BH-FDR, no Bonferroni z-by-N table (§5.3: N=600→3.93 … 10,000→4.57). `configs/evaluator.yaml` carries `multiple_testing.fdr_q: 0.10`, but `Thresholds.from_config()` never parses `fdr_q` — it is dead config. Likewise `costs.borrow_fee_annual_ban: 0.10` (§5.2: borrow >10%/yr → no short) is in the YAML and parsed by nobody.
- No N source: DSR needs the merged, cumulative trial count (§8.2), and `TrialLedger` exposes only per-quarter counts by wall-clock `ts` (`count_in_quarter`) — no merged-N / cumulative-N accessor, no arm-split counts (see §2.6).
- §5.3 itself flags the DSR/PBO calculation convention (sample window, "whole batch" definition, book-version sequence) as a Phase 0 deliverable to pre-register and freeze. It is currently neither implemented nor specified in code/config — so "DSR ≥0.95 screen / ≥0.99 live" in `evaluator.yaml` is an unfalsifiable number until a producer exists.

### 2.4 Feedback binning / rate limiting — absent (design §5.4, §5.7; ledger `schema.md`)

§5.4 requires the proposer to receive **only** binned, rate-limited feedback: ≤20 candidates per round/generation get feedback, only structured bins (`ic_bin / icir_bin / turnover_bin / cost_share_bin` / failure code), never raw returns, per-name detail, or exact metrics; validation returns pass/fail only (Thresholdout-style).

In code: **nothing**. Grep for `feedback|binning|ic_bin` across `src/evaluator`, `src/ledger`, `src/dsl`, tests and configs returns a single sentence — `schema.md` line 29: *"Feedback to the proposer is aggregated tiers only, rate-limited per generation."* There is no binning function, no bin-edge definition, no feedback object/serializer, no per-round limiter, and no validation pass/fail-only channel. Until this exists, any loop wiring that hands `FactorMetrics` (exact floats) back to a proposer silently violates §5.4/§5.5 layer 3.

### 2.5 Failure codes — enum incomplete, three codes never emitted (design §5.7)

- `FailureCode` in `thresholds.py` has 8 named codes + `OTHER`. Design §5.7 additionally requires `COVERAGE_PROXY` (hard) and the pre-screen/review-layer `DSL_ILLEGAL / REVIEW_REJECT / DUPLICATE_AST` — all absent from the enum (and `DUPLICATE_AST`/`DSL_ILLEGAL` cannot exist before §2.1).
- Defined-but-dead: `EXPOSURE_PROXY`, `REGIME_LOTTERY`, `TAIL_DRIVEN` are in the enum but `evaluate()` never assigns them — no exposure, regime, or tail test exists to produce them. `evaluate()` can emit only `SIGN_FLIP`, `NONMONOTONE`, `COST_EATEN`, `BORROW_ILLUSION`, `TOO_CORRELATED`.
- Failure memory (§5.7: programmatic extraction, structural-similarity retrieval, per-arm partition §8.3) — no code; the ledger stores a free-form `failure_code` string per row and nothing reads it back.

### 2.6 Ledger — append-only core yes; §8 counting/isolation semantics no

`schema.md` lists `generation, parent_trial_id, expected_sign, expected_horizon_days, failure_conditions, data_snapshot_id, evaluator_version, universe_id, metrics, failure_code`, but `add_trial` requires none of them and validates none of their values (a row with only the 4 required fields is accepted — `test_ledger_validation` only checks missing-required and bad split). Against design §8 specifically:

- **No `arm` field/enforcement** (§8.3: every row carries an arm tag; failure memory / proposal context / feedback partitioned by arm, cross-arm reads rejected in code and logged). No arm concept exists in `ledger.py`.
- **No merged-N disclosure** (§8.2: merged N, per-arm N, cumulative N with/without Phase 0 placebo set, as three reported rows) and no counting of the §8.3 non-candidate events that must still be disclosed (validation/holdout looks are just rows with `split=` — indistinguishable in counting from candidate evaluations; pre-screen/review elimination rates, archive re-evaluations, placebo re-runs have no event type field).
- **Budget is generic**: `quarterly_budget: int | None` vs wall-clock quarter of `ts`. §8.1's frozen split (main 560 / control 372 candidates, validation ≤28/≤27, holdout ≤5 merged, re-evaluation reserve 8, total ≤1,000, no transfer between sub-quotas) is not representable — one undifferentiated counter, no sub-quota, no arm split, no "budget exhausted stops both arms" logic beyond `budget_status()["exhausted"]`.
- **No duplicate detection**: `ast_hash` is written but never looked up; §7.2 cross-arm duplicate rule (count the re-evaluation, credit first arm) is unimplementable on the current API.
- H3 counting ambiguity (§8.3, rubric "count everything incl. rejected proposals" vs "no-return-look = no count") is a documentation open item, correctly **not** resolved in code — flagged here because whichever way it closes, `ledger.py`'s counting API will need the event-type distinction above.

### 2.7 Shadow residual ledger (G2-C) — zero code (design §6.6, §5.6 last item)

Nothing exists: no `src/shadow/` (nor any residual code under evaluator/ledger/dsl — grep `residual|shadow` in those trees returns no implementation), specifically:

- No residualisation engine: weekly cross-sectional regression of candidate signal on the frozen reference book composite + style exposures (FF5+momentum+size/vol tiers), residual Rank IC series on the tradable subset.
- No frozen reference-book snapshot object/versioning (seed book 15–20 factors, season-start freeze, no intra-season update).
- No `LCB` at all — grep `lcb` across `src/` + tests returns **zero hits**. This is broader than the shadow: §7.1 fitness = `LCB_net_IR − penalties` and §6.3 bandit reward `q_i` both need an LCB operator (net IR estimate − k·SE_NW, k frozen in Phase 0); `FactorMetrics` has no LCB field and `metrics.py` computes no IR LCB. The shadow's "use the existing LCB operator, no new parameters" (§6.6) references an operator that does not yet exist.
- No shadow ledger: no separate append-only store, no separate permissions, no write-after-verdict-lock timestamping, no `SHADOW_MISSING` coverage marking, no season-end gated opening event written to the main ledger, no field-whitelist exclusion of shadow fields from proposal context/failure memory.
- Consequently the §5.6 shadow placebo standardisation (random-expression residual-LCB distribution booked in the same Phase 0 batch) is doubly blocked: it needs both the DSL (§2.1) and this engine.

Per §0.1/§6.6 the shadow may be built late **if** reference-book snapshot + full candidate-signal archiving are done from season start and criteria are pre-registered — but neither the snapshot nor the archiving hook exists in code today, so the "rebuild later" fallback is not yet secured either.

### 2.8 Real-data placebo specifics — the remaining §5.6 checklist

Even after §2.1–§2.2, these Phase 0 items have no code or data hook today:

| §5.6 item | Status |
|---|---|
| 1,000 random DSL expressions, full pipeline, pass <1% | Blocked: no DSL (§2.1), no pipeline (§2.2). `placebo.run_placebo` covers only the 3-stat screen on synthetic panels. |
| Label-shuffled IC centred at 0 | Partial analogue only: `run_placebo(shuffle_labels=True)` shuffles **synthetic** returns. No shuffle of a real return panel, no real-panel IC distribution check. |
| Future-field cheat version scores materially higher | No test/code: requires PIT panel + a deliberately leaked field variant; neither the panel loader nor the variant exists evaluator-side. |
| Seed-factor replay at literature magnitudes | Blocked: no seed library (§2.1), no real-panel loader. |
| OSAP 114 placebos as ready placebo set | Not ingested/referenced anywhere in `src/evaluator|placebo.py`; no loader. |
| Residual-shadow placebo standardisation | Blocked: §2.7. |
| Placebo set counted in cumulative N, not in quarterly cap (§5.6/§8) | Not representable in ledger (§2.6). |

Also missing for a real run: a loader from warehouse curated/gold (e.g. `warehouse/curated/pv_daily/`, fundamentals facts) into the evaluator's panel shape, with the §3.3 four-timestamp as-of semantics — evaluator code contains no warehouse/parquet/gold reference at all.

---

## 3. Verdict

- **Done and sound (skeleton level):** IC/NW/quintile/decay/turnover/Sharpe maths (`metrics.py`), cost/borrow maths (`costs.py`), threshold comparison + 5 emittable failure codes (`thresholds.evaluate()`), synthetic-null screen calibration (`placebo.run_placebo`), append-only JSONL ledger core (`TrialLedger.add_trial`). 22/22 evaluator+ledger tests pass this round, all on synthetic/hand-built inputs.
- **Not done — Phase 0 on real data cannot start:** (1) DSL compiler + random generator + field registry v1 [hard blocker]; (2) end-to-end pipeline (forward returns, weights, cascade, ledger hook) and a real-panel loader; (3) DSR/PBO/BH-FDR computation (currently optional, skippable inputs); (4) LCB operator (fitness, bandit, and shadow all depend on it); (5) feedback binning + rate limiter; (6) shadow residual engine + shadow ledger + frozen reference book; (7) ledger arm tags, event types, merged-N and §8.1 sub-quota budgets; (8) failure-code completion (`COVERAGE_PROXY`, pre-screen codes; producers for `EXPOSURE_PROXY`/`REGIME_LOTTERY`/`TAIL_DRIVEN`).
- One-line summary for handoff: the evaluator is a **verified calculator, not yet a calibrated gate** — every §5.6 acceptance item that distinguishes "calibration" from "unit tests pass" routes through the missing DSL and pipeline, exactly as `astra-handoff-gaps-20261224.md` §1.8 flagged.
