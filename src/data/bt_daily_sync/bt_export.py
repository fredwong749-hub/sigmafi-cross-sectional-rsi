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

A cache hit requires matching export scope, release, access version,
universe, transformation and local bytes (status ``cached``).
Semi-monthly / frozen products with no
new data produce a ``no-new-data`` entry, not an error. A product whose SDK
reader cannot be resolved produces ``skipped:no-reader`` — reader signatures
are per the handbook snapshot and get confirmed on first live联调.

``--dry-run`` prints the export plan as JSON without importing the SDK or
touching data. This file has never run against the real platform (bt not
yet connected from the orchestrator VM).
"""
from __future__ import annotations

import argparse
import hashlib
import importlib
import json
import os
import sys
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from config import (ALL_DATASETS, BY_DATASET, REMOTE_OUT_ROOT, DatasetSpec,
                    as_of_for, export_order, is_trading_day, previous_trading_day, session_bounds)
from manifest import FILE_STATES, build_entry, build_manifest, sha256_file


# ---------------------------------------------------------------------------
# SDK reader resolution (lazy: dry-run and tests never import sigmafi_sdk)
# ---------------------------------------------------------------------------

def resolve_reader(spec: DatasetSpec):
    """Return a callable ``f(symbols, start, end, as_of=..., **kw) -> DataFrame``
    or None. DATA.md §4 shapes: equity.bars(symbols, start, end, freq=,
    as_of=), events.*, fundamentals.*, features tables via features reader.
    Exact signatures are confirmed against the live handbook on联调; any
    mismatch surfaces as an export error entry, not a crash of the run.
    """
    if not spec.reader:
        return None
    mod_name, _, fn_name = spec.reader.rpartition(".")
    try:
        mod = importlib.import_module(f"sigmafi_sdk.{mod_name}")
        fn = getattr(mod, fn_name)
    except (ImportError, AttributeError):
        return None

    def _read(symbols, start, end, as_of, **extra):
        if spec.dataset == "reference.universe:stocks":
            frame = fn(as_of=membership_cutoff(start))
            if _symbols(frame) != symbols:
                raise ValueError("membership changed during export")
            return frame
        kw = dict(spec.kwargs)
        kw.update(extra)
        return fn(symbols, start, end, as_of=as_of, **kw)

    return _read


def membership_cutoff(trade_date: str) -> str:
    day = date.fromisoformat(trade_date)
    session = session_bounds(day)
    if not session or day.isoformat() != trade_date:
        raise ValueError("not a trading session")
    return session[1].isoformat()


def load_universe(as_of: str) -> list[str]:
    """Get transport symbols at the historical date, never a default all-name read."""
    from sigmafi_sdk import reference
    return _symbols(reference.universe(as_of=as_of))


def _symbols(df) -> list[str]:
    if df is None or "symbol" not in df.columns or df.empty:
        raise ValueError("universe unavailable or empty")
    symbols = df["symbol"].tolist()
    if any(not isinstance(symbol, str) or not symbol.strip() for symbol in symbols):
        raise ValueError("missing universe symbol")
    return sorted(set(symbols))


def _query_id(spec: DatasetSpec, trade_date: str, as_of: str, symbols: list[str]) -> str:
    """No cache reuse when release or access scope cannot be pinned."""
    release = os.environ.get("SIGMAFI_DATA_RELEASE", "").strip()
    access = os.environ.get("SIGMAFI_ACCESS_VERSION", "").strip()
    if not release or not access:
        return ""
    files = ("bt_export.py", "aggregates.py", "config.py", "manifest.py")
    key = [trade_date, as_of, membership_cutoff(trade_date), release, access, symbols, vars(spec),
           [sha256_file(Path(__file__).with_name(f)) for f in files]]
    return hashlib.sha256(json.dumps(key, sort_keys=True).encode()).hexdigest()


# ---------------------------------------------------------------------------
# Export one dataset
# ---------------------------------------------------------------------------

def export_dataset(spec: DatasetSpec, trade_date: str, as_of: str,
                   out_dir: Path, symbols: list[str], force: bool) -> dict:
    membership_cutoff(trade_date)
    if not symbols or not as_of:
        raise ValueError("explicit universe and as_of required")
    query_id = _query_id(spec, trade_date, as_of, symbols)

    fname = f"{spec.slug}__{trade_date}.parquet"
    out_path = out_dir / fname
    manifest_path = out_dir / "manifest.json"
    if query_id and out_path.is_file() and not force and manifest_path.is_file():
        prev = json.loads(manifest_path.read_text())
        hits = [e for e in prev.get("entries", []) if e.get("file") == fname]
        if len(hits) == 1 and (prev.get("trade_date"), prev.get("as_of"),
                               prev.get("data_release"), prev.get("scope")) == (
                trade_date, as_of, os.environ["SIGMAFI_DATA_RELEASE"].strip(), "transport_only"):
            e = hits[0]
            if (e.get("dataset") == spec.dataset and e.get("status") in FILE_STATES
                    and e.get("query_id") == query_id
                    and out_path.stat().st_size == e.get("bytes")
                    and sha256_file(out_path) == e.get("sha256")):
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
                           None, status="error", note=type(exc).__name__)
    if df is None or len(df) == 0:
        return build_entry(spec.dataset, spec.tier, spec.category, out_path,
                           0, status="no-new-data",
                           note=f"cadence={spec.cadence}")
    if spec.tier == "B":
        from aggregates import AGGREGATES
        df = AGGREGATES[spec.aggregate](df)
    temp = out_path.with_suffix(".parquet.tmp")
    df.to_parquet(temp, index=False)
    temp.replace(out_path)
    entry = build_entry(spec.dataset, spec.tier, spec.category, out_path,
                        int(len(df)), note=spec.notes)
    entry["query_id"] = query_id
    return entry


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
                force: bool, request_id: str = "") -> int:
    membership_at = membership_cutoff(trade_date)
    as_of = as_of_for(trade_date)
    out_dir = Path(out_root) / trade_date
    out_dir.mkdir(parents=True, exist_ok=True)
    # The next-day export cutoff cannot identify who belonged on trade_date.
    # This EOD population is only for transport, not the DSL eligibility view.
    try:
        symbols = load_universe(membership_at)
    except Exception as exc:
        print(f"universe unavailable: {type(exc).__name__}", file=sys.stderr)
        return 1
    entries = [export_dataset(s, trade_date, as_of, out_dir, symbols, force)
               for s in export_order(specs)]
    release = os.environ.get("SIGMAFI_DATA_RELEASE", "").strip()
    manifest = build_manifest(trade_date, as_of, entries, data_release=release)
    manifest.update(request_id=request_id, membership_at=membership_at,
                    symbol_count=len(symbols),
                    symbols_sha256=hashlib.sha256(json.dumps(symbols).encode()).hexdigest())
    temp = out_dir / "manifest.json.tmp"
    temp.write_text(json.dumps(manifest, indent=1, ensure_ascii=False))
    temp.replace(out_dir / "manifest.json")
    bad = [e for e in entries if e["status"] in ("error", "skipped:no-reader")]
    print(json.dumps({"trade_date": trade_date, "out": str(out_dir),
                      "totals": manifest["totals"],
                      "statuses": {s: sum(1 for e in entries if e["status"] == s)
                                   for s in {e["status"] for e in entries}}},
                     ensure_ascii=False))
    return 1 if bad or not release or not entries else 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--date", help="trade date YYYY-MM-DD (default: previous trading day)")
    ap.add_argument("--request-id", default="")
    ap.add_argument("--datasets", help="comma-separated subset of dataset ids")
    ap.add_argument("--out-root", default=REMOTE_OUT_ROOT)
    ap.add_argument("--force", action="store_true", help="re-export even if cached")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--backfill-start", help="with --backfill-end: iterate trading "
                    "days in range, priority-1 (evaluator) datasets only — the "
                    "full-history prep for hill climbing (e.g. PV panel from 2018)")
    ap.add_argument("--backfill-end")
    args = ap.parse_args(argv)

    trade_date = args.date or previous_trading_day().isoformat()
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

    if args.backfill_start and args.backfill_end:
        p1 = [s for s in specs if s.priority == 1]
        d = date.fromisoformat(args.backfill_start)
        end = date.fromisoformat(args.backfill_end)
        rc = 0
        while d <= end:
            if is_trading_day(d):
                rc |= run_one_day(d.isoformat(), p1, args.out_root, args.force)
            d += timedelta(days=1)
        return rc

    return run_one_day(trade_date, specs, args.out_root, args.force, args.request_id)


if __name__ == "__main__":
    raise SystemExit(main())
