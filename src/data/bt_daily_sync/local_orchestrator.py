#!/usr/bin/env python3
"""Local orchestrator for the bt -> Dropbox daily sync (relay route).

Cron entry point is ``run_daily.sh``; this module does the work:

1. check bt connectivity through ``access/bin/sf``;
2. push the exporter package to the container and trigger the export for
   one trading day in the background (long-task pattern from
   ``access/AGENTS.md``: setsid/nohup + PID/log, poll for the manifest);
3. pull manifest + files back with ``bin/sf get`` (the relay route crosses
   the Hong Kong jump chain, so pulls are sequential and the payload is
   aggregates + daily slices only — see README for the bandwidth rules);
4. verify sha256 against the manifest;
5. upload to Dropbox ``/SigmaFi-Data/<category>/sigmafi-bt/<dataset>/<YYYY>/``
   with the dropbox CLI, skipping anything already uploaded with the same
   sha256 (idempotent — re-running a day is a no-op);
6. append a JSONL sync log + update the state file with cumulative bytes
   and the 80% space warning.

Output contract for cron logs: human lines prefixed ``[BT-SYNC][LEVEL]``
and exactly one final machine line ``BT_SYNC_RESULT {json}``.

Exit codes: 0 = day fully synced (or nothing to do), 1 = run failed or
partial, 2 = bad arguments. bt exit code 75 (session limit) is retried
after 60 s per access/AGENTS.md, never in a tight loop.

bt is not yet connected from this VM (admin key pending): step 1 will fail
cleanly with an ERROR line until then. ``--dry-run`` needs no bt at all.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from datetime import date
from uuid import uuid4
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from config import (ALL_DATASETS, BY_DATASET, LOCAL_LOG, LOCAL_STAGING,
                    LOCAL_STATE, REMOTE_JOBS_DIR, DatasetSpec,
                    dropbox_path_for, export_order, manifest_dropbox_path,
                    as_of_for, is_trading_day, previous_trading_day, session_bounds)
from manifest import (FILE_STATES, already_uploaded, load_state, now_iso, record_upload,
                      save_state, sha256_file, space_status, transport_clock_errors, verify_manifest)

PKG_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = PKG_DIR.parents[3]           # .../sigmafi-cross-sectional
SF = PROJECT_ROOT / "access" / "bin" / "sf"
DBX = "/opt/hatch/bin/dropbox"
REMOTE_OUT = "out/bt-sync"                  # relative to /scratch


def log(level: str, msg: str) -> None:
    print(f"[BT-SYNC][{level}] {msg}", flush=True)


# ---------------------------------------------------------------------------
# subprocess plumbing (retry + bt session-limit handling)
# ---------------------------------------------------------------------------

def run_cmd(cmd: list[str], retries: int = 3, backoff: float = 20.0,
            timeout: int = 1800) -> subprocess.CompletedProcess:
    last = None
    for attempt in range(1, retries + 1):
        last = subprocess.run(cmd, capture_output=True, text=True,
                              timeout=timeout)
        if last.returncode == 0:
            return last
        if last.returncode == 75:  # bt container session limit (AGENTS.md)
            log("WARN", f"bt busy (exit 75), waiting 60s (attempt {attempt})")
            time.sleep(60)
            continue
        if attempt < retries:
            log("WARN", f"cmd failed rc={last.returncode} (attempt {attempt}): "
                        f"{' '.join(cmd[:3])} …; retry in {backoff:.0f}s")
            time.sleep(backoff)
    return last


def sf(remote_cmd: str, **kw) -> subprocess.CompletedProcess:
    return run_cmd([str(SF), remote_cmd], **kw)


# ---------------------------------------------------------------------------
# Pure planning helpers (unit-tested)
# ---------------------------------------------------------------------------

def build_upload_plan(manifest: dict, staging_dir: Path) -> list[dict]:
    """manifest entries -> [{local, dropbox_path, sha256, bytes, dataset}]"""
    plan = []
    for e in manifest.get("entries", []):
        if e["status"] not in FILE_STATES:
            continue
        spec = BY_DATASET.get(e["dataset"])
        if spec is not None:
            dpath = dropbox_path_for(spec, manifest["trade_date"], e["file"])
        else:  # dataset added on bt before config knew it: keep its category
            dpath = (f"/SigmaFi-Data/{e['category']}/sigmafi-bt/"
                     f"{e['dataset']}/{manifest['trade_date'][:4]}/{e['file']}")
        plan.append({"local": str(staging_dir / e["file"]),
                     "dropbox_path": dpath, "sha256": e["sha256"],
                     "bytes": e["bytes"], "dataset": e["dataset"]})
    return plan


def decide_uploads(state: dict, plan: list[dict]) -> tuple[list[dict], list[dict]]:
    todo, skip = [], []
    for item in plan:
        (skip if already_uploaded(state, item["dropbox_path"], item["sha256"])
         else todo).append(item)
    return todo, skip


def dry_run_plan(trade_date: str) -> dict:
    return {
        "trade_date": trade_date,
        "steps": ["check bt via access/bin/sf", "push exporter package",
                  "trigger remote bt_export (background, poll manifest)",
                  "pull manifest + files via bin/sf get",
                  "verify sha256", "upload new/changed to Dropbox",
                  "update state + sync log"],
        "datasets": [
            {"dataset": s.dataset, "tier": s.tier, "priority": s.priority,
             "category": s.category,
             "dropbox_dir": dropbox_path_for(s, trade_date, "").rsplit("/", 1)[0]}
            for s in export_order(ALL_DATASETS)
        ],
        "manifest_dropbox_path": manifest_dropbox_path(trade_date),
    }


# ---------------------------------------------------------------------------
# Run steps
# ---------------------------------------------------------------------------

def check_bt() -> bool:
    r = sf("hostname; ls /data >/dev/null && echo DATA_OK", retries=2)
    ok = r.returncode == 0 and "DATA_OK" in r.stdout
    log("INFO" if ok else "ERROR",
        f"bt connectivity: {'ok' if ok else 'FAILED rc=' + str(r.returncode)}")
    return ok


def push_package() -> bool:
    for py in sorted(PKG_DIR.glob("*.py")):
        r = run_cmd([str(SF), "put", str(py), f"{REMOTE_JOBS_DIR}/{py.name}"],
                    retries=2)
        if r.returncode != 0:
            log("ERROR", f"push {py.name} failed")
            return False
    return True


def trigger_export(trade_date: str, poll_timeout: int = 3600, *,
                   request_id: str | None = None) -> bool:
    request_id = request_id or uuid4().hex
    if (not request_id.isalnum() or date.fromisoformat(trade_date).isoformat() != trade_date
            or not is_trading_day(date.fromisoformat(trade_date))):
        raise ValueError("invalid export request")
    logfile = f"{REMOTE_OUT}/export-{trade_date}.log"
    cmd = (f"mkdir -p {REMOTE_OUT} && setsid nohup python "
           f"{REMOTE_JOBS_DIR}/bt_export.py --date {trade_date} --request-id {request_id} "
           f"> {logfile} 2>&1 < /dev/null & echo TRIGGERED")
    r = sf(cmd, retries=2)
    if r.returncode != 0 or "TRIGGERED" not in r.stdout:
        log("ERROR", f"export trigger failed rc={r.returncode}")
        return False
    deadline = time.time() + poll_timeout
    while time.time() < deadline:
        time.sleep(30)
        # A prior manifest may already exist for this date. Only our fresh
        # request ID, rechecked after transfer, can complete this invocation.
        r = sf(f"grep -Fq {request_id} {REMOTE_OUT}/{trade_date}/manifest.json "
               "&& echo DONE", retries=1)
        if r.returncode == 0 and "DONE" in r.stdout.splitlines():
            log("INFO", f"remote export finished for {trade_date}")
            return True
    log("ERROR", f"remote export timed out after {poll_timeout}s; see {logfile}")
    return False


def pull(trade_date: str, staging: Path, *, request_id: str | None = None) -> dict | None:
    staging.mkdir(parents=True, exist_ok=True)
    r = run_cmd([str(SF), "get", f"{REMOTE_OUT}/{trade_date}/manifest.json",
                 str(staging / "manifest.json")], retries=3)
    if r.returncode != 0:
        log("ERROR", "pull manifest failed")
        return None
    manifest = json.loads((staging / "manifest.json").read_text())
    session = session_bounds(date.fromisoformat(trade_date))
    if (not session or transport_clock_errors(manifest, session_close=session[1].isoformat())
            or manifest.get("trade_date") != trade_date
            or manifest.get("as_of") != as_of_for(trade_date)
            or (request_id is not None and manifest.get("request_id") != request_id)):
        log("ERROR", "stale export request")
        return None
    for e in manifest["entries"]:
        if e["status"] not in FILE_STATES:
            continue
        local = staging / e["file"]
        if local.name != e["file"] or e["file"] in ("", ".", "..") or local.is_symlink():
            raise ValueError("invalid manifest file")
        if (local.is_file() and local.stat().st_size == e["bytes"]
                and sha256_file(local) == e["sha256"]):
            continue
        r = run_cmd([str(SF), "get", f"{REMOTE_OUT}/{trade_date}/{e['file']}",
                     str(local)], retries=3)
        if r.returncode != 0:
            log("ERROR", f"pull {e['file']} failed")
            return None
    return manifest


def upload_file(local: Path, dropbox_path: str) -> bool:
    r = subprocess.run([DBX, "create-file", "--path", dropbox_path,
                        "--input", str(local)], capture_output=True, text=True)
    if r.returncode != 0:
        log("ERROR", f"upload {dropbox_path}: {(r.stdout + r.stderr)[-300:]}")
    return r.returncode == 0


def append_log(record: dict) -> None:
    p = PROJECT_ROOT / LOCAL_LOG
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "a") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")


# ---------------------------------------------------------------------------

def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--date", help="trade date YYYY-MM-DD (default: previous trading day)")
    ap.add_argument("--dry-run", action="store_true",
                    help="print the plan only; touches neither bt nor Dropbox")
    ap.add_argument("--poll-timeout", type=int, default=3600)
    args = ap.parse_args(argv)

    trade_date = args.date or previous_trading_day().isoformat()

    if args.dry_run:
        print(json.dumps(dry_run_plan(trade_date), indent=1, ensure_ascii=False))
        print('BT_SYNC_RESULT {"status": "dry-run"}')
        return 0

    session = date.fromisoformat(trade_date)
    if session.isoformat() != trade_date or not is_trading_day(session):
        ap.error("not a trading session")
    request_id = uuid4().hex
    result = {"trade_date": trade_date, "started_at": now_iso(),
              "request_id": request_id, "scope": "transport_only",
              "status": "failed", "uploaded": 0, "skipped": 0, "bytes": 0}
    state_path = PROJECT_ROOT / LOCAL_STATE
    state = load_state(state_path)
    staging = PROJECT_ROOT / LOCAL_STAGING / trade_date

    try:
        if not check_bt():
            raise RuntimeError("bt unreachable (key not yet added? see README)")
        if not push_package():
            raise RuntimeError("package push failed")
        if not trigger_export(trade_date, args.poll_timeout, request_id=request_id):
            raise RuntimeError("remote export failed")
        manifest = pull(trade_date, staging, request_id=request_id)
        if manifest is None:
            raise RuntimeError("pull failed")
        problems = verify_manifest(manifest, staging)
        if problems:
            raise RuntimeError(f"manifest verify failed: {problems}")

        if (manifest.get("scope") != "transport_only" or not manifest.get("symbol_count")
                or manifest.get("request_id") != request_id):
            raise RuntimeError("missing transport identity")
        entries = {e["dataset"]: e for e in manifest["entries"]}
        expected = {s.dataset for s in ALL_DATASETS}
        if set(entries) != expected:
            raise RuntimeError("missing or unexpected transport products")
        unavailable = []
        for spec in ALL_DATASETS:
            e = entries[spec.dataset]
            if e["file"] != f"{spec.slug}__{trade_date}.parquet":
                raise RuntimeError("wrong transport file identity")
            if (e["status"] in ("error", "skipped:no-reader") or
                    (e["status"] == "no-new-data" and spec.dataset in
                     {"equity.bars_1d:panel", "reference.universe:stocks",
                      "reference.security_master", "equity.market_bars_1d:official"})):
                unavailable.append(spec.dataset)
        result["unavailable"] = unavailable
        result["release_pinned"] = bool(manifest.get("data_release", "").strip())
        plan = build_upload_plan(manifest, staging)
        todo, skip = decide_uploads(state, plan)
        result["skipped"] = len(skip)
        log("INFO", f"{len(todo)} to upload, {len(skip)} already synced")
        failed = 0
        for item in todo:
            if upload_file(Path(item["local"]), item["dropbox_path"]):
                record_upload(state, item["dropbox_path"], item["sha256"],
                              item["bytes"])
                result["uploaded"] += 1
                result["bytes"] += item["bytes"]
                save_state(state_path, state)  # crash-safe progress
            else:
                failed += 1
        mpath = manifest_dropbox_path(trade_date)
        msha = sha256_file(staging / "manifest.json")
        if failed == 0 and not already_uploaded(state, mpath, msha):
            if upload_file(staging / "manifest.json", mpath):
                record_upload(state, mpath, msha,
                              (staging / "manifest.json").stat().st_size)
                save_state(state_path, state)
            else:
                failed += 1
        result["status"] = ("partial" if failed or unavailable
                            or not result["release_pinned"] else "ok")
        if failed:
            log("ERROR", f"{failed} uploads failed")
    except Exception as exc:
        log("ERROR", str(exc))
        result["status"] = "failed"
        result["error"] = str(exc)
    finally:
        quota = os.environ.get("DROPBOX_QUOTA_BYTES")
        space = space_status(state, int(quota) if quota else None)
        result["space"] = space
        if space["warn"]:
            log("WARN", f"Dropbox space {space['level']}: "
                        f"{space['cumulative_bytes']} bytes cumulative "
                        f"({space.get('fraction')} of quota) — remind FongFong")
        result["finished_at"] = now_iso()
        state.setdefault("runs", []).append(
            {k: result[k] for k in ("trade_date", "finished_at", "status",
                                    "uploaded", "bytes")})
        save_state(state_path, state)
        append_log(result)
        print(f"BT_SYNC_RESULT {json.dumps(result, ensure_ascii=False)}")
    return 0 if result["status"] == "ok" else 1


if __name__ == "__main__":
    raise SystemExit(main())
