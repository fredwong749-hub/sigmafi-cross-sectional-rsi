#!/usr/bin/env python3
"""bt-side DIRECT upload to Dropbox — skeleton, activates once a Dropbox
credential is provisioned on bt.

Why this route exists: bt has direct internet access. Uploading from bt to
Dropbox bypasses the Hong Kong jump chain (proxy-alihk -> flabproxy)
entirely, so the shared HK bandwidth that colleagues need is never touched,
and bulk transfers run at bt's own uplink speed. Until the credential
exists, the local relay route (``local_orchestrator.py``) is the working
version; this module is written and dry-run tested but NOT yet usable.

Tool choice — rclone over a hand-rolled Dropbox API client:

* rclone's Dropbox backend handles OAuth refresh-token rotation, chunked
  upload sessions (150 MB chunks, resumable), retries and ``--bwlimit``
  natively. A hand-rolled client would have to re-implement all of that
  against the Dropbox API and would still need the same refresh token.
* One config surface: a single rclone remote named ``dropbox``.

Credentials — environment only, never written to disk by this script:

* ``BT_SYNC_RCLONE_REMOTE``   rclone remote name (default ``dropbox``)
* ``RCLONE_CONFIG_DROPBOX_TYPE=dropbox`` plus
  ``RCLONE_CONFIG_DROPBOX_TOKEN=<oauth json>`` — or a pre-provisioned
  rclone config file at ``$RCLONE_CONFIG`` created by an admin with
  ``rclone authorize dropbox`` on a machine with a browser.
* ``BT_SYNC_BWLIMIT``         rclone --bwlimit value (default ``5M`` —
  conservative even on bt's own link; raise after联调 measures headroom)

Landing zone: files land flat under ``/SigmaFi-Data/_bt-incoming/<date>/``
(manifest included). Classification into the taxonomy
(``<category>/sigmafi-bt/<dataset>/<YYYY>/``) is then a server-side move
driven by the manifest — no bytes cross the network again. That classify
step is part of the联调 checklist in README.md; the local relay route
already classifies at upload time.

Usage (on bt)::

    python upload_direct.py --date 2026-12-23 [--dry-run] [--bwlimit 10M]
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from config import DROPBOX_BASE, REMOTE_OUT_ROOT


def build_command(date_dir: Path, bwlimit: str, remote: str) -> list[str]:
    """rclone copy (not sync: never delete remote files from this job)."""
    dest = f"{remote}:{DROPBOX_BASE}/_bt-incoming/{date_dir.name}"
    return [
        "rclone", "copy", str(date_dir), dest,
        "--bwlimit", bwlimit,
        "--transfers", "2", "--checkers", "4",
        "--retries", "3", "--retries-sleep", "30s",
        "--stats", "60s", "--stats-one-line",
        "--log-level", "NOTICE",
    ]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--date", required=True)
    ap.add_argument("--out-root", default=REMOTE_OUT_ROOT)
    ap.add_argument("--bwlimit", default=os.environ.get("BT_SYNC_BWLIMIT", "5M"))
    ap.add_argument("--remote", default=os.environ.get("BT_SYNC_RCLONE_REMOTE", "dropbox"))
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)

    date_dir = Path(args.out_root) / args.date
    if not (date_dir / "manifest.json").exists():
        print(f"no manifest in {date_dir}; run bt_export first", file=sys.stderr)
        return 2
    cmd = build_command(date_dir, args.bwlimit, args.remote)
    if args.dry_run:
        print(json.dumps({"cmd": cmd, "note": "credential not checked in dry-run"},
                         ensure_ascii=False))
        return 0
    if not (os.environ.get("RCLONE_CONFIG_DROPBOX_TOKEN")
            or os.environ.get("RCLONE_CONFIG")):
        print("no Dropbox credential in environment "
              "(RCLONE_CONFIG_DROPBOX_TOKEN or RCLONE_CONFIG); "
              "direct route not provisioned yet", file=sys.stderr)
        return 3
    return subprocess.run(cmd).returncode


if __name__ == "__main__":
    raise SystemExit(main())
