"""bt -> Dropbox daily sync for the SigmaFi cross-sectional RSI system.

Two halves:

* ``bt_export`` runs **on bt** inside the ``sigmafi-ai`` container (via
  ``access/bin/sf``). It reads the platform data lake through ``sigmafi_sdk``
  readers with an explicit ``as_of`` and writes one trading day of new/changed
  data plus a sha256 manifest to ``/scratch/out/bt-sync/<date>/``.
* ``local_orchestrator`` runs **locally** (cron entry ``run_daily.sh``). It
  checks bt connectivity, triggers the remote export, pulls the result back
  (rate-limited route) and uploads it to Dropbox ``/SigmaFi-Data`` with the
  ``/opt/hatch/bin/dropbox`` CLI, verifying the manifest before marking a
  file as synced. Idempotent: re-running the same day uploads nothing twice.

``upload_direct`` is the bt-side direct-to-Dropbox route (rclone skeleton),
used once a Dropbox credential is provisioned on bt; it bypasses the Hong
Kong jump chain entirely. Until then the local relay route is the working
version.

Status: bt is not yet connected from this VM (waiting for the admin to add
the Muse SSH key to the three jump hops). Everything here is written
against the documented interfaces (``access/AGENTS.md``, ``access/DATA.md``,
platform handbook snapshot) and is dry-run tested locally; the remote
readers need a first live联调 pass once bt is reachable. Nothing in this
package has been run against the real platform yet.
"""
