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
FILE_STATES = ("ok", "cached")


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
    has_file = status in FILE_STATES and path.is_file()
    return {
        "dataset": dataset, "tier": tier, "category": category,
        "file": path.name, "rows": rows,
        "bytes": path.stat().st_size if has_file else 0,
        "sha256": sha256_file(path) if has_file else "",
        "status": status, "note": note,
    }


def build_manifest(trade_date: str, as_of: str, entries: list[dict],
                   data_release: str = "") -> dict:
    ok = [e for e in entries if e["status"] in FILE_STATES]
    return {
        "run_id": f"bt-sync-{trade_date}",
        "scope": "transport_only",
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


def transport_clock_errors(manifest: dict, *, session_close: str | None = None) -> list[str]:
    """Check clock metadata even on hops where the files are not mounted.

    Callers with a pinned calendar supply the expected roster clock. Legacy
    non-roster exports may omit read_as_of, but never override the daily pin.
    """
    if manifest.get("scope") != "transport_only":
        return ["not a daily transport"]
    if manifest.get("as_of_overrides", {}) != {}:
        return ["override in normal transport"]
    cutoff = manifest.get("as_of")
    membership = manifest.get("membership_at")
    if not cutoff or ("membership_at" in manifest and
                      (not membership or (session_close is not None and membership != session_close))):
        return ["invalid daily or membership clock"]
    entries = manifest.get("entries")
    if not isinstance(entries, list) or not entries:
        return ["missing entries"]
    for e in entries:
        if not isinstance(e, dict):
            return ["invalid entry"]
        roster = e.get("dataset") == "reference.universe:stocks"
        expected = membership if roster else cutoff
        # The legacy exporter recorded late-vintage reads only in the note.
        if (not expected or "as_of override:" in str(e.get("note", "")).lower()
                or e.get("read_as_of", expected) != expected):
            return ["unexpected transport clock"]
    return []


def verify_manifest(manifest: dict, base_dir: Path) -> list[str]:
    """Verify every referenced file. This is never a PIT authorization."""
    problems = []
    entries = manifest.get("entries")
    if not isinstance(entries, list) or not entries:
        return ["missing entries"]
    if manifest.get("scope") == "transport_only":
        errors = transport_clock_errors(manifest)
        if errors:
            return errors
    paths, products = set(), set()
    files = nbytes = rows = 0
    for e in entries:
        name = e.get("file")
        if not isinstance(name, str) or Path(name).name != name or name in {"", ".", ".."}:
            problems.append("invalid filename")
            continue
        if name in paths or not e.get("dataset") or e["dataset"] in products:
            problems.append(f"duplicate file or missing/duplicate dataset: {name}")
        paths.add(name)
        products.add(e.get("dataset"))
        if e.get("status") not in FILE_STATES:
            if e.get("status") not in ("error", "no-new-data", "skipped:no-reader"):
                problems.append(f"unknown status: {name}")
            continue
        if any(type(e.get(k)) is not int or e[k] < 0 for k in ("rows", "bytes")):
            problems.append(f"invalid counts: {name}")
            continue
        files += 1
        nbytes += e["bytes"]
        rows += e["rows"]
        p = base_dir / name
        if p.is_symlink() or not p.is_file():
            problems.append(f"missing or unsafe {name}")
        elif not e["bytes"] or p.stat().st_size != e["bytes"]:
            problems.append(f"size mismatch {name}")
        elif sha256_file(p) != e.get("sha256"):
            problems.append(f"sha256 mismatch {name}")
    totals = manifest.get("totals", {})
    for key, actual in (("files", files), ("bytes", nbytes), ("rows", rows)):
        if totals.get(key) != actual:
            problems.append(f"totals.{key} mismatch")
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
