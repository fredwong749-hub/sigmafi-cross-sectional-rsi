#!/usr/bin/env python3
"""Warehouse ingest integrity gate.

Checks raw ZipLime snapshot: file manifest vs disk, parquet readability,
row counts, partition continuity (year/month dirs), knowledge_date null rate.
Usage: python3 warehouse_ingest.py [--warehouse PATH] [--json]
"""
import argparse, json, os, re, sys
from collections import defaultdict

def check(warehouse):
    report = {"warehouse": warehouse, "datasets": {}, "ok": True}
    raw = os.path.join(warehouse, "raw", "ziplime")
    manifest_path = os.path.join(raw, "manifest.json")
    manifest = {}
    if os.path.exists(manifest_path):
        with open(manifest_path) as f:
            for e in json.load(f)["files"]:
                manifest[(e["dataset"], e["path"])] = e
    try:
        import pyarrow.parquet as pq
    except ImportError:
        pq = None
    for ds_dir in sorted(os.listdir(raw)) if os.path.isdir(raw) else []:
        ds_path = os.path.join(raw, ds_dir)
        if not os.path.isdir(ds_path):
            continue
        for rev in sorted(os.listdir(ds_path)):
            root = os.path.join(ds_path, rev)
            files, total_bytes, rows, kd_null, kd_total = [], 0, 0, 0, 0
            partitions = defaultdict(set)
            for dirpath, _, names in os.walk(root):
                for n in names:
                    p = os.path.join(dirpath, n)
                    rel = os.path.relpath(p, root)
                    files.append(rel)
                    total_bytes += os.path.getsize(p)
                    m = re.search(r"(20\d\d)[-/](\d{1,2})", rel)
                    if m:
                        partitions[int(m.group(1))].add(int(m.group(2)))
                    if pq and n.endswith(".parquet"):
                        try:
                            pf = pq.ParquetFile(p)
                            rows += pf.metadata.num_rows
                            cols = pf.schema_arrow.names
                            kd = next((c for c in cols if "knowledge" in c.lower()
                                       or c.lower() in ("available_at", "accepted_at")), None)
                            if kd and pf.metadata.num_rows:
                                t = pf.read(columns=[kd]).column(0)
                                kd_total += len(t)
                                kd_null += t.null_count
                        except Exception as e:
                            report["ok"] = False
                            files.append(f"UNREADABLE {rel}: {e}")
            missing = [k for k in manifest
                       if k[0].endswith("/" + ds_dir) and k[1] not in files]
            gaps = {y: sorted(set(range(min(ms), max(ms) + 1)) - ms)
                    for y, ms in partitions.items() if len(ms) > 1}
            gaps = {y: g for y, g in gaps.items() if g}
            report["datasets"][f"{ds_dir}@{rev}"] = {
                "files": len(files), "bytes": total_bytes, "parquet_rows": rows,
                "knowledge_date_null_rate": (kd_null / kd_total) if kd_total else None,
                "manifest_missing": len(missing), "partition_gaps": gaps}
            if missing:
                report["ok"] = False
    return report

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--warehouse", default=os.path.expanduser(
        "~/workspace/sigmafi-cross-sectional/warehouse"))
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    r = check(a.warehouse)
    print(json.dumps(r, indent=1) if a.json else
          "\n".join([f"ok={r['ok']}"] +
                    [f"{k}: files={v['files']} bytes={v['bytes']} rows={v['parquet_rows']} "
                     f"kd_null={v['knowledge_date_null_rate']} missing={v['manifest_missing']} "
                     f"gaps={v['partition_gaps']}" for k, v in r["datasets"].items()]))
    sys.exit(0 if r["ok"] else 1)
