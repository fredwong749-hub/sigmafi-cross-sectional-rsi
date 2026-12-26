#!/usr/bin/env python3
"""bt-side exporter — runs INSIDE the sigmafi-ai container on bt.

Invoked by the local orchestrator through ``access/bin/sf`` (or by hand)::

    bin/sf put src/data/bt_daily_sync/*.py jobs/bt_daily_sync/
    bin/sf 'cd /scratch && setsid nohup python jobs/bt_daily_sync/bt_export.py \
        --date 2026-12-23 > out/bt-sync/export-2026-12-23.log 2>&1 < /dev/null &'

For one trading day it exports the "new/changed" slice of every Tier-A
product as-is and every Tier-B product as an on-box aggregate, into
``/scratch/out/bt-sync/<date>/``, plus ``manifest.json`` (dataset, date,
rows, sha256, bytes per file). All platform reads go through ``sigmafi_sdk``
readers with an explicit ``as_of`` (the data socket has no backtest ceiling;
not passing it would read live data — a leak).

Idempotent: an existing output whose sha256 still matches its manifest
entry is kept (status ``cached``). Semi-monthly / frozen products with no
new data produce a ``no-new-data`` entry, not an error. A product whose SDK
reader cannot be resolved produces ``skipped:no-reader`` — reader signatures
are per the handbook snapshot and get confirmed on first live联调.

``--dry-run`` prints the export plan as JSON without importing the SDK or
touching data. Live integration ran 2026-12-26 (SSH three-hop route):
reader signatures verified against the container SDK, the four signature
mismatches from bt-verification-20261226.md fixed via adapters in
``resolve_reader`` — see bt-sync-integration-20261226.md.
"""
from __future__ import annotations

import argparse
import importlib
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from config import (ALL_DATASETS, BY_DATASET, REMOTE_OUT_ROOT, DatasetSpec,
                    as_of_for, export_order, previous_trading_day)
from manifest import build_entry, build_manifest, sha256_file


# ---------------------------------------------------------------------------
# SDK reader resolution (lazy: dry-run and tests never import sigmafi_sdk)
# ---------------------------------------------------------------------------

def resolve_reader(spec: DatasetSpec):
    """Return a callable ``f(symbols, start, end, as_of=..., **kw) -> DataFrame``
    or None. DATA.md §4 shapes: equity.bars(symbols, start, end, freq=,
    as_of=), events.*, fundamentals.*, features tables via features reader.
    Exact signatures are confirmed against the live handbook on联调; any
    mismatch surfaces as an export error entry, not a crash of the run.

    Three readers do NOT fit the generic ``(symbols, start, end)`` shape and
    get dedicated adapters (all verified live 2026-12-26, see
    bt-verification-20261226.md):

    * ``features.read`` — first positional is ``ids`` (feature names or a
      table id), not symbols. Feature tables are exported full-population
      (``symbols=None``): factor/session-keyed tables (factor_returns,
      factor_cov, calendar) raise ValueError if a symbols filter is passed.
    * ``reference.universe`` — first positional is the universe *name*;
      the default (``'top'``) silently returns the optionable top-500 by
      contract count, NOT the stocks universe. Always ``'all_common'``
      with the trade date as session.
    * ``reference.securities`` — signature ``(symbols=None, *, session,
      as_of)``; the security-master export is the full snapshot
      (``symbols=None``), not the day's traded subset.
    """
    if not spec.reader:
        return None
    mod_name, _, fn_name = spec.reader.rpartition(".")
    try:
        mod = importlib.import_module(f"sigmafi_sdk.{mod_name}")
        fn = getattr(mod, fn_name)
    except (ImportError, AttributeError):
        return None

    if spec.reader == "features.read":
        ids = list(spec.kwargs.get("ids") or [])

        def _read_features(symbols, start, end, as_of, **extra):
            return fn(ids, symbols=None, start=start, end=end, as_of=as_of)

        return _read_features

    if spec.reader == "reference.universe":
        def _read_universe(symbols, start, end, as_of, **extra):
            return fn("all_common", start, as_of=as_of)

        return _read_universe

    if spec.reader == "reference.securities":
        def _read_securities(symbols, start, end, as_of, **extra):
            return fn(None, as_of=as_of)

        return _read_securities

    if spec.reader == "equity.bars" and spec.dataset == "equity.bars_1d:panel":
        # The panel product is the full-security daily panel (14,436 rows
        # on 2026-12-23). Passing the universe symbol list both narrows it
        # to common stocks and raises DataMissing on names with no bar
        # that session (missing='raise' is the SDK default) — verified
        # live 2026-12-26. symbols=None reads the panel as published.
        def _read_panel(symbols, start, end, as_of, **extra):
            kw = dict(spec.kwargs)
            kw.update(extra)
            return fn(None, start, end, as_of=as_of, **kw)

        return _read_panel

    def _read(symbols, start, end, as_of, **extra):
        kw = dict(spec.kwargs)
        kw.update(extra)
        return fn(symbols, start, end, as_of=as_of, **kw)

    return _read


def load_universe(trade_date: str, as_of: str) -> list[str]:
    """PIT universe symbols for the trade date (reference.universe:stocks).

    Must pass the universe name explicitly: ``reference.universe()`` with
    defaults returns the optionable top-500 (by contract count), not the
    stocks universe (verified live 2026-12-26). Falls back to an empty
    list (= reader default, whole universe) if the reference reader is
    unavailable.
    """
    try:
        from sigmafi_sdk import reference
        df = reference.universe("all_common", trade_date, as_of=as_of)
        col = "symbol" if "symbol" in df.columns else df.columns[0]
        series = df[col]
        # SDK frames are polars (to_list); pandas stubs use tolist
        values = series.to_list() if hasattr(series, "to_list") \
            else series.tolist()
        return sorted({str(s) for s in values})
    except Exception:
        return []


# ---------------------------------------------------------------------------
# Export one dataset
# ---------------------------------------------------------------------------

def export_dataset(spec: DatasetSpec, trade_date: str, as_of: str,
                   out_dir: Path, symbols: list[str], force: bool) -> dict:
    import pandas as pd  # container research env; local tests stub this path

    fname = f"{spec.slug}__{trade_date}.parquet"
    out_path = out_dir / fname
    manifest_path = out_dir / "manifest.json"
    if out_path.exists() and not force and manifest_path.exists():
        prev = json.loads(manifest_path.read_text())
        for e in prev.get("entries", []):
            if e["file"] == fname and e["status"] in ("ok", "cached"):
                if sha256_file(out_path) == e["sha256"]:
                    return {**e, "status": "cached"}
    reader = resolve_reader(spec)
    if reader is None:
        return build_entry(spec.dataset, spec.tier, spec.category, out_path,
                           None, status="skipped:no-reader",
                           note="reader unresolved; confirm against live handbook")
    try:
        df = reader(symbols, trade_date, trade_date, as_of)
    except Exception as exc:  # one bad product must not kill the day's run
        return build_entry(spec.dataset, spec.tier, spec.category, out_path,
                           None, status="error", note=f"{type(exc).__name__}: {exc}")
    if df is None or len(df) == 0:
        return build_entry(spec.dataset, spec.tier, spec.category, out_path,
                           0, status="no-new-data",
                           note=f"cadence={spec.cadence}")
    if spec.tier == "B":
        from aggregates import AGGREGATES
        df = AGGREGATES[spec.aggregate](df)
    # The live SDK returns polars frames (write_parquet); local stubs and
    # tier-B aggregates are pandas (to_parquet). Support both.
    if hasattr(df, "write_parquet"):
        df.write_parquet(out_path)
    else:
        df.to_parquet(out_path, index=False)
    return build_entry(spec.dataset, spec.tier, spec.category, out_path,
                       int(len(df)), note=spec.notes)


def plan(trade_date: str, specs: list[DatasetSpec]) -> dict:
    return {
        "trade_date": trade_date,
        "as_of": as_of_for(trade_date),
        "out_dir": f"{REMOTE_OUT_ROOT}/{trade_date}",
        "datasets": [
            {"dataset": s.dataset, "tier": s.tier, "category": s.category,
             "priority": s.priority, "cadence": s.cadence,
             "reader": s.reader or None,
             "aggregate": s.aggregate or None,
             "file": f"{s.slug}__{trade_date}.parquet"}
            for s in export_order(specs)
        ],
    }


def run_one_day(trade_date: str, specs: list[DatasetSpec], out_root: str,
                force: bool, as_of_overrides: dict | None = None) -> int:
    as_of = as_of_for(trade_date)
    out_dir = Path(out_root) / trade_date
    out_dir.mkdir(parents=True, exist_ok=True)
    symbols = load_universe(trade_date, as_of)
    entries = []
    for s in export_order(specs):
        eff_as_of = (as_of_overrides or {}).get(s.reader, as_of)
        entry = export_dataset(s, trade_date, eff_as_of, out_dir, symbols,
                               force)
        if eff_as_of != as_of:
            entry = {**entry, "note": (entry["note"] +
                                       f" [as_of override: {eff_as_of}]")}
        entries.append(entry)
    # Merge with any existing manifest: a partial re-run (subset of
    # datasets, e.g. a features-only backfill pass) must not clobber the
    # entries of datasets it did not run.
    manifest_path = out_dir / "manifest.json"
    if manifest_path.exists():
        prev = json.loads(manifest_path.read_text())
        ran = {e["dataset"] for e in entries}
        entries += [e for e in prev.get("entries", [])
                    if e["dataset"] not in ran]
        entries.sort(key=lambda e: e["dataset"])
    manifest = build_manifest(trade_date, as_of, entries,
                              data_release=os.environ.get("SIGMAFI_DATA_RELEASE", ""))
    manifest_path.write_text(
        json.dumps(manifest, indent=1, ensure_ascii=False))
    bad = [e for e in entries if e["status"] == "error"]
    print(json.dumps({"trade_date": trade_date, "out": str(out_dir),
                      "totals": manifest["totals"],
                      "statuses": {s: sum(1 for e in entries if e["status"] == s)
                                   for s in {e["status"] for e in entries}}},
                     ensure_ascii=False))
    return 1 if bad else 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--date", help="trade date YYYY-MM-DD (default: previous trading day)")
    ap.add_argument("--datasets", help="comma-separated subset of dataset ids")
    ap.add_argument("--out-root", default=REMOTE_OUT_ROOT)
    ap.add_argument("--force", action="store_true", help="re-export even if cached")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--backfill-start", help="with --backfill-end: iterate trading "
                    "days in range, priority-1 (evaluator) datasets only — the "
                    "full-history prep for hill climbing (e.g. PV panel from 2018)")
    ap.add_argument("--backfill-end")
    ap.add_argument("--asof-override", help="ISO timestamp used instead of the "
                    "D+1 13:00 UTC pin for readers named in "
                    "--asof-override-readers (backfill only: historical "
                    "feature tables carry build/rebuild clocks later than "
                    "the D+1 pin — see bt-sync-integration-20261226.md)")
    ap.add_argument("--asof-override-readers", default="features.read",
                    help="comma-separated reader strings the override applies "
                    "to (default: features.read)")
    args = ap.parse_args(argv)

    trade_date = args.date or previous_trading_day(
        datetime.now(timezone.utc).date()).isoformat()
    specs = list(ALL_DATASETS)
    if args.datasets:
        wanted = {d.strip() for d in args.datasets.split(",")}
        specs = [s for s in specs if s.dataset in wanted]
        missing = wanted - {s.dataset for s in specs}
        if missing:
            print(f"unknown datasets: {sorted(missing)}", file=sys.stderr)
            return 2

    if args.dry_run:
        print(json.dumps(plan(trade_date, specs), indent=1, ensure_ascii=False))
        return 0

    overrides = {}
    if args.asof_override:
        overrides = {r.strip(): args.asof_override
                     for r in args.asof_override_readers.split(",")
                     if r.strip()}

    if args.backfill_start and args.backfill_end:
        from datetime import date, timedelta
        p1 = [s for s in specs if s.priority == 1]
        d = date.fromisoformat(args.backfill_start)
        end = date.fromisoformat(args.backfill_end)
        rc = 0
        while d <= end:
            if d.weekday() < 5:
                rc |= run_one_day(d.isoformat(), p1, args.out_root, args.force,
                                  as_of_overrides=overrides)
            d += timedelta(days=1)
        return rc

    return run_one_day(trade_date, specs, args.out_root, args.force,
                       as_of_overrides=overrides)


if __name__ == "__main__":
    raise SystemExit(main())
