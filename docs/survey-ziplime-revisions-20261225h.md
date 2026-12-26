# ZipLime revision check — 20261225h

Check time: 2026-12-26T00:34:12Z (2026-12-25 18:34 CST, America/Mexico_City)
Method: GET https://huggingface.co/api/datasets/ZipLime/<name> for heads. Repo ids/pins from `repo/configs/ziplime_pins.yaml` and `repo/src/data/download_ziplime.py` CORE list (identical).
Previous check: survey-ziplime-revisions-20261225g.md at 2026-12-25T22:34:15Z — 3/4 match, 13F known new revision 990c70ab, recon done SAFE.

## Per-dataset pin vs head

| dataset | pin | head | match? | lastModified (head) |
|---|---|---|---|---|
| ZipLime/company-fundamentals | 33eee0dea4d236454a3f726bb3e90f37249c5747 | 33eee0dea4d236454a3f726bb3e90f37249c5747 | Yes | 2026-12-21T07:15:12.000Z |
| ZipLime/institutional-portfolio-13f | ffac5124552d3b8bfe4ea2e88199f609dfd60483 | 990c70ab93258a60036bfadd5eff5b66af45f61f | No — known new revision, NOT yet upgraded | 2026-12-25T09:23:11.000Z |
| ZipLime/insider-trading | 56fc3c1d2fc02eda5803ca0c5ce035ebded5e60f | 56fc3c1d2fc02eda5803ca0c5ce035ebded5e60f | Yes | 2026-12-24T06:58:23.000Z |
| ZipLime/security-master | 3b922e657fe5140cf1de7a735a863276862d9c11 | 3b922e657fe5140cf1de7a735a863276862d9c11 | Yes | 2026-12-21T07:44:03.000Z |

- HTTP 200 for all 4 head calls. No 429 this round.
- 13F head has NOT moved beyond 990c70ab93258a60036bfadd5eff5b66af45f61f — identical to 20261225c, 20261225d, 20261225e, 20261225f and 20261225g, lastModified unchanged at 2026-12-25T09:23:11.000Z. No second new revision.
- No other dataset moved since 20261225g.

## Action taken

- None on pins: pin NOT upgraded, nothing downloaded. Recheck only, per task instruction.
- Prior reconciliation (20261225d): 13F pin ffac5124 → head 990c70ab diff confined to managers partitions + manifest.json (395→395 files, −260 bytes net, holdings/filings untouched), assessed SAFE to upgrade pending row-level managers diff — still not upgraded in this round, awaiting Dropbox pack finish + FongFong/Astra confirmation.

## Summary

- ZipLime: 3/4 pins match head; 13F still at known new revision 990c70ab (no further movement).
