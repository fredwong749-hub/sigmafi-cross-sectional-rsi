"""Tests for M7/M8 using disposable files and fake transport only."""
import json
from pathlib import Path
import sys
from types import SimpleNamespace
from unittest.mock import Mock

import pandas as pd
import pytest

PKG = Path(__file__).resolve().parents[1] / "src" / "data" / "bt_daily_sync"
sys.path.insert(0, str(PKG))

import bt_export
import config
import local_orchestrator as orch
import manifest as mf


DAY = "2026-12-24"
AS_OF = config.as_of_for(DAY)
PANEL = config.BY_DATASET["equity.bars_1d:panel"]


def test_roster_date_and_closed_day(monkeypatch, tmp_path):
    ref = Mock(return_value=pd.DataFrame({"symbol": ["A", "B"]}))
    sdk = SimpleNamespace(reference=SimpleNamespace(universe=ref))
    monkeypatch.setitem(sys.modules, "sigmafi_sdk", sdk)
    monkeypatch.setenv("SIGMAFI_DATA_RELEASE", "v1")
    monkeypatch.setitem(sys.modules, "sigmafi_sdk.reference", sdk.reference)
    universe = config.BY_DATASET["reference.universe:stocks"]
    assert bt_export.run_one_day(DAY, [universe], tmp_path, False) == 0
    assert all(c.kwargs["as_of"] == "2026-12-24T18:00:00+00:00" for c in ref.call_args_list)
    manifest = json.loads((tmp_path / DAY / "manifest.json").read_text())
    assert manifest["scope"] == "transport_only"
    assert manifest["symbol_count"] == 2 and manifest["as_of"] == AS_OF
    with pytest.raises(ValueError):
        bt_export.run_one_day("2026-12-25", [universe], tmp_path, False)


def test_backfill_skips_closed_day(monkeypatch):
    export = Mock(return_value=0)
    monkeypatch.setattr(bt_export, "run_one_day", export)
    assert bt_export.main(["--backfill-start", DAY, "--backfill-end", "2026-12-28"]) == 0
    assert [c.args[0] for c in export.call_args_list] == [DAY, "2026-12-28"]


@pytest.mark.parametrize("roster", [None, [], [None], ["  "]])
def test_no_fallback_to_entire_market(monkeypatch, tmp_path, roster):
    fake = Mock(side_effect=RuntimeError("unavailable")) if roster is None else Mock(
        return_value=pd.DataFrame({"symbol": roster}))
    sdk = SimpleNamespace(reference=SimpleNamespace(universe=fake))
    monkeypatch.setitem(sys.modules, "sigmafi_sdk", sdk)
    read = Mock()
    monkeypatch.setattr(bt_export, "resolve_reader", read)
    assert bt_export.run_one_day(DAY, [PANEL], tmp_path, False) == 1
    assert not read.called
    assert not (tmp_path / DAY / "manifest.json").exists()


def test_cache_bound_to_scope_release_roster_bytes_and_asof(monkeypatch, tmp_path):
    monkeypatch.setenv("SIGMAFI_DATA_RELEASE", "v1")
    monkeypatch.setenv("SIGMAFI_ACCESS_VERSION", "research-v1")
    reader = Mock(return_value=pd.DataFrame({"close": [1.0]}))
    monkeypatch.setattr(bt_export, "resolve_reader", lambda spec: reader)

    def run(as_of=AS_OF, symbols=("A",)):
        return bt_export.export_dataset(PANEL, DAY, as_of, tmp_path, list(symbols), False)

    entry = run()
    (tmp_path / "manifest.json").write_text(json.dumps(mf.build_manifest(DAY, AS_OF, [entry], "v1")))
    assert run()["status"] == "cached"
    assert reader.call_count == 1
    assert run(symbols=("B",))["status"] == "ok"
    assert run("2026-12-25T14:00:00+00:00")["status"] == "ok"
    monkeypatch.setenv("SIGMAFI_DATA_RELEASE", "v2")
    assert run()["status"] == "ok"
    monkeypatch.setenv("SIGMAFI_DATA_RELEASE", "v1")
    monkeypatch.setenv("SIGMAFI_ACCESS_VERSION", "research-v2")
    assert run()["status"] == "ok"
    monkeypatch.delenv("SIGMAFI_ACCESS_VERSION")
    assert run()["status"] == "ok"
    monkeypatch.setenv("SIGMAFI_ACCESS_VERSION", "research-v1")
    (tmp_path / entry["file"]).write_bytes(b"X" * entry["bytes"])
    assert run()["status"] == "ok"


def _cached(staging, request_id):
    staging.mkdir(exist_ok=True, parents=True)
    data = staging / f"{PANEL.slug}__{DAY}.parquet"
    data.write_bytes(b"good")
    entry = mf.build_entry(PANEL.dataset, PANEL.tier, PANEL.category, data, 2, "cached")
    m = mf.build_manifest(DAY, AS_OF, [entry], "release")
    m.update(request_id=request_id, symbol_count=2)
    (staging / "manifest.json").write_text(json.dumps(m))
    return m, data


def test_cached_files_reverified_even_at_equal_length(tmp_path, monkeypatch):
    m, data = _cached(tmp_path, "attempt1")
    assert m["totals"] == dict(files=1, rows=2, bytes=4)
    data.write_bytes(b"junk")
    assert any("sha256" in e for e in mf.verify_manifest(m, tmp_path))
    cmd = Mock(return_value=SimpleNamespace(returncode=0))
    monkeypatch.setattr(orch, "run_cmd", cmd)
    assert orch.pull(DAY, tmp_path, request_id="attempt2") is None
    assert cmd.call_count == 1
    cmd.reset_mock()
    assert orch.pull(DAY, tmp_path, request_id="attempt1") == m
    assert cmd.call_count == 2
    assert mf.verify_manifest(m, tmp_path)  # mock get deliberately left the wrong data


@pytest.mark.parametrize("outcomes,expected_calls", [([False], 1), ([True, False], 2)])
def test_no_success_without_payload_and_manifest(monkeypatch, tmp_path, outcomes, expected_calls):
    monkeypatch.setattr(orch, "PROJECT_ROOT", tmp_path)
    monkeypatch.setattr(orch, "ALL_DATASETS", [PANEL])
    for fn in ("check_bt", "push_package", "trigger_export"):
        monkeypatch.setattr(orch, fn, Mock(return_value=True))
    monkeypatch.setattr(orch, "pull", lambda day, staging, request_id: _cached(staging, request_id)[0])
    upload = Mock(side_effect=outcomes)
    monkeypatch.setattr(orch, "upload_file", upload)
    monkeypatch.setattr(orch, "run_cmd", Mock(side_effect=AssertionError("no transport")))
    assert orch.main(["--date", DAY]) == 1
    assert upload.call_count == expected_calls
    state = mf.load_state(tmp_path / orch.LOCAL_STATE)
    assert state["runs"][-1]["status"] == "partial"
    assert config.manifest_dropbox_path(DAY) not in state["uploaded"]
