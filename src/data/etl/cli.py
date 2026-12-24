"""Run cleaning pipelines on landed snapshots.

Usage (from repo/):
  PYTHONPATH=src python3 -m data.etl.cli \
      --root ~/workspace/sigmafi-cross-sectional

Writes warehouse/curated/<table>.parquet,
warehouse/quarantine/<table>.parquet and
warehouse/reports/<table>.json. Raw is never modified.
"""
from __future__ import annotations

import argparse
import glob
import json
import os

import pandas as pd

from . import pipelines


def _write(root: str, table: str, curated, quarantine, report) -> dict:
    for sub in ("curated", "quarantine", "reports"):
        os.makedirs(os.path.join(root, "warehouse", sub), exist_ok=True)
    curated.to_parquet(os.path.join(root, "warehouse", "curated",
                                    f"{table}.parquet"), index=False)
    if len(quarantine):
        quarantine.to_parquet(os.path.join(root, "warehouse", "quarantine",
                                           f"{table}.parquet"), index=False)
    with open(os.path.join(root, "warehouse", "reports",
                           f"{table}.json"), "w") as fh:
        json.dump(report.to_dict(), fh, indent=1, default=str)
    return {"table": table, "rows_in": report.rows_in,
            "curated": report.rows_curated,
            "quarantined": report.rows_quarantined,
            "passed": report.passed,
            "quarantine_reasons": report.quarantine_reasons}


def run(root: str) -> list[dict]:
    out = []
    finra_files = sorted(glob.glob(os.path.join(
        root, "data", "finra", "*.parquet")))
    if finra_files:
        raw = pd.read_parquet(finra_files[-1])
        rev = os.path.basename(finra_files[-1]).replace(".parquet", "")
        out.append(_write(root, "finra_short_interest",
                          *pipelines.clean_finra(raw, rev)))
    est_files = sorted(glob.glob(os.path.join(
        root, "data", "estimates", "*.parquet")))
    if est_files:
        raw = pd.read_parquet(est_files[-1])
        rev = os.path.basename(est_files[-1]).replace(".parquet", "")
        out.append(_write(root, "analyst_estimates_snapshot",
                          *pipelines.clean_estimates(raw, rev)))
    sm = glob.glob(os.path.join(
        root, "warehouse", "raw", "ziplime", "security-master", "*",
        "data", "issuers", "*.parquet"))
    if sm:
        raw = pd.read_parquet(sm[0])
        rev = sm[0].split(os.sep)[-5]
        corpus_ts = pd.Timestamp(
            os.path.getmtime(sm[0]), unit="s", tz="UTC")
        out.append(_write(root, "security_master_issuers",
                          *pipelines.clean_security_master(
                              raw, rev, corpus_ts)))
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=os.path.expanduser(
        "~/workspace/sigmafi-cross-sectional"))
    args = ap.parse_args()
    for row in run(args.root):
        print(json.dumps(row, default=str))
