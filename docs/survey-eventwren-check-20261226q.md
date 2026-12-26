# Eventwren — forward-archive revision check (2026-12-26q)

Dataset: `CyberMax-tools/eventwren-sec-8k-events` (Hugging Face)
Check time: 2026-12-26T22:34:25Z (2026-12-26 16:34 CST, America/Mexico_City)
Method: HF API `https://huggingface.co/api/datasets/CyberMax-tools/eventwren-sec-8k-events`
Baseline snapshot: `warehouse/raw/eventwren/snapshot-20261225/`
Previous check: survey-eventwren-check-20261226p.md — head ec401309 (2026-12-20), unchanged.

## Result — NO REFRESH, revision unchanged

| Field | Baseline (known) | Current HF head | Changed? |
|---|---|---|---|
| HF revision (sha) | `ec401309b7f021973825f91bb477734ca4404a10` | `ec401309b7f021973825f91bb477734ca4404a10` | **No** |
| HF lastModified | 2026-12-20T04:42:12Z | 2026-12-20T04:42:12.000Z | **No** |
| Licence | CC0-1.0 | cc0-1.0 | No |

- HTTP 200 for the head call. No 429 this round.

## Action taken
- **No download performed.** Revision unchanged from ec401309 (2026-12-20).
- Baseline remains current: filed_at window 2026-11-20 → 2026-12-18.
- Next check should again compare revision first and only snapshot if it differs.
