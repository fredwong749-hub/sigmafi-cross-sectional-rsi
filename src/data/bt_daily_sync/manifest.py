"""Manifest + sync-state helpers shared by the bt exporter and the local
orchestrator. Stdlib only, so it runs identically inside the container and
on this VM.

Manifest (one per trade date, written by bt, verified locally)::

    {run_id, trade_date, as_of, data_release, generated_at, generator,
     entries: [{dataset, tier, category, file, rows, bytes, sha256,
                status, note}],
     totals: {files, bytes, rows}}

Local state (``warehouse/.bt-sync-state.json``)::

    {uploaded: {dropbox_path: {sha256, bytes, uploaded_at}},
     cumulative_bytes: int,
     runs: [{trade_date, finished_at, status, files, bytes}]}
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

CHUNK = 1 << 20


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(CHUNK), b""):
            h.update(chunk)
    return h.hexdigest()


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def build_entry(dataset: str, tier: str, category: str, path: Path,
                rows: int | None, status: str = "ok", note: str = "") -> dict:
    return {
        "dataset": dataset, "tier": tier, "category": category,
        "file": path.name, "rows": rows,
        "bytes": path.stat().st_size if path.exists() else 0,
        "sha256": sha256_file(path) if path.exists() else "",
        "status": status, "note": note,
    }


def build_manifest(trade_date: str, as_of: str, entries: list[dict],
                   data_release: str = "") -> dict:
    ok = [e for e in entries if e["status"] == "ok"]
    return {
        "run_id": f"bt-sync-{trade_date}",
        "trade_date": trade_date,
        "as_of": as_of,
        "data_release": data_release,
        "generated_at": now_iso(),
        "generator": "bt_daily_sync.bt_export",
        "entries": entries,
        "totals": {
            "files": len(ok),
            "bytes": sum(e["bytes"] for e in ok),
            "rows": sum(e["rows"] or 0 for e in ok),
        },
    }


def verify_manifest(manifest: dict, base_dir: Path) -> list[str]:
    """Return a list of problems (empty = verified) for files in base_dir."""
    problems = []
    for e in manifest.get("entries", []):
        if e["status"] != "ok":
            continue
        p = base_dir / e["file"]
        if not p.exists():
            problems.append(f"missing {e['file']}")
        elif p.stat().st_size != e["bytes"]:
            problems.append(f"size mismatch {e['file']}")
        elif sha256_file(p) != e["sha256"]:
            problems.append(f"sha256 mismatch {e['file']}")
    totals = manifest.get("totals", {})
    ok_bytes = sum(e["bytes"] for e in manifest.get("entries", [])
                   if e["status"] == "ok")
    if totals.get("bytes") not in (None, ok_bytes):
        problems.append("totals.bytes mismatch")
    return problems


# ---------------------------------------------------------------------------
# Local sync state / space accounting
# ---------------------------------------------------------------------------

def load_state(path: Path) -> dict:
    if path.exists():
        return json.loads(path.read_text())
    return {"uploaded": {}, "cumulative_bytes": 0, "runs": []}


def save_state(path: Path, state: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(state, indent=1, ensure_ascii=False))
    tmp.replace(path)


def already_uploaded(state: dict, dropbox_path: str, sha256: str) -> bool:
    rec = state.get("uploaded", {}).get(dropbox_path)
    return bool(rec and rec.get("sha256") == sha256)


def record_upload(state: dict, dropbox_path: str, sha256: str, nbytes: int) -> None:
    prev = state.get("uploaded", {}).get(dropbox_path)
    state.setdefault("uploaded", {})[dropbox_path] = {
        "sha256": sha256, "bytes": nbytes, "uploaded_at": now_iso(),
    }
    if not prev or prev.get("sha256") != sha256:
        state["cumulative_bytes"] = state.get("cumulative_bytes", 0) + nbytes


def space_status(state: dict, quota_bytes: int | None) -> dict:
    """Space accounting for the Dropbox backup.

    The Dropbox connector exposes no quota API, so the quota is supplied by
    the user (env ``DROPBOX_QUOTA_BYTES``) and usage is our own cumulative
    upload ledger. Warning threshold: 80% (FongFong's instruction: remind
    him before space runs out).
    """
    used = state.get("cumulative_bytes", 0)
    out = {"cumulative_bytes": used, "quota_bytes": quota_bytes,
           "warn": False, "level": "ok"}
    if quota_bytes:
        frac = used / quota_bytes
        out["fraction"] = round(frac, 4)
        if frac >= 0.95:
            out.update(warn=True, level="critical")
        elif frac >= 0.80:
            out.update(warn=True, level="warn")
    return out
