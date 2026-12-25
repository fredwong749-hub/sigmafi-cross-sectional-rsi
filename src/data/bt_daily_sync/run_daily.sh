#!/bin/bash
# bt -> Dropbox daily sync: cron entry point.
#
# Suggested crontab (register only after bt is connected and one manual run
# has passed联调 — see README):
#   30 6 * * 2-6  /home/hatch/workspace/sigmafi-cross-sectional/repo/src/data/bt_daily_sync/run_daily.sh
# (06:30 UTC Tue-Sat = after the US close + T+1 landing for Mon-Fri sessions;
#  the orchestrator itself resolves the previous trading day.)
#
# Optional env: DROPBOX_QUOTA_BYTES=<bytes> enables the 80% space warning.
set -u
PKG_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_ROOT="$(cd "$PKG_DIR/../../../.." && pwd)"
LOG_DIR="$PROJECT_ROOT/warehouse/bt-sync-cron"
mkdir -p "$LOG_DIR"

# never overlap with a previous still-running sync
exec 9>"$LOG_DIR/.lock"
if ! flock -n 9; then
  echo "[BT-SYNC][WARN] previous run still active, skipping" >&2
  exit 0
fi

cd "$PROJECT_ROOT/repo" || exit 2
PY="$PROJECT_ROOT/repo/.venv/bin/python"
[ -x "$PY" ] || PY="$(command -v python3)"
PYTHONPATH="$PKG_DIR" "$PY" "$PKG_DIR/local_orchestrator.py" "$@" \
  >> "$LOG_DIR/cron.log" 2>&1
rc=$?
tail -1 "$LOG_DIR/cron.log"
exit $rc
