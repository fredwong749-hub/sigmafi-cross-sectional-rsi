# ZipLime revision check — 20261226n

Check time: 2026-12-26T17:02:31Z (2026-12-26 11:02 CST, America/Mexico_City)
Method: GET https://huggingface.co/api/datasets/ZipLime/<name> for heads. Pins from `repo/configs/ziplime_pins.yaml`.
Previous check: survey-ziplime-revisions-20261226m.md — 3/4 match, 13F head b384881e (2026-12-26T09:23:58Z), not yet reconciled or upgraded.

## Per-dataset pin vs head

| dataset | pin | head | match? | lastModified (head) |
|---|---|---|---|---|
| ZipLime/company-fundamentals | 33eee0dea4d236454a3f726bb3e90f37249c5747 | 33eee0dea4d236454a3f726bb3e90f37249c5747 | Yes | 2026-12-21T07:15:12.000Z |
| ZipLime/institutional-portfolio-13f | ffac5124552d3b8bfe4ea2e88199f609dfd60483 | b384881e1f8d6fe9870f11468f9293fd71d0cb1c | **No — known revision b384881e, NOT yet reconciled or upgraded** | 2026-12-26T09:23:58.000Z |
| ZipLime/insider-trading | 56fc3c1d2fc02eda5803ca0c5ce035ebded5e60f | 56fc3c1d2fc02eda5803ca0c5ce035ebded5e60f | Yes | 2026-12-24T06:58:23.000Z |
| ZipLime/security-master | 3b922e657fe5140cf1de7a735a863276862d9c11 | 3b922e657fe5140cf1de7a735a863276862d9c11 | Yes | 2026-12-21T07:44:03.000Z |

- HTTP 200 for all 4 head calls. No 429 this round.
- **No head moved since 20261226m**: all four heads identical to the previous check.
- 13F head remains b384881e (2026-12-26T09:23:58Z), unchanged from round m — the expected next upstream regeneration (~2026-12-27 ~09:23Z, following the daily ~09:23Z pattern) has not happened yet at this round's check time (2026-12-26T17:02Z).
- No other dataset moved since 20261226m.

## Action taken
- Pin NOT upgraded, nothing downloaded by this check.
- 13F pin upgrade still awaits row-level reconciliation verdict for 990c70ab → b384881e + Dropbox pack finish + FongFong/Astra confirmation (per round m).
