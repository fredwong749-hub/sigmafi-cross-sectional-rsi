# Eventwren — forward-archive revision check (2026-12-25h)

Dataset: `CyberMax-tools/eventwren-sec-8k-events` (Hugging Face)
Source: https://huggingface.co/datasets/CyberMax-tools/eventwren-sec-8k-events
Check time: 2026-12-26T00:34:02Z (2026-12-25 18:34 CST, America/Mexico_City)
Method: HF API `https://huggingface.co/api/datasets/CyberMax-tools/eventwren-sec-8k-events`, same as survey-eventwren-check-20261225g.md.
Baseline snapshot: `warehouse/raw/eventwren/snapshot-20261225/`

## Result — NO REFRESH, revision unchanged

| Field | Baseline (known) | Current HF head (this check) | Changed? |
|---|---|---|---|
| HF revision (sha) | `ec401309b7f021973825f91bb477734ca4404a10` (short: ec401309) | `ec401309b7f021973825f91bb477734ca4404a10` | **No** |
| HF lastModified | 2026-12-20T04:42:12Z | 2026-12-20T04:42:12.000Z | **No** |
| Licence | CC0-1.0 | CC0-1.0 (`cardData.license: cc0-1.0`, tag `license:cc0-1.0`) | No |

## Action taken

- **No download performed.** Revision unchanged from ec401309 (2026-12-20), so per instructions no snapshot was downloaded and no new snapshot directory was created.
- Baseline remains current: filed_at window 2026-11-20 → 2026-12-18 (see survey-eventwren-check-20261225g.md / snapshot-20261225 manifest).
- Next check should again compare revision first and only snapshot if the revision differs from `ec401309b7f021973825f91bb477734ca4404a10`.
