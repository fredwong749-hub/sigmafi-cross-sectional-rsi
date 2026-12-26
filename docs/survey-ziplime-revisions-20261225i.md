# ZipLime revision check — 20261225i

Check time: 2026-12-26T02:34:02Z (2026-12-25 20:34 CST, America/Mexico_City)
Method: GET https://huggingface.co/api/datasets/ZipLime/<name> for heads. Pins from `repo/configs/ziplime_pins.yaml`.
Previous check: survey-ziplime-revisions-20261225h.md — 3/4 match, 13F known new revision 990c70ab, recon done SAFE.

## Per-dataset pin vs head

| dataset | pin | head | match? | lastModified (head) |
|---|---|---|---|---|
| ZipLime/company-fundamentals | 33eee0dea4d236454a3f726bb3e90f37249c5747 | 33eee0dea4d236454a3f726bb3e90f37249c5747 | Yes | 2026-12-21T07:15:12.000Z |
| ZipLime/institutional-portfolio-13f | ffac5124552d3b8bfe4ea2e88199f609dfd60483 | 990c70ab93258a60036bfadd5eff5b66af45f61f | No — known new revision, NOT yet upgraded | 2026-12-25T09:23:11.000Z |
| ZipLime/insider-trading | 56fc3c1d2fc02eda5803ca0c5ce035ebded5e60f | 56fc3c1d2fc02eda5803ca0c5ce035ebded5e60f | Yes | 2026-12-24T06:58:23.000Z |
| ZipLime/security-master | 3b922e657fe5140cf1de7a735a863276862d9c11 | 3b922e657fe5140cf1de7a735a863276862d9c11 | Yes | 2026-12-21T07:44:03.000Z |

- HTTP 200 for all 4 head calls. No 429 this round.
- 13F head has NOT moved beyond 990c70ab — identical to rounds c–h, lastModified unchanged.
- No other dataset moved since 20261225h.

## Action taken
- None on pins: pin NOT upgraded, nothing downloaded. Awaiting Dropbox pack finish + FongFong/Astra confirmation (recon 20261225d verdict SAFE).
