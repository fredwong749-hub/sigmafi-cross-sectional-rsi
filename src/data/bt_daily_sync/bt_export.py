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

Roster reads use the XNYS session close. The next-day transfer ceiling
is not a feature availability timestamp. Subsets write below _partial/
and vintage overrides below _rebuild/ in the specified output root.
Neither can acknowledge a full daily request. A skipped reader or an
unpinned release leaves a manifest for diagnosis and a nonzero exit.

A cache hit requires matching export scope, release, access version,
universe, transformation and local bytes (status ``cached``). Semi-monthly / frozen products with no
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
import hashlib
import importlib
import json
import os
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from config import (ALL_DATASETS, BY_DATASET, REMOTE_OUT_ROOT, DatasetSpec,
                    as_of_for, export_order, is_trading_day, previous_trading_day, session_bounds)
from manifest import FILE_STATES, build_entry, build_manifest, sha256_file, verify_manifest


# ---------------------------------------------------------------------------
# SDK reader resolution (lazy: dry-run and tests never import sigmafi_sdk)
# ---------------------------------------------------------------------------

def resolve_reader(spec: DatasetSpec):
    """Return a callable ``f(symbols, start, end, as_of=..., **kw) -> DataFrame``
    or None. DATA.md §4 shapes: equity.bars(symbols, start, end, freq=,
    as_of=), events.*, fundamentals.*, features tables via features reader.
    Exact signatures are confirmed against the live handbook on联调; any
    mismatch surfaces as an export error entry, not a crash of the run.

    Four readers do NOT fit the generic ``(symbols, start, end)`` shape and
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
    * The daily equity panel reads all symbols using the panel adapter.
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


def membership_cutoff(trade_date: str) -> str:
    day = date.fromisoformat(trade_date)
    session = session_bounds(day)
    if not session or day.isoformat() != trade_date:
        raise ValueError("not a trading session")
    return session[1].isoformat()


def load_universe(trade_date: str, as_of: str) -> list[str]:
    """Pin the common-stock membership to an explicit session and read time."""
    from sigmafi_sdk import reference
    return _symbols(reference.universe("all_common", trade_date, as_of=as_of))


def _symbols(df) -> list[str]:
    if df is None or "symbol" not in df.columns:
        raise ValueError("universe unavailable")
    series = df["symbol"]
    symbols = series.to_list() if hasattr(series, "to_list") else series.tolist()
    if not symbols or any(not isinstance(s, str) or not s.strip() for s in symbols):
        raise ValueError("empty universe or missing symbol")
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
    if (query_id and not out_path.is_symlink() and out_path.is_file()
            and not force and manifest_path.is_file()):
        prev = json.loads(manifest_path.read_text())
        hits = [e for e in prev.get("entries", []) if e.get("file") == fname]
        if len(hits) == 1 and (prev.get("trade_date"), prev.get("as_of"),
                               prev.get("data_release"), prev.get("scope")) == (
                trade_date, as_of, os.environ["SIGMAFI_DATA_RELEASE"].strip(), "transport_only"):
            e = hits[0]
            if (e.get("dataset") == spec.dataset and e.get("status") in FILE_STATES
                    and not prev.get("as_of_overrides")
                    and e.get("read_as_of", as_of) == as_of
                    and "as_of override:" not in e.get("note", "")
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
        if spec.reader == "reference.universe" and _symbols(df) != symbols:
            raise ValueError("membership changed during export")
    except Exception as exc:  # one bad product must not kill the day's run
        return build_entry(spec.dataset, spec.tier, spec.category, out_path,
                           None, status="error", note=type(exc).__name__)
    if df is None or len(df) == 0:
        return build_entry(spec.dataset, spec.tier, spec.category, out_path,
                           0, status="no-new-data",
                           note=f"cadence={spec.cadence}")
    if spec.tier == "B":
        from aggregates import AGGREGATES
        if hasattr(df, "to_pandas"):
            df = df.to_pandas()
        df = AGGREGATES[spec.aggregate](df)
    temp = out_path.with_suffix(".parquet.tmp")
    if hasattr(df, "write_parquet"):
        df.write_parquet(temp)
    else:
        df.to_parquet(temp, index=False)
    temp.replace(out_path)
    entry = build_entry(spec.dataset, spec.tier, spec.category, out_path,
                        int(len(df)), note=spec.notes)
    entry["query_id"] = query_id
    return entry


def _target(specs, out_root, request_id, as_of_overrides):
    if not isinstance(request_id, str) or (request_id and not request_id.isalnum()):
        raise ValueError("invalid request ID")
    overrides = {} if as_of_overrides is None else as_of_overrides
    if as_of_overrides is not None and (not isinstance(overrides, dict) or not overrides):
        raise ValueError("override requires a nonempty reader map")
    names = [s.dataset for s in specs]
    if (not names or len(names) != len(set(names))
            or any(BY_DATASET.get(s.dataset) != s for s in specs)):
        raise ValueError("empty, repeated or unknown dataset")
    partial = set(names) != {s.dataset for s in ALL_DATASETS}
    if overrides:
        if ("" in overrides or set(overrides) - {s.reader for s in specs}
                or "reference.universe" in overrides):
            raise ValueError("unknown reader or membership clock override")
        for ts in overrides.values():
            if not isinstance(ts, str) or datetime.fromisoformat(ts).utcoffset() != timedelta(0):
                raise ValueError("override must be UTC")
    scope = "rebuild" if overrides else "partial" if partial else "transport_only"
    root = Path(out_root)
    if scope != "transport_only":
        if request_id:
            raise ValueError("partial or rebuild cannot complete a daily request")
        root = root / ("_" + scope)
    return scope, root, overrides


def plan(trade_date: str, specs: list[DatasetSpec], out_root: str = REMOTE_OUT_ROOT,
         request_id: str = "", as_of_overrides: dict[str, str] | None = None) -> dict:
    membership_at = membership_cutoff(trade_date)
    scope, root, overrides = _target(specs, out_root, request_id, as_of_overrides)
    return {
        "membership_at": membership_at,
        "scope": scope,
        "as_of_overrides": overrides,
        "trade_date": trade_date,
        "as_of": as_of_for(trade_date),
        "out_dir": str(root / trade_date),
        "datasets": [
            {"dataset": s.dataset, "tier": s.tier, "category": s.category,
             "priority": s.priority, "cadence": s.cadence,
             "reader": s.reader or None,
             "read_as_of": _read_clock(s, membership_at, as_of_for(trade_date), overrides),
             "aggregate": s.aggregate or None,
             "file": f"{s.slug}__{trade_date}.parquet"}
            for s in export_order(specs)
        ],
    }


def _read_clock(spec, membership_at, as_of, overrides):
    if spec.reader == "reference.universe":
        return membership_at
    return overrides.get(spec.reader, as_of)


def run_one_day(trade_date: str, specs: list[DatasetSpec], out_root: str,
                force: bool, as_of_overrides: dict[str, str] | None = None, *,
                request_id: str = "") -> int:
    membership_at = membership_cutoff(trade_date)
    as_of = as_of_for(trade_date)
    scope, root, overrides = _target(specs, out_root, request_id, as_of_overrides)
    names = {s.dataset for s in specs}
    out_dir = root / trade_date
    # The next-day export cutoff cannot identify who belonged on trade_date.
    # This EOD population is only for transport, not the DSL eligibility view.
    try:
        symbols = load_universe(trade_date, membership_at)
    except Exception as exc:
        print(f"universe unavailable: {type(exc).__name__}", file=sys.stderr)
        return 1
    out_dir.mkdir(parents=True, exist_ok=True)
    release = os.environ.get("SIGMAFI_DATA_RELEASE", "").strip()
    meta = dict(scope=scope, data_release=release, trade_date=trade_date,
                as_of=as_of, as_of_overrides=overrides, membership_at=membership_at,
                symbol_count=len(symbols),
                symbols_sha256=hashlib.sha256(json.dumps(symbols).encode()).hexdigest())
    entries = []
    # Incremental reruns may retain only compatible items within their own scope.
    # Never carry any old item into a new orchestrator request.
    previous = out_dir / "manifest.json"
    if scope != "transport_only" and previous.exists():
        prior = json.loads(previous.read_text())
        if any(prior.get(k) != v for k, v in meta.items()) or verify_manifest(prior, out_dir):
            raise ValueError("incompatible prior export, use a fresh output root")
        for e in prior["entries"]:
            if e["dataset"] not in names:
                if e["status"] in FILE_STATES:
                    spec = BY_DATASET[e["dataset"]]
                    clock = _read_clock(spec, membership_at, as_of, overrides)
                    key = _query_id(spec, trade_date, clock, symbols)
                    if not key or e.get("query_id") != key or e.get("read_as_of") != clock:
                        raise ValueError("cannot authenticate retained entry")
                entries.append(e)
    for s in export_order(specs):
        eff_as_of = _read_clock(s, membership_at, as_of, overrides)
        entry = export_dataset(s, trade_date, eff_as_of, out_dir, symbols,
                               force)
        entry["read_as_of"] = eff_as_of
        if s.reader in overrides:
            entry = {**entry, "note": (entry["note"] +
                                       f" [as_of override: {eff_as_of}]")}
        entries.append(entry)
    entries.sort(key=lambda e: e["dataset"])
    manifest = build_manifest(trade_date, as_of, entries, data_release=release)
    manifest.update(request_id=request_id, **meta)
    temp = out_dir / "manifest.json.tmp"
    temp.write_text(json.dumps(manifest, indent=1, ensure_ascii=False))
    temp.replace(out_dir / "manifest.json")
    bad = [e for e in entries if e["status"] in ("error", "skipped:no-reader")]
    print(json.dumps({"trade_date": trade_date, "out": str(out_dir), "scope": scope,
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
    ap.add_argument("--asof-override", help="ISO timestamp used instead of the "
                    "D+1 13:00 UTC pin for readers named in "
                    "--asof-override-readers (backfill only: historical "
                    "feature tables carry build/rebuild clocks later than "
                    "the D+1 pin — see bt-sync-integration-20261226.md)")
    ap.add_argument("--asof-override-readers",
                    help="comma-separated reader strings the override applies "
                    "to (default: features.read)")
    args = ap.parse_args(argv)

    specs = list(ALL_DATASETS)
    if args.datasets is not None:
        wanted = {d.strip() for d in args.datasets.split(",")}
        specs = [s for s in specs if s.dataset in wanted]
        missing = wanted - {s.dataset for s in specs}
        if missing:
            print(f"unknown datasets: {sorted(missing)}", file=sys.stderr)
            return 2

    backfill = args.backfill_start is not None
    if backfill != (args.backfill_end is not None):
        ap.error("both backfill dates are required")
    if backfill and args.date is not None:
        ap.error("date and backfill are mutually exclusive")
    if args.request_id and (backfill or args.datasets is not None):
        ap.error("request ID is reserved for full daily exports")
    overrides = None
    if args.asof_override is not None:
        if not backfill:
            ap.error("as-of override requires a backfill range")
        readers = (args.asof_override_readers if args.asof_override_readers is not None
                   else "features.read")
        overrides = {r.strip(): args.asof_override for r in readers.split(",")}
    elif args.asof_override_readers is not None:
        ap.error("override readers require a timestamp")

    # Validate the whole range and override map before any read, including
    # dry-run. The preview reports the first actual exchange session.
    try:
        if backfill:
            specs = [s for s in specs if s.priority == 1]
            start = date.fromisoformat(args.backfill_start)
            end = date.fromisoformat(args.backfill_end)
            if (start.isoformat(), end.isoformat()) != (args.backfill_start, args.backfill_end):
                ap.error("expected dates in YYYY-MM-DD")
            if start > end:
                ap.error("reversed backfill dates")
            sessions = []
            for n in range((end - start).days + 1):
                day = start + timedelta(days=n)
                if is_trading_day(day):
                    sessions.append(day.isoformat())
            if not sessions:
                ap.error("backfill has no trading sessions")
        else:
            sessions = [previous_trading_day().isoformat() if args.date is None else args.date]
        preview = plan(sessions[0], specs, args.out_root, args.request_id, overrides)
    except (ValueError, OverflowError) as exc:
        ap.error(str(exc))
    if args.dry_run:
        preview.update(backfill_end=args.backfill_end, session_count=len(sessions))
        print(json.dumps(preview, indent=1, ensure_ascii=False))
        return 0
    rc = 0
    for day in sessions:
        rc |= run_one_day(day, specs, args.out_root, args.force, request_id=args.request_id,
                          as_of_overrides=overrides)
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
