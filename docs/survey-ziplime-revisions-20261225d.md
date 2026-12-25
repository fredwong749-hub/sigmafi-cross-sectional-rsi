# ZipLime revision check — 20261225d (+ 13F 990c70ab reconciliation prep)

Check time: 2026-12-25T14:02:48Z (2026-12-25 08:02 CST, America/Mexico_City)
Method: GET https://huggingface.co/api/datasets/ZipLime/<name> for heads; GET /api/datasets/ZipLime/institutional-portfolio-13f/tree/<rev>?recursive=true for pin-vs-head file diff. Repo ids/pins from `repo/src/data/download_ziplime.py` CORE list and `repo/configs/ziplime_pins.yaml` (identical).
Previous check: survey-ziplime-revisions-20261225c.md at 2026-12-25T10:34Z — 3/4 match, 13F new revision 990c70ab found.

## Per-dataset pin vs head

| dataset | pin | head | HTTP | match? | lastModified (head) |
|---|---|---|---|---|---|
| ZipLime/company-fundamentals | 33eee0dea4d236454a3f726bb3e90f37249c5747 | 33eee0dea4d236454a3f726bb3e90f37249c5747 | 200 | Yes | 2026-12-21T07:15:12.000Z |
| ZipLime/security-master | 3b922e657fe5140cf1de7a735a863276862d9c11 | 3b922e657fe5140cf1de7a735a863276862d9c11 | 200 | Yes | 2026-12-21T07:44:03.000Z |
| ZipLime/institutional-portfolio-13f | ffac5124552d3b8bfe4ea2e88199f609dfd60483 | 990c70ab93258a60036bfadd5eff5b66af45f61f | 200 | **No — known new revision (unchanged since 20261225c)** | 2026-12-25T09:23:11.000Z |
| ZipLime/insider-trading | 56fc3c1d2fc02eda5803ca0c5ce035ebded5e60f | 56fc3c1d2fc02eda5803ca0c5ce035ebded5e60f | 200 | Yes | 2026-12-24T06:58:23.000Z |

- HTTP 200 for all 4 head calls and both 13F tree calls. No 429 this round.
- No dataset moved since 20261225c: 13F head is still 990c70ab (no second new revision).

## 13F revision diff: pin ffac5124 → head 990c70ab (reconciliation prep)

Tree-level diff via HF tree API (path / size / blob oid), both revisions:

| metric | pin ffac5124 | head 990c70ab | delta |
|---|---|---|---|
| file count | 395 | 395 | 0 |
| total size (bytes) | 5,733,651,544 | 5,733,651,284 | −260 |
| added files | — | — | 0 |
| removed files | — | — | 0 |
| changed files (oid differs) | — | — | 15 |
| unchanged files | — | — | 380 |

Changed files — **all 15 are in the managers dimension + manifest; zero holdings/filings parquet changed**:

| path | pin size | head size | Δ bytes |
|---|---|---|---|
| data/managers/knowledge_year=2013/part-0000.parquet | 282,371 | 282,375 | +4 |
| data/managers/knowledge_year=2014/part-0000.parquet | 740,805 | 740,836 | +31 |
| data/managers/knowledge_year=2015/part-0000.parquet | 810,194 | 810,148 | −46 |
| data/managers/knowledge_year=2016/part-0000.parquet | 764,209 | 764,040 | −169 |
| data/managers/knowledge_year=2017/part-0000.parquet | 748,171 | 748,149 | −22 |
| data/managers/knowledge_year=2018/part-0000.parquet | 791,068 | 791,073 | +5 |
| data/managers/knowledge_year=2019/part-0000.parquet | 835,659 | 835,620 | −39 |
| data/managers/knowledge_year=2020/part-0000.parquet | 811,856 | 811,831 | −25 |
| data/managers/knowledge_year=2021/part-0000.parquet | 875,019 | 875,000 | −19 |
| data/managers/knowledge_year=2022/part-0000.parquet | 889,173 | 889,190 | +17 |
| data/managers/knowledge_year=2023/part-0000.parquet | 825,129 | 825,141 | +12 |
| data/managers/knowledge_year=2024/part-0000.parquet | 842,094 | 842,086 | −8 |
| data/managers/knowledge_year=2025/part-0000.parquet | 837,777 | 837,777 | 0 (oid changed, size identical) |
| data/managers/knowledge_year=2026/part-0000.parquet | 899,601 | 899,600 | −1 |
| manifest.json | 12,511 | 12,511 | 0 (oid changed, size identical) |

Interpretation (tree-level evidence only; file contents not downloaded):
- The revision touches **only** `data/managers/knowledge_year=*/part-0000.parquet` (all 14 year partitions, 2013–2026) plus the dataset `manifest.json`. Every holdings and filings parquet (380 files) is byte-identical to the pin.
- Per-file size deltas are tiny (−169…+31 bytes on ~0.3–0.9 MB files; net −260 bytes on 5.73 GB) — consistent with small row-level corrections/enrichment in the managers dimension table, not a new holdings vintage or restatement of position data.
- Reconciliation implication: if the pin is upgraded, curated `holdings_13f` / `filings_13f` outputs should be unaffected; only any managers-derived join/lookup would need re-validation. Row-level confirmation (downloading the 14 managers files, ~10.97 MB total, and diffing rows vs pin) is still required before upgrading — not done this round.

Local baseline verified: warehouse pin copy `warehouse/raw/ziplime/institutional-portfolio-13f/ffac5124/` = 395 files / 5,733,651,544 bytes on disk, exactly matching the remote pin tree — local copy is a sound reconciliation baseline.

## Action taken

- None on pins: pin NOT upgraded, nothing downloaded. Reconciliation prep only, per loop rule.
- Next step: download just the 14 changed managers parquet files (~10.97 MB) at 990c70ab, row-diff vs pin copies, check manifest.json diff; if managers-only corrections confirmed benign, upgrade pin in `repo/configs/ziplime_pins.yaml` + `download_ziplime.py` and re-run only managers-affected validation (holdings/filings ETL outputs need no re-run).

## Summary

- ZipLime: 3/4 pins match head; 13F still at new revision 990c70ab (no further movement).
- 13F diff fully characterized at tree level: 395→395 files, −260 bytes net, changes confined to managers partitions + manifest.json; holdings/filings untouched.
