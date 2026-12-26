# ZipLime revision check — 20261226q

Check time: 2026-12-26T22:34:25Z (2026-12-26 16:34 CST, America/Mexico_City)
Method: GET https://huggingface.co/api/datasets/ZipLime/<name> for heads. Pins from `repo/configs/ziplime_pins.yaml`.
Previous check: survey-ziplime-revisions-20261226p.md — 3/4 match, 13F head b384881e (2026-12-26T09:23:58Z), pin NOT upgraded (b384881e managers book internally inconsistent, see survey-13f-recon-20261226m.md).

## Per-dataset pin vs head

| dataset | pin | head | match? | lastModified (head) |
|---|---|---|---|---|
| ZipLime/company-fundamentals | 33eee0dea4d236454a3f726bb3e90f37249c5747 | 33eee0dea4d236454a3f726bb3e90f37249c5747 | Yes | 2026-12-21T07:15:12.000Z |
| ZipLime/institutional-portfolio-13f | ffac5124552d3b8bfe4ea2e88199f609dfd60483 | b384881e1f8d6fe9870f11468f9293fd71d0cb1c | **No — known revision b384881e, NOT upgraded** | 2026-12-26T09:23:58.000Z |
| ZipLime/insider-trading | 56fc3c1d2fc02eda5803ca0c5ce035ebded5e60f | 56fc3c1d2fc02eda5803ca0c5ce035ebded5e60f | Yes | 2026-12-24T06:58:23.000Z |
| ZipLime/security-master | 3b922e657fe5140cf1de7a735a863276862d9c11 | 3b922e657fe5140cf1de7a735a863276862d9c11 | Yes | 2026-12-21T07:44:03.000Z |

- HTTP 200 for all 4 head calls. No 429 this round.
- **No head moved since 20261226p**: all four heads identical to the previous check. In particular, the 13F head has NOT moved again — it remains b384881e, so no new re-reconciliation is triggered by this round.
- 13F head remains b384881e; next upstream regeneration expected ~2026-12-27 ~09:23Z, when re-reconciliation must check whether the 3 deleted manager rows (CXW/ECHO/DOOR, §27) return.
- No other dataset moved.

## Action taken
- Pin NOT upgraded, nothing downloaded by this check.
