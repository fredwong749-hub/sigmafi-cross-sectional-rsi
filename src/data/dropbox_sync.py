#!/usr/bin/env python3
"""Incremental sync: local warehouse -> Dropbox /SigmaFi-Data (classified taxonomy).

Taxonomy (Dropbox /SigmaFi-Data/<category>/<source>/...):
  pv-daily/ pv-minute/ orderbook/ fundamentals/ 13f/ insider/ short-interest/
  borrow/ estimates/ news/ transcripts/ filings-8k/ security-master/
  curated/ quarantine/ reports/ manifests/ docs/

State: warehouse/.dropbox-sync-state.json {dropbox_path: {sha256,size,synced_at}}
Only new/changed files upload. Large multi-file datasets (ZipLime) are packed
into a single .tar per dataset+revision (parquet is already compressed) with a
file-list manifest beside it, so the Dropbox UI stays browsable.

Usage:
  dropbox_sync.py --dry-run          # list what would upload
  dropbox_sync.py                    # sync small/medium files + docs
  dropbox_sync.py --include-large    # also pack+upload ZipLime datasets (GB)
"""
import argparse, hashlib, json, os, subprocess, sys, tarfile, tempfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path.home() / "workspace/sigmafi-cross-sectional"
WH = ROOT / "warehouse"
STATE = WH / ".dropbox-sync-state.json"
DBX = "/opt/hatch/bin/dropbox"
BASE = "/SigmaFi-Data"

CATEGORIES = {
    "pv-daily": "日频价量。来源见各子目录 README；正式面板采购前为原型数据。",
    "pv-minute": "分钟级价量（待接入：Alpaca SIP/Databento 抽样校准）。",
    "orderbook": "L1/L2/L3 orderbook 与 tick（攻坚中：IEX DEEP/Databento）。",
    "fundamentals": "基本面 PIT。ZipLime company-fundamentals，Apache-2.0，knowledge_date PIT。",
    "13f": "机构持仓 13F。ZipLime institutional-portfolio-13f，Apache-2.0，filing-date PIT。",
    "insider": "内部人交易 Form 4。ZipLime insider-trading（当前 revision 缺主数据，见 audit）。",
    "short-interest": "FINRA semi-monthly short interest vintage 自存，内部研究用，勿再分发。",
    "borrow": "借券 fee/可借量。IBKR Shortstock 前向落库（通道待开）。",
    "estimates": "分析师一致预期周频快照（Yahoo quoteSummary，自用不分发）。",
    "news": "新闻（待接入：Tiingo News/GDELT）。",
    "transcripts": "Earnings transcripts（待接入，licence 定性中）。",
    "filings-8k": "SEC 8-K 事件层（待接入 ZipLime sec-8k-events）。",
    "security-master": "证券主数据。ZipLime security-master，ticker 有效区间 1960-2026。",
    "curated": "ETL 清洗后 PIT 面板（quarantine 隔离的脏行不在此）。",
    "quarantine": "ETL 隔离的脏数据行，带原因码，不静默丢弃。",
    "reports": "ETL verification 报告。",
    "manifests": "Pin 清单、下载 manifest、data-catalog 台账。",
    "docs": "设计/调研/架构文档（与 GitHub repo 同步）。",
}

# (local path, dropbox path) file mappings; directories expand recursively
MAPPINGS = [
    (ROOT / "data/finra", "short-interest/finra"),
    (ROOT / "data/estimates", "estimates/yahoo"),
    (WH / "curated", "curated"),
    (WH / "quarantine", "quarantine"),
    (WH / "reports", "reports"),
    (WH / "raw/pv", "pv-daily"),
    (WH / "raw/ibkr-borrow", "borrow/ibkr"),
    (WH / "README.md", "docs/warehouse-README.md"),
    (ROOT / "data-catalog.md", "manifests/data-catalog.md"),
    (ROOT / "repo/configs/ziplime_pins.yaml", "manifests/ziplime_pins.yaml"),
]
DOCS = ["design-v2.md", "design-ledger.md", "astra-handoff.md", "data-universe-plan.md",
        "data-etl-architecture.md", "survey-synthesis.md", "LOOP-STATE.md"]
for d in DOCS:
    MAPPINGS.append((ROOT / d, f"docs/{d}"))

ZIPLIME = {  # dataset -> category
    "company-fundamentals": "fundamentals",
    "institutional-portfolio-13f": "13f",
    "insider-trading": "insider",
    "security-master": "security-master",
}


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_state():
    return json.loads(STATE.read_text()) if STATE.exists() else {}


def save_state(s):
    STATE.write_text(json.dumps(s, indent=1, ensure_ascii=False))


def ensure_folder(path: str):
    subprocess.run([DBX, "call-tool", "--name", "create_folder",
                    "--arguments-json", json.dumps({"path": path})],
                   capture_output=True, text=True)


def upload(local: Path, dbx_path: str) -> bool:
    r = subprocess.run([DBX, "create-file", "--path", dbx_path, "--input", str(local)],
                       capture_output=True, text=True)
    if r.returncode != 0:
        print(f"FAIL {dbx_path}: {(r.stdout + r.stderr)[-300:]}", file=sys.stderr)
    return r.returncode == 0


def collect():
    items = []  # (local, dropbox_rel)
    for local, rel in MAPPINGS:
        if not local.exists():
            print(f"skip missing {local}", file=sys.stderr); continue
        if local.is_dir():
            for p in sorted(local.rglob("*")):
                if p.is_file():
                    items.append((p, f"{rel}/{p.relative_to(local)}"))
        else:
            items.append((local, rel))
    return items


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--include-large", action="store_true", help="pack+upload ZipLime GB datasets")
    args = ap.parse_args()
    state = load_state()
    now = datetime.now(timezone.utc).isoformat()
    uploaded = skipped = failed = 0
    total_bytes = 0

    # category READMEs
    tmp_base = WH / ".sync-tmp"; tmp_base.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=tmp_base) as td:
        jobs = []
        for cat, desc in CATEGORIES.items():
            p = Path(td) / f"{cat}-README.md"
            p.write_text(f"# {cat}\n\n{desc}\n\n分类规则：类别/数据源/频率/日期。PIT 与 licence 见 data-catalog 与各源 README。\n")
            jobs.append((p, f"{cat}/README.md"))
        jobs += collect()

        for local, rel in jobs:
            dbx_path = f"{BASE}/{rel}"
            try:
                digest, size = sha256(local), local.stat().st_size
            except FileNotFoundError:
                print(f"skip vanished (concurrent download?) {rel}", file=sys.stderr)
                continue
            if state.get(dbx_path, {}).get("sha256") == digest:
                skipped += 1; continue
            print(f"{'DRY ' if args.dry_run else ''}UPLOAD {rel} ({size/1e6:.2f} MB)")
            if args.dry_run:
                uploaded += 1; total_bytes += size; continue
            ensure_folder(str(Path(dbx_path).parent))
            if upload(local, dbx_path):
                state[dbx_path] = {"sha256": digest, "size": size, "synced_at": now}
                save_state(state); uploaded += 1; total_bytes += size
            else:
                failed += 1

        if args.include_large:
            for ds, cat in ZIPLIME.items():
                base = WH / "raw/ziplime" / ds
                if not base.exists():
                    continue
                for rev_dir in sorted(p for p in base.iterdir() if p.is_dir()):
                    rel = f"{cat}/ziplime/{ds}-{rev_dir.name}.tar"
                    dbx_path = f"{BASE}/{rel}"
                    # fingerprint = file list + sizes (avoid hashing GBs each run)
                    files = sorted(p for p in rev_dir.rglob("*") if p.is_file())
                    fp = hashlib.sha256("".join(
                        f"{p.relative_to(rev_dir)}:{p.stat().st_size}\n" for p in files
                    ).encode()).hexdigest()
                    if state.get(dbx_path, {}).get("fingerprint") == fp:
                        skipped += 1; continue
                    size = sum(p.stat().st_size for p in files)
                    print(f"{'DRY ' if args.dry_run else ''}PACK+UPLOAD {rel} "
                          f"({len(files)} files, {size/1e9:.2f} GB)")
                    if args.dry_run:
                        uploaded += 1; total_bytes += size; continue
                    tar_path = Path(td) / f"{ds}-{rev_dir.name}.tar"
                    with tarfile.open(tar_path, "w") as tf:
                        tf.add(rev_dir, arcname=f"{ds}/{rev_dir.name}")
                    manifest = Path(td) / "manifest.json"
                    manifest.write_text(json.dumps({
                        "dataset": ds, "revision": rev_dir.name, "files": len(files),
                        "bytes": size, "fingerprint": fp, "packed_at": now,
                        "file_list": [str(p.relative_to(rev_dir)) for p in files]}, indent=1))
                    ensure_folder(str(Path(dbx_path).parent))
                    # split >400MB tars into parts: single GB upload sessions get interrupted
                    part_size = 400 << 20
                    parts = []
                    if tar_path.stat().st_size > part_size:
                        with open(tar_path, "rb") as src:
                            i = 0
                            while chunk := src.read(part_size):
                                pp = Path(td) / f"{ds}-{rev_dir.name}.tar.part{i:03d}"
                                pp.write_bytes(chunk); parts.append(pp); i += 1
                    else:
                        parts = [tar_path]
                    ok = True
                    for pp in parts:
                        part_rel = f"{cat}/ziplime/{pp.name}" if len(parts) > 1 else rel
                        part_key = f"{BASE}/{part_rel}"
                        p_digest = sha256(pp)
                        if state.get(part_key, {}).get("sha256") == p_digest:
                            continue
                        if upload(pp, part_key):
                            state[part_key] = {"sha256": p_digest, "size": pp.stat().st_size,
                                               "synced_at": now}
                            save_state(state)
                        else:
                            ok = False
                    m = json.loads(manifest.read_text())
                    m["parts"] = [pp.name for pp in parts]
                    m["reassemble"] = ("cat " + " ".join(pp.name for pp in parts) +
                                       f" > {ds}-{rev_dir.name}.tar && tar xf {ds}-{rev_dir.name}.tar") \
                        if len(parts) > 1 else f"tar xf {ds}-{rev_dir.name}.tar"
                    manifest.write_text(json.dumps(m, indent=1))
                    ok2 = upload(manifest, f"{BASE}/{cat}/ziplime/{ds}-{rev_dir.name}.manifest.json")
                    if ok and ok2:
                        state[dbx_path] = {"fingerprint": fp, "size": size, "synced_at": now}
                        save_state(state); uploaded += 1; total_bytes += size
                    else:
                        failed += 1
                    tar_path.unlink(missing_ok=True)

    print(f"done: uploaded={uploaded} skipped={skipped} failed={failed} bytes={total_bytes/1e6:.1f} MB")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
