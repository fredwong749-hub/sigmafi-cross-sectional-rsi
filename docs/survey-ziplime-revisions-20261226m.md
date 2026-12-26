# ZipLime revision check — 20261226m

Check time: 2026-12-26T10:34:01Z (2026-12-26 04:34 CST, America/Mexico_City)
Method: GET https://huggingface.co/api/datasets/ZipLime/<name> for heads. Pins from `repo/configs/ziplime_pins.yaml`.
Previous check: survey-ziplime-revisions-20261226l.md — 3/4 match, 13F known new revision 990c70ab, recon done SAFE.

## Per-dataset pin vs head

| dataset | pin | head | match? | lastModified (head) |
|---|---|---|---|---|
| ZipLime/company-fundamentals | 33eee0dea4d236454a3f726bb3e90f37249c5747 | 33eee0dea4d236454a3f726bb3e90f37249c5747 | Yes | 2026-12-21T07:15:12.000Z |
| ZipLime/institutional-portfolio-13f | ffac5124552d3b8bfe4ea2e88199f609dfd60483 | b384881e1f8d6fe9870f11468f9293fd71d0cb1c | **No — NEW revision beyond 990c70ab, NOT yet reconciled or upgraded** | 2026-12-26T09:23:58.000Z |
| ZipLime/insider-trading | 56fc3c1d2fc02eda5803ca0c5ce035ebded5e60f | 56fc3c1d2fc02eda5803ca0c5ce035ebded5e60f | Yes | 2026-12-24T06:58:23.000Z |
| ZipLime/security-master | 3b922e657fe5140cf1de7a735a863276862d9c11 | 3b922e657fe5140cf1de7a735a863276862d9c11 | Yes | 2026-12-21T07:44:03.000Z |

- HTTP 200 for all 4 head calls. No 429 this round.
- **13F head MOVED again**: 990c70ab (2026-12-25T09:23Z, reconciled SAFE in survey-13f-recon-20261225d.md) → b384881e (2026-12-26T09:23:58Z). This is a second upstream movement in ~24h; the pattern of daily ~09:23Z regeneration continues.
- No other dataset moved since 20261226l.

## Action taken
- Pin NOT upgraded, nothing downloaded by this check.
- Row-level reconciliation 990c70ab → b384881e commissioned this round (same method as survey-13f-recon-20261225d.md); verdict to be recorded in survey-13f-recon-20261226m.md and LOOP-STATE. Pin upgrade still awaits recon verdict + Dropbox pack finish + FongFong/Astra confirmation.
