# Eventwren — FIRST forward weekly archive capture (2026-12-25)

Dataset: `CyberMax-tools/eventwren-sec-8k-events` (Hugging Face)
Source: https://huggingface.co/datasets/CyberMax-tools/eventwren-sec-8k-events
Snapshot: `warehouse/raw/eventwren/snapshot-20261225/` (append-only; prior snapshots not overwritten)
HF revision: `ec401309b7f021973825f91bb477734ca4404a10`
HF lastModified: 2026-12-20T04:42:12Z; dataset card states data last updated 2026-12-20.

## Files captured (all parquet configs, verified with pyarrow 27.0.0 in repo/.venv)

| File | Bytes | Rows | sha256 |
|---|---:|---:|---|
| data/events.parquet | 264,841 | 9,462 | 73ace6cff1c156e635f753dcb5412cc803b5ec800f6e4cdbfc0baf1bd1690d9f |
| data/filings.parquet | 210,193 | 4,277 | 4621239ddfecda6aedfd48cd14a2ce42d494a9d711c44807d120d523aeeaa56a |
| data/changes.parquet | 170,367 | 4,277 | 7669c3720971a409fe1056fa971253508689f6d81a858ae1516c325f64cd4a93 |
| data/notable.parquet | 18,315 | 298 | 5955ec657e485a14865f7b9f509161e46ebb2c2430e15ae39528d0e76a6f37e7 |

Auxiliary files also archived in the snapshot dir (README.md, meta.json, latest.json, LATEST.md) with hashes in manifest.json.
Full manifest: `warehouse/raw/eventwren/snapshot-20261225/manifest.json`

## Date window

- filed_at (events & filings): **2026-11-20 → 2026-12-18** (20 business days, per meta.json)
- accepted_at (events & filings, string, ET seconds precision): **2026-11-19T17:37:21 → 2026-12-18T17:29:59**
  - Note: accepted_at minimum is the evening of 2026-11-19, while filed_at starts 2026-11-20 — as stored in the parquet, not adjusted.
- changes / notable tables show the same filed_at window (2026-11-20 → 2026-12-18).

## Window advanced vs prior sample? — NO

Prior sample (`warehouse/raw/hunt3/eventwren/`, see survey-hunt3-verify-20261225.md): events 9,462 rows / filings 4,277 rows, filed_at 2026-11-20 → 2026-12-18.

This snapshot is **byte-identical** to the prior sample for both events.parquet and filings.parquet (same sha256, same sizes, same row counts). Upstream had not refreshed since 2026-12-20 at capture time (2026-12-25), so the window has **not advanced** — no new rows or dates were added.

Value of this capture: it establishes the first dated, manifest-verified archive baseline (`snapshot-20261225`) for the forward-accumulation series. Because Eventwren is a rolling ~20-business-day window with no backfill, future weekly snapshots will only preserve history if upstream has actually refreshed before the old window rolls off; the next capture should check lastModified/revision first and note explicitly if it is still ec401309.

## Licence — CC0 confirmed

**CC0-1.0 confirmed** from the dataset card: HF API `cardData.license: cc0-1.0` and tag `license:cc0-1.0`; README frontmatter `license: cc0-1.0`; `latest.json` `license.open: cc0-1.0`. Cleanest licence class, usable in production. (The card also advertises an optional paid commercial licence/support package — that does not change the open CC0 licence stated for the dataset itself.)

## Method

Downloaded at the pinned HF revision above via `resolve/<revision>/data/*.parquet`; row counts and filed_at/accepted_at min/max read directly from the parquet files (not taken from meta.json, though meta.json agrees: 4,277 filings / 9,462 events, filed 2026-11-20 to 2026-12-18). sha256 computed locally for every file.
