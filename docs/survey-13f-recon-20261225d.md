# ZipLime 13F revision row-level reconciliation — 20261225d

Check time: 2026-12-25 (America/Mexico_City)
Scope: pin `ffac5124552d3b8bfe4ea2e88199f609dfd60483` → head `990c70ab93258a60036bfadd5eff5b66af45f61f`, dataset `ZipLime/institutional-portfolio-13f`. Download + diff only — **pin NOT upgraded**, curated outputs untouched, LOOP-STATE.md / data-catalog.md not edited.
Prep: `survey-ziplime-revisions-20261225d.md` (tree-level diff: 15 changed files = 14 managers parquet + manifest.json; holdings/filings byte-identical).

## Download

- Downloaded ONLY the 14 changed managers parquet files at revision 990c70ab into `warehouse/raw/ziplime/recon-13f-990c70ab/data/managers/knowledge_year=2013..2026/part-0000.parquet`.
- Total 10,952,866 bytes (~10.97 MB). Every file's byte size exactly matches the head size recorded in the tree-level prep survey (incl. 2025: 837,777 B with changed oid, 2026: 899,600 B).
- `warehouse/raw/ziplime/recon-13f-990c70ab/manifest.json` records sha256 + bytes per file (locally generated manifest for the recon download).
- Remote dataset `manifest.json` at 990c70ab was fetched to /tmp only for diffing (not stored in the recon dir): the **only** differing top-level key vs the pin manifest is `generated_at` (2026-12-24T09:18:12Z → 2026-12-25T09:23:01Z). No config/schema/coverage changes.

## Row-level diff method

- Tool: `repo/.venv` python + pyarrow (duckdb 2.0.1 available in venv; diff computed with pyarrow + exact row pairing).
- Per knowledge_year: schema equality, row counts, full-row multiset diff, and exact pairing on all 25 non-rank columns (that key is unique per year in both revisions — unique-key count = row count every year) to isolate which columns changed.

## Results per knowledge_year

Schema: **identical in all 14 years** (27 columns, same names/types: knowledge_date, ticker, ticker_at_filing, cusip, manager, manager_cik, period_of_report, prev_period, status, newly_disclosed, shares, value_usd, weight, rank, n_positions, prev_shares, prev_weight, prev_rank, shares_chg_pct, weight_chg, quarters_held, rising_streak, quarters_absent, split_ratio, is_etf, value_flagged, issuer_name).
Row counts: **identical in all 14 years** — 327,323 rows total in both revisions, zero net row delta every year.

| knowledge_year | rows (both) | rows differing (per side) | rank changes | prev_rank changes | unpaired old/new |
|---|---|---|---|---|---|
| 2013 | 9,291 | 191 | 103 | 88 | 0 / 0 |
| 2014 | 23,059 | 718 | 370 | 352 | 0 / 0 |
| 2015 | 25,426 | 750 | 374 | 377 | 1 / 1 |
| 2016 | 23,231 | 675 | 327 | 349 | 2 / 2 |
| 2017 | 22,824 | 599 | 286 | 313 | 0 / 0 |
| 2018 | 24,496 | 789 | 427 | 380 | 0 / 0 |
| 2019 | 24,585 | 809 | 405 | 412 | 0 / 0 |
| 2020 | 23,918 | 862 | 441 | 426 | 0 / 0 |
| 2021 | 25,690 | 632 | 310 | 331 | 0 / 0 |
| 2022 | 26,079 | 1,136 | 649 | 607 | 0 / 0 |
| 2023 | 23,491 | 184 | 29 | 155 | 0 / 0 |
| 2024 | 24,794 | 21 | 9 | 12 | 0 / 0 |
| 2025 | 24,332 | 2 | 1 | 1 | 0 / 0 |
| 2026 | 26,107 | 1 | 0 | 1 | 0 / 0 |
| **Total** | **327,323** | **7,369** | **3,731** | **3,804** | **3 / 3** |

### What changed — and what did not

- **7,366 of the 7,369 differing rows differ ONLY in `rank` and/or `prev_rank`.** No other column changed in any paired row: shares, value_usd, weight, prev_shares, prev_weight, shares_chg_pct, weight_chg, status, newly_disclosed, quarters_held/streak/absent, knowledge_date, period_of_report, cusip, ticker, manager — all byte-equal between revisions.
- Rank deltas are small: max |Δrank| ≤ 26 and max |Δprev_rank| ≤ 26 in every year except one single 2019 row with |Δrank| = 480 (prev_rank deltas in 2019 ≤ 5). Pattern is consistent with a rank recomputation / tie-break or ordering fix in the managers table, concentrated in older years (2022 worst at 1,136 rows = 4.4% of that year; 2024–2026 nearly untouched: 21 / 2 / 1 rows).
- **3 unpaired row pairs** (the only non-rank differences in the whole revision):
  1. 2015, manager_cik 0001179392, period 2015-09-30: a zero-share placeholder row (shares 0, value_usd null, rank null, prev_rank 500) re-attributed from CUSIP 398438408 / GRFS (Grifols) → CUSIP 89417E109 / TRV (Travelers).
  2. 2016, manager_cik 0001029160, period 2016-03-31: a zero-share placeholder row (shares 0, value null, rank null) re-attributed from CUSIP 74624M102 / Pure Storage (ticker P) → CUSIP 698354107 / Pandora Media (ticker P); prev_rank 85 → 112.
  3. 2016, manager_cik 0001179392, period 2016-09-30: a zero-share placeholder row for CUSIP 761283100 / RH (rank null, prev_rank 500) is replaced by a real position row for CUSIP 421924309 / HLS (HealthSouth): shares 180,215, value_usd 7,311,000, rank 551, prev_rank 500. This is the single substantive position-level correction in the revision (one row in 327,323).
- Holdings and filings parquet: not re-downloaded (5.7 GB); per the HF tree diff in the prep survey all 380 holdings/filings files are byte-identical (same blob oid) between pin and head, so they are unaffected by definition.

## Verdict: SAFE to upgrade the pin

- The revision is a managers-table rank recomputation plus 3 row re-attributions (2 zero-share placeholders, 1 real HLS row). No schema change, no row-count change, no shares/value/weight/PIT-date changes, no holdings/filings changes, and the dataset manifest changed only in `generated_at`.
- Nothing in the revision can move holdings_13f / filings_13f curated outputs, position-level features, or any PIT logic (knowledge_date untouched everywhere).

## Re-validation needed if/when the pin is upgraded (not done this round)

1. Re-run only the managers-derived validation: any curated/lookup output that consumes `rank` / `prev_rank` from the 13F managers table (manager-position ranking features) will legitimately change on 7,366 rows — re-run that one validation and expect rank-column diffs of this exact size; treat any shares/value/knowledge_date diff in that re-run as a red flag (none exist at raw level).
2. Spot-check the 3 re-attributed rows above in any managers-derived curated output (GRFS→TRV 2015, Pure Storage→Pandora 2016, RH placeholder→HLS position 2016).
3. No re-run needed for holdings_13f / filings_13f ETL or their verification gates (inputs byte-identical).
4. Upgrade mechanics (separate, approval-gated step): bump the pin in `repo/configs/ziplime_pins.yaml` + `repo/src/data/download_ziplime.py`, replace the local raw copy, keep the recon download under `warehouse/raw/ziplime/recon-13f-990c70ab/` as the audit trail.

## Files

- Recon download + sha256 manifest: `warehouse/raw/ziplime/recon-13f-990c70ab/` (14 parquet, 10,952,866 B, + manifest.json)
- This report: `survey-13f-recon-20261225d.md`
- Prep (tree-level): `survey-ziplime-revisions-20261225d.md`
