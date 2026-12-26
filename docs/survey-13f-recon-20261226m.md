# ZipLime 13F revision row-level reconciliation — 20261226m

Check time: 2026-12-26 (America/Mexico_City)
Scope: `990c70ab93258a60036bfadd5eff5b66af45f61f` → `b384881e1f8d6fe9870f11468f9293fd71d0cb1c`, dataset `ZipLime/institutional-portfolio-13f`. Download + diff only — **pin NOT upgraded** (pin remains `ffac5124552d3b8bfe4ea2e88199f609dfd60483` in `repo/configs/ziplime_pins.yaml`), curated outputs untouched, LOOP-STATE.md / data-catalog.md not edited.
Previous step: `survey-13f-recon-20261225d.md` reconciled pin → 990c70ab and found it SAFE (managers-only rank recomputation + 3 row re-attributions). This round reconciles the next revision, 990c70ab → b384881e (dataset `generated_at` 2026-12-26T09:23:47Z, consistent with the reported head lastModified 2026-12-26T09:23:58Z).
Method: same as 20261225d — HF tree API diff (path / size / blob-LFS oid), dataset manifest diff, then `repo/.venv` python + pyarrow row diff (schema equality, row counts, full-row multiset diff, exact pairing on the 25 non-rank columns — unique key every year, 0 duplicate keys on either side).

## Tree-level diff (990c70ab → b384881e)

| metric | 990c70ab | b384881e | delta |
|---|---|---|---|
| file count | 395 | 395 | 0 |
| total size (bytes) | 5,733,651,284 | 5,733,651,257 | −27 |
| added / removed files | — | — | 0 / 0 |
| changed files (oid differs) | — | — | 15 |
| unchanged files | — | — | 380 |

Changed files — **13 managers parquet (2013–2025) + `manifest.json` + `data/quality_report.json`. The 2026 managers partition did NOT change this round, and zero holdings/filings parquet changed** (all byte-identical, same blob oid):

| path | 990c70ab size | b384881e size | Δ bytes |
|---|---|---|---|
| data/managers/knowledge_year=2013/part-0000.parquet | 282,375 | 282,363 | −12 |
| data/managers/knowledge_year=2014/part-0000.parquet | 740,836 | 740,779 | −57 |
| data/managers/knowledge_year=2015/part-0000.parquet | 810,148 | 810,204 | +56 |
| data/managers/knowledge_year=2016/part-0000.parquet | 764,040 | 764,038 | −2 |
| data/managers/knowledge_year=2017/part-0000.parquet | 748,149 | 748,105 | −44 |
| data/managers/knowledge_year=2018/part-0000.parquet | 791,073 | 791,068 | −5 |
| data/managers/knowledge_year=2019/part-0000.parquet | 835,620 | 835,629 | +9 |
| data/managers/knowledge_year=2020/part-0000.parquet | 811,831 | 811,827 | −4 |
| data/managers/knowledge_year=2021/part-0000.parquet | 875,000 | 875,033 | +33 |
| data/managers/knowledge_year=2022/part-0000.parquet | 889,190 | 889,190 | 0 (oid changed) |
| data/managers/knowledge_year=2023/part-0000.parquet | 825,141 | 825,132 | −9 |
| data/managers/knowledge_year=2024/part-0000.parquet | 842,086 | 842,094 | +8 |
| data/managers/knowledge_year=2025/part-0000.parquet | 837,777 | 837,777 | 0 (oid changed) |
| data/quality_report.json | 1,546 | 1,546 | 0 (oid changed) |
| manifest.json | 12,511 | 12,511 | 0 (oid changed) |

## Dataset manifest.json diff

Top-level keys identical (33 keys). Only 2 values differ:

- `generated_at`: 2026-12-25T09:23:01.678758+00:00 → 2026-12-26T09:23:47.215651+00:00
- `config_rows.managers`: **327,323 → 327,320 (−3 rows)**. All other `config_rows` unchanged (features 11,092,657; filings 421,775; holdings 128,317,584; positions 90,912,614). No config/schema/coverage/PIT-policy changes.

## data/quality_report.json diff

Fetched at both revisions (to /tmp only, not stored in the recon dir). The **only** differing metric is `manager_book_rows`: 327,323 → 327,320 — exactly matching the manifest and the row diff below. `ok: true` in both; errors `[]` in both; all other metrics (filings 421,775, holdings 128,317,584, manager_book_snapshots 1,474, managers 16,670, control-total mismatches, phantom values, continuity breaks) and all 6 warnings are identical.

## Download

- Downloaded ONLY the 13 changed managers parquet files at b384881e into `warehouse/raw/ziplime/recon-13f-b384881e/data/managers/knowledge_year=2013..2025/part-0000.parquet`. Total **10,053,239 bytes (~10.05 MB)**. Every file's byte size matches the b384881e tree size and every file's sha256 equals its HF LFS oid.
- `warehouse/raw/ziplime/recon-13f-b384881e/manifest.json` records sha256 + bytes per downloaded file (locally generated recon manifest).
- Old side for the row diff: the 990c70ab versions in `warehouse/raw/ziplime/recon-13f-990c70ab/` (all 13 changed files were among the 14 downloaded last round — **no additional old-side downloads were needed**). The 2026 partition is byte-identical between 990c70ab and b384881e, so its local 990c70ab copy (26,107 rows) stands as both sides.

## Row-level diff results per knowledge_year

Schema: **identical in all 13 changed years** (27 columns, same names/types as listed in 20261225d). Row counts: **−3 net** (2014 −1, 2017 −2, all other years unchanged). Grand total incl. unchanged 2026: **327,323 → 327,320**, matching both the dataset manifest and the quality report.

| knowledge_year | rows 990c70ab | rows b384881e | rows differing (old / new side) | rank changes | prev_rank changes | unpaired old / new | max \|Δrank\| | max \|Δprev_rank\| |
|---|---|---|---|---|---|---|---|---|
| 2013 | 9,291 | 9,291 | 222 / 222 | 150 | 75 | 0 / 0 | 4 | 4 |
| 2014 | 23,059 | 23,058 | 760 / 759 | 387 | 378 | 1 / 0 | 12 | 11 |
| 2015 | 25,426 | 25,426 | 735 / 735 | 374 | 360 | 1 / 1 | 7 | 8 |
| 2016 | 23,231 | 23,231 | 687 / 687 | 324 | 366 | 1 / 1 | 4 | 5 |
| 2017 | 22,824 | 22,822 | 631 / 629 | 296 | 333 | 2 / 0 | 4 | 4 |
| 2018 | 24,496 | 24,496 | 762 / 762 | 403 | 383 | 0 / 0 | 6 | 6 |
| 2019 | 24,585 | 24,585 | 777 / 777 | 411 | 375 | 0 / 0 | 484 | 4 |
| 2020 | 23,918 | 23,918 | 745 / 745 | 383 | 371 | 0 / 0 | 4 | 5 |
| 2021 | 25,690 | 25,690 | 610 / 610 | 298 | 323 | 0 / 0 | 3 | 5 |
| 2022 | 26,079 | 26,079 | 1,121 / 1,121 | 648 | 589 | 0 / 0 | 24 | 24 |
| 2023 | 23,491 | 23,491 | 196 / 196 | 31 | 165 | 0 / 0 | 2 | 8 |
| 2024 | 24,794 | 24,794 | 26 / 26 | 11 | 15 | 0 / 0 | 1 | 2 |
| 2025 | 24,332 | 24,332 | 2 / 2 | 1 | 1 | 0 / 0 | 1 | 1 |
| 2026 | 26,107 | 26,107 | 0 / 0 (file byte-identical, not re-downloaded) | 0 | 0 | 0 / 0 | — | — |
| **Total** | **327,323** | **327,320** | **7,274 / 7,271** | **3,717** | **3,734** | **5 / 2** | | |

### What changed — and what did not

- **PIT-critical fields: zero changes in every surviving (paired) row.** Exact pairing on the 25 non-rank columns succeeded for all paired rows with **no non-rank column difference at all** — `shares`, `value_usd`, `weight`, `knowledge_date`, `period_of_report` (and every other non-rank column: cusip, ticker, manager, status, prev_shares, prev_weight, shares_chg_pct, weight_chg, quarters_held/streak/absent, etc.) are byte-equal between revisions in all 327,318 paired rows (of which 320,049 are fully identical including rank, and 7,269 differ only in rank/prev_rank — next bullet). Any change to a PIT field would have surfaced as an unpaired pair; the only unpaired rows are the 7 listed below.
- **7,269 paired rows differ ONLY in `rank` and/or `prev_rank`** (3,717 rank changes + 3,734 prev_rank changes, overlapping). Same signature as the previous revision: a managers-table rank recomputation. Deltas are small (max |Δ| ≤ 24) everywhere except one 2019 block: manager `millennium`, period 2019-06-30, where a block of rows with ranks ~2,650–3,150 was reshuffled (max |Δrank| = 484, CVX 3,133 → 2,649; ≥53 rows in that block moved by ≥100). Rank-only; no other column moved in that block.
- **2 unpaired pairs are exact reversals of last round's re-attributions** (both zero-share EXITED placeholders, shares 0, value_usd null, rank null; verified field-by-field against the local pin copies — the b384881e rows are identical to the pin rows):
  1. 2015, manager_cik 0001179392 (two_sigma), period 2015-09-30: TRV (CUSIP 89417E109, prev_shares 74,714) → back to GRFS (CUSIP 398438408, prev_shares 233,199, prev_rank 500) — the pin state.
  2. 2016, manager_cik 0001029160 (soros), period 2016-03-31: Pandora Media (CUSIP 698354107, prev_shares 372,023, prev_rank 112) → back to Pure Storage (CUSIP 74624M102, prev_shares 802,000, prev_rank 85) — the pin state.
- **3 unpaired old-only rows are outright deletions of REAL position rows — the one substantive difference from the previous revision** (verified: exactly 1 row for that manager+period+CUSIP in 990c70ab, 0 in b384881e; no replacement row):
  1. 2014, two_sigma (manager_cik 0001179392), period 2014-06-30, knowledge_date 2014-08-15: CXW / Corrections Corp (CUSIP 22025Y407), status REDUCED, **shares 119,259, value_usd 3,918,000**, rank 748.
  2. 2017 partition, de_shaw (manager_cik 0001009207), period 2017-03-31, knowledge_date 2017-05-16: ECHO / EchoStar (CUSIP 278768106), status REDUCED, **shares 260,793, value_usd 14,853,000**, rank 558.
  3. 2017 partition, de_shaw (manager_cik 0001009207), period 2016-12-31, knowledge_date 2017-02-15: DOOR / Masonite Intl (CUSIP 575385109), status ADDED, **shares 265,920, value_usd 17,497,000**, rank 500.
  These deletions are confined to the derived managers book: the holdings parquet (the position-level source) is byte-identical between revisions, `manager_book_snapshots` (1,474) and manager count (16,670) are unchanged in the quality report, and the dataset's own quality gate still reports `ok: true`. Whether each deleted row was a spurious managers-book row (not present in holdings) or a genuine book entry can only be settled by spot-checking those 3 manager+period+CUSIP combinations against the holdings table — not done this round (holdings not downloaded; 5.7 GB).
- Holdings and filings parquet: not re-downloaded; per the HF tree diff all 380 holdings/filings/other files are byte-identical between 990c70ab and b384881e, so they are unaffected by definition. Cumulative vs the pin: managers 2013–2025 have now moved twice, 2026 once; holdings/filings have never moved.

## Verdict: SAFE to upgrade — conditional on one flagged spot-check

- For the holdings/filings pipeline and all PIT logic the upgrade is unconditionally safe: holdings/filings byte-identical, no schema change, and **no `shares` / `value_usd` / `weight` / `knowledge_date` / `period_of_report` change in any surviving row**. Nothing in this revision can move `holdings_13f` / `filings_13f` curated outputs or any PIT join.
- It is **not** the unconditional SAFE of 20261225d: the managers table loses 3 real position rows (CXW 2014, ECHO 2017, DOOR 2017; combined $36.27M reported value). They are deletions in a derived book whose source (holdings) did not change, the 2 placeholder re-attributions actually restore the pin state, and the maintainer's own quality report stays `ok: true` — so this reads as a managers-book cleanup, not a data regression. But because the deleted rows carry shares/value, upgrading should be paired with the spot-check in item 2 below before any managers-derived feature is treated as final. If that spot-check shows the 3 rows exist in holdings, the deletions are a managers-book bug and the pin upgrade should wait for the next daily rebuild instead.

## Re-validation needed if/when the pin is upgraded (not done this round)

1. Re-run only the managers-derived validation: any curated/lookup output consuming `rank` / `prev_rank` from the 13F managers table will legitimately change on 7,269 rows — expect rank-column diffs of exactly this size; treat any shares/value/knowledge_date diff on surviving rows in that re-run as a red flag (none exist at raw level).
2. Spot-check the 3 deleted rows against the holdings table (two_sigma 2014-06-30 CXW 22025Y407; de_shaw 2017-03-31 ECHO 278768106; de_shaw 2016-12-31 DOOR 575385109): if absent from holdings too, the deletions are cleanups and managers-derived outputs should simply drop them; if present in holdings, flag the managers book as inconsistent for those manager-periods.
3. Spot-check the 2 restored placeholder rows (GRFS 2015, Pure Storage 2016) in any managers-derived curated output — they now match the pin again, so a pin→b384881e direct upgrade never sees the 990c70ab detour on these rows.
4. No re-run needed for holdings_13f / filings_13f ETL or their verification gates (inputs byte-identical across pin → 990c70ab → b384881e).
5. Upgrade mechanics (separate, approval-gated step): bump the pin in `repo/configs/ziplime_pins.yaml` + `repo/src/data/download_ziplime.py` directly to b384881e (skipping 990c70ab is safe — this report plus 20261225d together cover both steps), replace the local raw copy, keep both recon downloads (`recon-13f-990c70ab/`, `recon-13f-b384881e/`) as the audit trail.

## Files

- Recon download + sha256 manifest: `warehouse/raw/ziplime/recon-13f-b384881e/` (13 parquet, 10,053,239 B, + manifest.json)
- This report: `survey-13f-recon-20261226m.md`
- Previous step (pin → 990c70ab): `survey-13f-recon-20261225d.md`; its download: `warehouse/raw/ziplime/recon-13f-990c70ab/`

## Addendum (parent, 2026-12-26 04:5x CST): flagged spot-check DONE — verdict revised

The 3 deleted managers rows were checked against the local pin holdings copy (holdings are byte-identical across pin → 990c70ab → b384881e, so the pin copy is the b384881e holdings):

| deleted managers row | holdings evidence | result |
|---|---|---|
| two_sigma 2014-06-30 CXW 22025Y407, 119,259 sh / $3,918,000 | holdings knowledge_year=2014: exact row, period 2014-06-30, 119,259 sh, value_usd 3,918,000, accepted 2014-08-15 | **PRESENT in holdings** |
| de_shaw 2017-03-31 ECHO 278768106, 260,793 sh / $14,853,000 | holdings 2017-03-31 two rows: 225,454 sh / $12,840,000 + 35,339 sh / $2,013,000 = 260,793 sh / $14,853,000 | **PRESENT in holdings (exact aggregate)** |
| de_shaw 2016-12-31 DOOR 575385109, 265,920 sh / $17,497,000 | holdings 2016-12-31 two rows: 239,003 sh / $15,726,000 + 26,917 sh / $1,771,000 = 265,920 sh / $17,497,000 | **PRESENT in holdings (exact aggregate)** |

**Revised verdict: DO NOT upgrade the pin to b384881e yet.** Per this report's own criterion, all 3 deletions are genuine positions present in holdings — the b384881e managers book is internally inconsistent for these 3 manager-periods (an upstream managers-book bug, not a cleanup). Holdings/filings and all PIT fields remain unaffected, so nothing downstream is corrupted; the pin stays at ffac5124 and the upgrade waits for the next upstream rebuild (expected ~2026-12-27T09:23Z by the observed daily pattern), which must be re-reconciled with attention to whether these 3 rows return. Flagged for FongFong/Astra awareness; no action needed from them unless they want the managers book patched locally.
