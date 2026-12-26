"""Offline P10a evidence inspection. No SDK access, label evaluation or writes.

--transport DIR checks an existing bt manifest.json and its local Parquet
files. This can never supply D43 evidence. --bundle DIR --pin SHA256 checks
an independently pinned intake.json. Its transfers each reference three
bt-shaped manifests with independent relative {file, sha256} references.
Only the received copy needs the underlying files adjacent to its manifest.
The comparison is for byte-preserving transfers. Transformed tables require
separate lineage. Week entries link two metadata-only Parquet projections
(members and evidence) derived by the approved data operator. These are
logical evidence columns, not guesses about platform SDK column names.

See tests/test_intake.py for a complete example. Passing checks does not
authenticate the reviewer, recompute the underlying features or confer access.
"""
from __future__ import annotations

import argparse
from collections import Counter
from dataclasses import asdict
from datetime import UTC, date, datetime, timedelta
import hashlib
import json
from math import isfinite
from pathlib import Path
import re
from zoneinfo import ZoneInfo

import pyarrow as pa
import pyarrow.parquet as pq

from data.bt_daily_sync.config import as_of_for, session_bounds
from data.bt_daily_sync.manifest import (FILE_STATES, sha256_file, transport_clock_errors,
                                         verify_manifest)
from .inventory import config
from .market import Clock, Mode, utc
from .snapshots import FileStamp, coverage, reconcile_files


class Invalid(ValueError):
    """Short codes only. Never echo malformed payloads or individual records."""


def _require(ok, code):
    if not ok:
        raise Invalid(code)


def _id(value):
    return isinstance(value, str) and bool(value.strip()) and value == value.strip()


def _hash(value):
    return _id(value) and re.fullmatch(r"[0-9a-f]{64}", value) is not None


def _json_pairs(items):
    obj = dict(items)
    _require(len(obj) == len(items), "DUPLICATE_JSON_KEY")
    return obj


def _timestamp(t):
    if isinstance(t, str):
        t = datetime.fromisoformat(t)
    _require(isinstance(t, datetime) and t.utcoffset() == timedelta(0), "UTC_REQUIRED")
    return utc(t)


def _file(root, name):
    _require(_id(name) and "\\" not in name and not Path(name).is_absolute()
             and all(k not in ("", ".", "..") for k in name.split("/")), "UNSAFE_PATH")
    path = root
    for part in name.split("/"):
        path = path / part
        _require(not path.is_symlink(), "UNSAFE_PATH")
    _require(path.is_file(), "MISSING_FILE")
    return path


def _pinned(root, ref):
    path = _file(root, ref["file"])
    _require(_hash(ref["sha256"]) and sha256_file(path) == ref["sha256"], "PROOF_DIGEST")
    return path


def _read_json(path):
    return json.loads(path.read_bytes(), object_pairs_hook=_json_pairs)


def _manifest(path, report, source, *, received, release=None):
    doc = _read_json(path)
    _require(doc.get("scope") == "transport_only" and _id(doc["data_release"]),
             "MISSING_RELEASE_OR_SCOPE")
    day = doc["trade_date"]
    session = session_bounds(date.fromisoformat(day))
    _require(as_of_for(day) == doc["as_of"] and session, "TRANSPORT_CUTOFF")
    if release is not None:
        _require(doc["data_release"] == release, "RELEASE_MISMATCH")
    entries = doc["entries"]
    _require(isinstance(entries, list) and entries, "EMPTY_TRANSFER")
    _require(not transport_clock_errors(doc, session_close=session[1].isoformat()),
             "TRANSPORT_CLOCK")
    records, datasets = [], {}
    total_rows = 0
    for index, entry in enumerate(entries):
        filename, dataset = entry["file"], entry["dataset"]
        _require(_id(filename) and filename not in (".", "..") and Path(filename).name == filename
                 and "\\" not in filename and _id(dataset), "INVALID_FILE_KEY")
        _require(dataset not in datasets, "DUPLICATE_DATASET")
        if entry["status"] not in FILE_STATES:
            report["blockers"].append(f"{source}/{day}/{index}:NOT_DELIVERED")
            continue
        _require(type(entry["rows"]) is int and entry["rows"] >= 0 and entry["bytes"] > 0,
                 "BAD_COUNTS")
        version = entry.get("source_version", doc["data_release"])
        stamp = FileStamp(filename, version, entry["bytes"], entry["sha256"])
        datasets[dataset] = (filename, version, entry["rows"])
        records.append(stamp)
        total_rows += entry["rows"]
    _require(len(records) == len({r.path for r in records}), "DUPLICATE_FILE")
    counts = dict(files=len(records), rows=total_rows, bytes=sum(r.size for r in records))
    _require(records and all(type(doc["totals"][k]) is int and doc["totals"][k] == n
                             for k, n in counts.items()), "MANIFEST_TOTALS")
    if received:
        _require(not verify_manifest(doc, path.parent), "RECEIVED_BYTES_OR_DIGEST")
        local = {p.name for p in path.parent.glob("*.parquet")}
        _require(local == {r.path for r in records}, "UNLISTED_OR_MISSING_PARQUET")
        for name, _, rows in datasets.values():
            physical = _file(path.parent, name)
            with pq.ParquetFile(physical) as parquet:
                _require(parquet.metadata.num_rows == rows, "PARQUET_ROW_COUNT")
        report["received"].append(dict(trade_date=day, release=doc["data_release"], **counts,
                                       versions={k: v[1] for k, v in datasets.items()}))
    return day, records, datasets


def _versions(seen, declared):
    _require(isinstance(declared, dict), "PINS_REQUIRED")
    # Data catalog §27. Three real positions survive in the underlying
    # holdings but were dropped from this exact ZipLime managers revision.
    # Do not quarantine the byte-identical holdings or filings tables.
    excluded = "b384881e1f8d6fe9870f11468f9293fd71d0cb1c"
    _require(all(v.lower() != excluded for v in seen.get("managers", ())),
             "INCONSISTENT_13F_MANAGERS")
    for dataset, version in declared.items():
        _require(_id(dataset) and _id(version) and dataset in seen
                 and seen[dataset] == {version}, "SOURCE_PIN_MISMATCH")


def _transfers(root, plan, report):
    pins, seen, days = {}, {}, set()
    for dataset, source in plan["sources"].items():
        _require(_id(dataset) and _id(source["version"]) and _id(source["basis"])
                 and _id(source["schema_version"]) and _id(source["approval_id"])
                 and source["licence_scope"] in ("research", "execution")
                 and source["permitted"] is True, "PERMISSION")
        pins[dataset] = source["version"]
    for item in plan["transfers"]:
        refs = [_pinned(root, item[k]) for k in ("upstream", "warehouse", "received")]
        _require(len({(p.stat().st_dev, p.stat().st_ino) for p in refs}) == 3,
                 "SHARED_MANIFEST")
        inspected = [_manifest(path, report, source, received=source == "received",
                               release=plan["release"])
                     for path, source in zip(refs, ("upstream", "warehouse", "received"))]
        day = inspected[0][0]
        _require(day not in days and all(t[0] == day for t in inspected), "TRANSFER_DATE")
        days.add(day)
        diff = reconcile_files(*(x[1] for x in inspected))
        if diff:
            report["differences"][day] = {
                stage: {kind: [asdict(x) for x in files] for kind, files in details.items()}
                for stage, details in diff.items()}
            report["blockers"].append(f"{day}:FILE_RECONCILIATION")
        _require(all(x[2] == inspected[0][2] for x in inspected), "DATASET_MAPPING")
        for dataset, (_, version, _) in inspected[2][2].items():
            seen.setdefault(dataset, set()).add(version)
    _require(days and pins.keys() == seen.keys(), "SOURCE_CLOSURE")
    _versions(seen, pins)
    return seen


_HISTORY = ("market_available_at", "channel_at", "known_at", "permitted_at")
_FORWARD = ("first_seen_at", "ingested_at", "resolved_at", "checked_at", "processed_at")
_STATUS = ("prices", "listed", "actions", "filings")
_EXEC = ("tradable", "order_at", "terms_known_at", "vwap_source", "volume",
         "adv_usd", "sigma_daily", "spread_full", "new_short", "fee", "fee_source",
         "locate_id", "available", "expires_at", "recall")
_KEYS = ("decision_at", "sid", "universe_id", "release")


def _rows(path, columns, plan, at):
    # Read only named evidence fields. Do not project any returns or outcomes.
    with pq.ParquetFile(path) as f:
        names = f.schema_arrow.names
        _require(all(names.count(k) == 1 for k in columns), "PROJECTION_SCHEMA")
        for batch in f.iter_batches(batch_size=4096, columns=list(columns)):
            for row in batch.to_pylist():
                _require(_id(row["sid"]) and _timestamp(row["decision_at"]) == at
                         and row["universe_id"] == plan["universe_id"]
                         and row["release"] == plan["release"], "PANEL_KEY")
                yield row


def _quantity(x):
    return type(x) in (int, float) and isfinite(x) and x >= 0


def _execution(row, at, next_open, fee_limit):
    _require(type(row["tradable"]) is bool and _quantity(row["new_short"]), "EXECUTION_STATUS")
    if not row["tradable"]:
        _require(row["new_short"] == 0 and _id(row["exclusion"]), "EXCLUSION")
        return
    order = _timestamp(row["order_at"])
    _require(at <= order <= next_open, "LATE_ORDER")
    _require(_timestamp(row["terms_known_at"]) <= order, "FUTURE_TERMS")
    _require(row["vwap_source"] == "vwap" and _quantity(row["volume"]) and row["volume"] > 0,
             "EXECUTION_BASIS")
    _require(all(_quantity(row[k]) for k in ("adv_usd", "sigma_daily", "spread_full"))
             and row["adv_usd"] >= 1_000_000 and row["spread_full"] < 2, "COST_INPUTS")
    if row["new_short"]:
        _require(_id(row["locate_id"]) and row["recall"] is False
                 and _quantity(row["available"]) and row["available"] >= row["new_short"]
                 and row["fee_source"] == "broker" and _quantity(row["fee"])
                 and row["fee"] <= fee_limit and _timestamp(row["expires_at"]) > order, "BORROW")


def _week(root, spec, plan, mode, report, fee_limit):
    at = _timestamp(spec["decision_at"])
    local = at.astimezone(ZoneInfo("America/New_York"))
    _require(local.date() >= date(2018, 1, 2) and local.weekday() == 4
             and (local.hour, local.minute, local.second, local.microsecond) == (16, 0, 0, 0),
             "DECISION_SCHEDULE")
    day = local.date() + timedelta(days=1)
    while (session := session_bounds(day)) is None:
        day += timedelta(days=1)
    roster, panel = (_pinned(root, spec[k]) for k in ("members", "evidence"))
    _require(not roster.samefile(panel) and spec["members"]["sha256"] != spec["evidence"]["sha256"],
             "SHARED_MEMBERSHIP")
    members = [r["sid"] for r in _rows(roster, _KEYS, plan, at)]
    _require(members and len(members) == len(set(members)), "MEMBER_KEY")
    clocks = _HISTORY + (_FORWARD if mode is Mode.FORWARD else ())
    fields = _KEYS + clocks + _STATUS + _EXEC + ("prefix_hash", "full_hash", "exclusion")
    seen, checks, problems = set(), {k: [] for k in _STATUS}, Counter()
    tradable = shorts = 0
    for row in _rows(panel, fields, plan, at):
        sid = row["sid"]
        _require(sid not in seen, "DUPLICATE_DECISION_SID")
        seen.add(sid)
        for k in _STATUS:
            _require(type(row[k]) is bool, "INVALID_STATUS")
            if row[k]:
                checks[k].append(sid)
        try:
            _require(Clock(*(_timestamp(row[k]) for k in clocks)).visible_at(mode) <= at,
                     "FUTURE_FEATURE")
            _require(_hash(row["prefix_hash"]) and row["prefix_hash"] == row["full_hash"],
                     "PREFIX_MISMATCH")
            _execution(row, at, session[0], fee_limit)
            tradable += row["tradable"]
            shorts += int(row["new_short"] > 0)
        except Invalid as exc:
            problems[str(exc)] += 1
        except (TypeError, ValueError, OverflowError):
            problems["INVALID_CLOCK_OR_TYPE"] += 1
    _require(seen == set(members), "MEMBERSHIP_MISMATCH")
    counts = coverage(members, **checks)
    if not counts.passed:
        problems["COVERAGE"] += 1
    if not tradable:
        problems["NO_EXECUTABLE_NAMES"] += 1
    report["weeks"].append(dict(decision_at=at.isoformat(), **asdict(counts),
                                executable=tradable, verified_new_shorts=shorts,
                                issues=dict(problems)))
    report["blockers"].extend(f"{at.date()}:{code}" for code in sorted(problems))
    return local.date()


def scan(*, bundle=None, pin=None, transport=None, expected=None):
    report = dict(status="BLOCKED", authorizes_mining=False, received=[], differences={},
                  weeks=[], blockers=[])
    try:
        if transport is not None:
            _require(bundle is None and pin is None, "CHOOSE_ONE_MODE")
            root = Path(transport)
            _, _, data = _manifest(_file(root, "manifest.json"), report, "transport", received=True)
            _versions({k: {v[1]} for k, v in data.items()}, expected or {})
            report["blockers"].append("TRANSPORT_ONLY_NO_D43")
        else:
            _require(bundle is not None, "MISSING_D43_BUNDLE")
            root = Path(bundle)
            raw = _file(root, "intake.json").read_bytes()
            _require(_hash(pin) and hashlib.sha256(raw).hexdigest() == pin, "INDEPENDENT_PIN")
            report["manifest_sha256"] = pin
            plan = json.loads(raw, object_pairs_hook=_json_pairs)
            _require(all(_id(plan[k]) for k in ("release", "registry", "calendar", "evaluator",
                     "universe_id", "mapping", "book", "permissions", "diagnostics", "calibration",
                     "reviewer")), "D43_VERSION")
            _require(plan["scope"] == "p10a-evidence-v1", "D43_SCOPE")
            mode = Mode(plan["clock_mode"])
            _versions(_transfers(root, plan, report), expected or {})
            fee_limit = config()["costs.borrow_fee_annual_ban"]
            days = [_week(root, w, plan, mode, report, fee_limit) for w in plan["weeks"]]
            _require(days and all(y - x == timedelta(days=7) for x, y in zip(days, days[1:])),
                     "WEEKLY_SCHEDULE_GAP")
            report["release"] = plan["release"]
            report["min_foundation"] = min(min(w[k] for k in _STATUS[:3])/w["total"]
                                           for w in report["weeks"])
            report["min_filing_status"] = min(w["filings"]/w["total"] for w in report["weeks"])
            if not report["blockers"]:
                report["status"] = "EVIDENCE_CHECKED"
    except Invalid as exc:
        report["blockers"].append(str(exc))
    except (OSError, KeyError, TypeError, ValueError, AttributeError, OverflowError, pa.ArrowException):
        report["blockers"].append("INVALID_OR_INCOMPLETE_EVIDENCE")
    return report


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    paths = p.add_mutually_exclusive_group()
    paths.add_argument("--transport", type=Path)
    paths.add_argument("--bundle", type=Path)
    p.add_argument("--pin", help="independent SHA-256 for intake.json")
    p.add_argument("--expect", action="append", default=[], metavar="DATASET=VERSION")
    args = p.parse_args(argv)
    expected = {}
    for pair in args.expect:
        k, sep, v = pair.partition("=")
        if not sep or not _id(k) or not _id(v) or k in expected:
            p.error("expected one unique DATASET=VERSION per pin")
        expected[k] = v
    result = scan(bundle=args.bundle, pin=args.pin, transport=args.transport, expected=expected)
    print(json.dumps(result, indent=2, sort_keys=True, allow_nan=False))
    return 0 if result["status"] == "EVIDENCE_CHECKED" else 2


if __name__ == "__main__":
    raise SystemExit(main())
