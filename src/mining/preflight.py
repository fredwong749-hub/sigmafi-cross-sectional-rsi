"""Fail-closed acceptance runner. Never starts a search or reads market labels."""
from __future__ import annotations

import argparse
import csv
from decimal import Decimal
import hashlib
import json
import math
from pathlib import Path
import re
import sys
import unittest

from .calibration import season_risk
from .inventory import config

ROOT = Path(__file__).resolve().parents[2]
QUEUE = "configs/mining_queue.csv"
CASES = {f"{prefix}{i:02d}" for prefix, n in (("MP", 18), ("RD", 19), ("HC", 22))
         for i in range(1, n + 1)}
MODULES = ("market", "redundancy", "controls", "calibration")
# The artifacts themselves stay outside git. These are prerequisites, not a
# source of permission. Only a reviewer can provide the independent bundle pin.
RECEIPTS = {
    "P00-09": ("dsl", "seeds", "ledger", "evaluation", "isolation", "recovery"),
    "P10a": ("D43", "coverage", "prefix", "permissions", "execution", "borrow"),
    "P10b": ("estimates", "finra", "pins", "text_isolation"),
    "P11a": ("H3", "protocol", "validation", "family", "budget", "power_plan"),
    "P11b": ("null_replay", "power", "placebos", "pit_controls", "seed_replay"),
    "P06b": ("parameters", "config_consumers", "independent_review"),
    "P12": ("checklist", "limits", "stop_drill", "owner_decision"),
}


def queue(path: Path):
    with path.open(encoding="utf8", newline="") as f:
        rows = list(csv.DictReader(f))
    seen, stages = set(), set()
    for row in rows:
        stage = row["stage"]
        deps = set(row["after"].split()) - {"-"}
        if (not stage or stage in stages or not deps <= stages
                or not row["queue"].strip() or not row["acceptance"].strip()
                or row["priority"] not in ("P0", "P1", "P2") or not row["cases"].strip()):
            raise ValueError(f"bad or out-of-order stage {stage}")
        for name in row["cases"].split():
            if name in seen or name not in CASES:
                raise ValueError(f"unexpected or repeated case {name}")
            seen.add(name)
        stages.add(stage)
    if seen != CASES:
        raise ValueError(f"missing cases {sorted(CASES - seen)}")
    return rows


def run_cases(root: Path, rows: list[dict]) -> dict:
    cases = {}
    loader = unittest.TestLoader()
    for module in MODULES:
        suite = loader.discover(str(root / "tests"), pattern=f"test_{module}.py")
        for group in suite:
            for cls in group:
                for test in cls:
                    match = re.fullmatch(r"test_((?:MP|HC|RD)\d\d)_.+", test._testMethodName)
                    if not match:
                        continue
                    key = match[1]
                    if key in cases:
                        raise ValueError(f"duplicate implementation {key}")
                    cases[key] = test
    if loader.errors or cases.keys() != CASES:
        raise ValueError(f"case discovery mismatch {CASES ^ cases.keys()} {loader.errors}")
    results = {}
    for row in rows:
        names = row["cases"].split()
        result = unittest.TextTestRunner(stream=sys.stderr, verbosity=0).run(
            unittest.TestSuite(cases[n] for n in names))
        if (not result.wasSuccessful() or result.skipped or result.expectedFailures
                or result.testsRun != len(names)):
            raise ValueError(f"synthetic failure at {row['stage']}")
        results[row["stage"]] = names
    return results


def fingerprint(root: Path) -> str:
    files = [root / "pyproject.toml", root / QUEUE, root / "configs/evaluator.yaml",
             root / "configs/seed_registry.csv", root / "configs/dsl_examples.csv"]
    for folder in ("src", "tests"):
        files.extend((root / folder).rglob("*.py"))
    h = hashlib.sha256()
    for path in sorted(files):
        h.update(path.relative_to(root).as_posix().encode() + b"\0")
        h.update(hashlib.sha256(path.read_bytes()).digest())
    return h.hexdigest()


def _number(x):
    return type(x) in (int, float) and math.isfinite(x)


def _positive_int(x):
    return type(x) is int and x > 0


def _check_measures(bundle: dict) -> list[str]:
    errors = []
    data = bundle["P10a"]
    for name, limit in (("min_foundation", 1.), ("min_filing_status", .95)):
        val = data[name]
        if not _number(val) or not limit <= val <= 1:
            errors.append(name)
    cal, plan = bundle["P11b"], bundle["P11a"]
    cfg = config()
    rate = Decimal(str(cfg["placebo.max_screen_pass_rate"]))
    planned = cfg["placebo.random_expressions"]
    if planned != 1000 or rate != Decimal(".01"):
        errors.append("placebo protocol changed")
    for name, required in (("random", planned), ("osap", 114)):
        count, hits = cal[name]["evaluated"], cal[name]["hits"]
        if (type(count) is not int or count != required or type(hits) is not int
                or not 0 <= hits < rate * required):
            errors.append(name)
    if cal["full_policy"] is not True or cal["independent"] is not True:
        errors.append("no independent full-policy replay")
    if not _positive_int(plan["worlds"]) or not _positive_int(plan["claims"]):
        raise ValueError("missing approved sample plan")
    if any(not _number(plan[k]) or not 0 < plan[k] < 1 for k in
           ("risk_limit", "delta", "min_power")):
        raise ValueError("invalid approved bounds")
    if cal["worlds"] != plan["worlds"] or not _positive_int(cal["worlds"]):
        errors.append("different validation sample size")
    if (not _number(cal["power_lower"]) or
            not plan["min_power"] <= cal["power_lower"] <= 1):
        errors.append("insufficient power")
    if type(cal["unresolved"]) is not int or cal["unresolved"] != 0:
        errors.append("incomplete seasons")
    stats = season_risk(cal["worlds"], cal["false_seasons"], cal["unresolved"],
                        delta=plan["delta"], claims=plan["claims"])
    if not math.isfinite(stats.upper) or stats.upper > plan["risk_limit"]:
        errors.append("season risk upper bound")
    return errors


def _unique(pairs):
    result = {}
    for k, v in pairs:
        if k in result:
            raise ValueError(f"repeated field {k}")
        result[k] = v
    return result


def _digest(path: Path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def evidence(path: Path | None, pin: str | None, build: str) -> list[str]:
    if path is None:
        return [f"missing {stage}" for stage in RECEIPTS]
    raw = path.read_bytes()
    if not pin or hashlib.sha256(raw).hexdigest() != pin:
        return ["independent evidence digest missing or mismatched"]
    data = json.loads(raw, object_pairs_hook=_unique)
    if data["build"] != build:
        return ["stale build"]
    root = path.resolve().parent
    errors = []
    for stage, required in RECEIPTS.items():
        record = data[stage]
        if (record["status"] != "PASS" or not isinstance(record["reviewer"], str)
                or not record["reviewer"].strip() or record["release"] != data["release"]
                or not isinstance(data["release"], str) or not data["release"].strip()):
            errors.append(stage)
        for key in required:
            entry = record["proofs"][key]
            local = (root / entry["file"]).resolve()
            if (not local.is_relative_to(root) or local == path.resolve()
                    or not local.is_file() or local.stat().st_size == 0
                    or _digest(local) != entry["sha256"]):
                errors.append(f"{stage}/{key}")
    return errors + _check_measures(data)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--synthetic-only", action="store_true")
    parser.add_argument("--evidence", type=Path)
    parser.add_argument("--pin", help="independent reviewer's SHA-256 of the evidence file")
    args = parser.parse_args(argv)
    if args.synthetic_only and (args.evidence or args.pin):
        parser.error("do not combine synthetic-only and reviewed evidence")
    summary = {"status": "BLOCKED", "authorizes_mining": False}
    try:
        build = fingerprint(ROOT)
        summary.update(build=build, stages=run_cases(ROOT, queue(ROOT / QUEUE)))
        if build != fingerprint(ROOT):
            raise ValueError("source changed during preflight")
        if args.synthetic_only:
            summary["status"] = "SYNTHETIC_ONLY"
        else:
            errors = evidence(args.evidence, args.pin, build)
            if errors:
                summary["blockers"] = errors
            else:
                summary["status"] = "EVIDENCE_CHECKED"
    except (ValueError, TypeError, KeyError, OSError, AttributeError, OverflowError) as exc:
        summary["error"] = str(exc)
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 2 if summary["status"] == "BLOCKED" else 0


if __name__ == "__main__":
    sys.exit(main())
