# Eventwren — forward-archive revision check (2026-12-25f)

Dataset: `CyberMax-tools/eventwren-sec-8k-events` (Hugging Face)
Source: https://huggingface.co/datasets/CyberMax-tools/eventwren-sec-8k-events
Check time: 2026-12-25 (HF API queried this run)
Baseline snapshot: `warehouse/raw/eventwren/snapshot-20261225/`

## Result — NO REFRESH, revision unchanged

| Field | Baseline (snapshot-20261225) | Current HF head (this check) | Changed? |
|---|---|---|---|
| HF revision (sha) | `ec401309b7f021973825f91bb477734ca4404a10` | `ec401309b7f021973825f91bb477734ca4404a10` | **No** |
| HF lastModified | 2026-12-20T04:42:12Z | 2026-12-20T04:42:12.000Z | **No** |
| Licence | CC0-1.0 | CC0-1.0 (`cardData.license: cc0-1.0`, tag `license:cc0-1.0`) | No |

HF API endpoint queried: `https://huggingface.co/api/datasets/CyberMax-tools/eventwren-sec-8k-events` — returned `sha` and `lastModified` above verbatim.

## Action taken

- **No download performed.** Per forward-archive protocol, an unchanged revision means no new snapshot directory was created; `snapshot-20261225b/` was NOT created and `snapshot-20261225/` was not touched or overwritten.
- Baseline remains the current archive state:
  - events: 9,462 rows; filings: 4,277 rows; changes: 4,277 rows; notable: 298 rows
  - filed_at window: **2026-11-20 → 2026-12-18**
  - accepted_at window: 2026-11-19T17:37:21 → 2026-12-18T17:29:59
  - See `survey-eventwren-snapshot-20261225.md` and `warehouse/raw/eventwren/snapshot-20261225/manifest.json` for sha256 / file-level detail.

## Implication

Upstream has still not refreshed since 2026-12-20. Eventwren is a rolling ~20-business-day window with no backfill, so the 2026-11-20 → 2026-12-18 window remains at risk of rolling off unpreserved beyond this baseline if upstream stays stale — but as of this check there is nothing new to capture. Next weekly check should again compare revision first and only snapshot (as `snapshot-YYYYMMDDb/` or next dated dir) if the revision differs from `ec401309b7f021973825f91bb477734ca4404a10`.
