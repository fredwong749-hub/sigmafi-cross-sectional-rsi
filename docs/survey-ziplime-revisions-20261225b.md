# ZipLime revision check + FINRA short interest re-probe — 20261225b

Check time: 2026-12-25T08:35Z (2026-12-25 02:35 CST, America/Mexico_City)
Method (ZipLime): GET https://huggingface.co/api/datasets/ZipLime/<name>, compare `sha` (head) and `lastModified` vs pins in `repo/configs/ziplime_pins.yaml` / task pins.
Method (FINRA): `curl -I` (HEAD) on the two URLs specified in the task. No download attempted for a 403 response.

## 1. ZipLime core 4 datasets — revision check

| dataset | pin | head | match? | lastModified |
|---|---|---|---|---|
| ZipLime/company-fundamentals | 33eee0dea4d236454a3f726bb3e90f37249c5747 (33eee0de) | 33eee0dea4d236454a3f726bb3e90f37249c5747 | Yes | 2026-12-21T07:15:12.000Z |
| ZipLime/security-master | 3b922e657fe5140cf1de7a735a863276862d9c11 (3b922e65) | 3b922e657fe5140cf1de7a735a863276862d9c11 | Yes | 2026-12-21T07:44:03.000Z |
| ZipLime/institutional-portfolio-13f | ffac5124552d3b8bfe4ea2e88199f609dfd60483 (ffac5124) | ffac5124552d3b8bfe4ea2e88199f609dfd60483 | Yes | 2026-12-24T09:18:22.000Z |
| ZipLime/insider-trading | 56fc3c1d2fc02eda5803ca0c5ce035ebded5e60f (56fc3c1d) | 56fc3c1d2fc02eda5803ca0c5ce035ebded5e60f | Yes | 2026-12-24T06:58:23.000Z |

- HTTP status for all 4 HF API calls: 200. No 429 encountered this round; no retry needed.
- Conclusion: 4/4 match, no new revision, no pin upgrade, no re-download / reconciliation needed.

## 2. FINRA short interest — next vintage re-probe

Existing naming in `data/finra/` (checked before probing):
- `finra_short_interest_settlement-20261130_fetched-20261224.csv`
- `finra_short_interest_settlement-20261130_fetched-20261224.parquet`
- `manifest.jsonl`
- `README.md`

Probe results (`curl -I`, 2026-12-25T08:35:04Z):

| URL | HTTP status | Content-Length | Date header |
|---|---|---|---|
| https://cdn.finra.org/equity/regsho/monthly/shrt20261215.csv | 403 Forbidden | (not present in HEAD response) | Fri, 25 Dec 2026 08:35:04 GMT |
| https://cdn.finra.org/equity/regsho/monthly/shrt20261130.csv | 403 Forbidden | (not present in HEAD response) | Fri, 25 Dec 2026 08:35:04 GMT |

Details:
- shrt20261215.csv: HTTP 403, Content-Type: application/xml, Server: cloudflare, x-cache: Error from cloudfront. Still unpublished / not downloadable at this path.
- shrt20261130.csv: HTTP 403 on this `regsho/monthly/` path in this round as well — note this differs from the task premise that it was OK in the previous round on this URL. The file already in `data/finra/` was originally fetched from `https://cdn.finra.org/equity/otcmarket/biweekly/shrt20261130.csv` per `data/finra/manifest.jsonl` / README.md.
- Action: Per instructions, did NOT download shrt20261215.csv (still 403). No file added to `data/finra/`, no sha256 / row count to report, no manifest entry created.
- Conclusion: settlement 2026-12-15 file still-unpublished (403) at the probed URL as of 2026-12-25T08:35Z.

## Summary

- ZipLime: 4/4 pins match head sha, lastModified unchanged from pins file.
- FINRA 20261215: still 403, not downloaded.
- FINRA 20261130 (control, same regsho/monthly path): also 403 this round.

## 父 agent 纠正注记（2026-12-25 02:35 CST）
上文 FINRA 复探用的是 regsho/monthly 路径，该路径对两期均 403，不具判别力。原始入库 manifest 记录的正确路径为 https://cdn.finra.org/equity/otcmarket/biweekly/shrt<date>.csv。用正确路径复核（curl -I，2026-12-25T08:35:34Z）：shrt20261215.csv = 403 Forbidden（仍未上线）；shrt20261130.csv = 200 OK（last-modified 2026-12-14）。结论不变：settlement 2026-12-15 期未发布，下轮继续复探；后续复探一律用 biweekly 路径。
