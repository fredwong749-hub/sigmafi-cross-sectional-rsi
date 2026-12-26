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
    monkeypatch.setattr(bt_export, "ALL_DATASETS", [universe])
    assert bt_export.run_one_day(DAY, [universe], tmp_path, False) == 0
    assert all(c.kwargs["as_of"] == "2026-12-24T18:00:00+00:00" for c in ref.call_args_list)
    manifest = json.loads((tmp_path / DAY / "manifest.json").read_text())
    assert manifest["scope"] == "transport_only"
    assert manifest["membership_at"] == manifest["entries"][0]["read_as_of"]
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


@pytest.mark.parametrize("overrides", [None, {"equity.bars": AS_OF}])
def test_diagnostic_export_cannot_acknowledge_daily_request(tmp_path, overrides):
    with pytest.raises(ValueError, match="daily request"):
        bt_export.run_one_day(DAY, [PANEL], tmp_path, False, request_id="daily1",
                              as_of_overrides=overrides)
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("change", [
    {"note": "legacy [as_of override: 2026-12-26T13:00:00+00:00]"},
    {"read_as_of": "2026-12-26T13:00:00+00:00"},
])
def test_mislabeled_override_fails_even_when_bytes_match(tmp_path, change):
    m, _ = _cached(tmp_path, "attempt1")
    m["entries"][0].update(change)
    assert "unexpected transport clock" in mf.verify_manifest(m, tmp_path)[0]


def test_compatible_partial_merge_preserves_pins_and_never_completes_day(tmp_path, monkeypatch):
    feature = config.BY_DATASET["equity_core.vol_1d"]
    monkeypatch.setenv("SIGMAFI_DATA_RELEASE", "v1")
    monkeypatch.setenv("SIGMAFI_ACCESS_VERSION", "team1")
    monkeypatch.setattr(bt_export, "load_universe", lambda *_: ["A"])
    monkeypatch.setattr(bt_export, "resolve_reader",
                        lambda spec: Mock(return_value=pd.DataFrame({"x": [1.0]})))
    for product in [PANEL, feature]:
        assert bt_export.run_one_day(DAY, [product], tmp_path, False) == 0
    path = tmp_path / "_partial" / DAY / "manifest.json"
    saved = path.read_bytes()
    m = json.loads(saved)
    assert m["scope"] == "partial" and len(m["entries"]) == 2
    assert mf.verify_manifest(m, path.parent) == []
    monkeypatch.setenv("SIGMAFI_ACCESS_VERSION", "team2")
    with pytest.raises(ValueError, match="retained"):
        bt_export.run_one_day(DAY, [feature], tmp_path, False)
    monkeypatch.setenv("SIGMAFI_DATA_RELEASE", "v2")
    with pytest.raises(ValueError, match="incompatible"):
        bt_export.run_one_day(DAY, [feature], tmp_path, False)
    assert path.read_bytes() == saved
    assert not (tmp_path / DAY).exists()


def test_daily_cli_stamps_request_and_denies_membership_drift(tmp_path, monkeypatch):
    universe = config.BY_DATASET["reference.universe:stocks"]
    monkeypatch.setattr(bt_export, "ALL_DATASETS", [universe])
    monkeypatch.setenv("SIGMAFI_DATA_RELEASE", "v1")
    monkeypatch.setattr(bt_export, "load_universe", lambda *_: ["A"])
    monkeypatch.setattr(bt_export, "resolve_reader",
                        lambda spec: Mock(return_value=pd.DataFrame({"symbol": ["B"]})))
    assert bt_export.main(["--date", DAY, "--out-root", str(tmp_path), "--request-id", "r1"]) == 1
    m = json.loads((tmp_path / DAY / "manifest.json").read_text())
    assert m["request_id"] == "r1" and m["entries"][0]["status"] == "error"
    assert not list((tmp_path / DAY).glob("*.parquet"))


@pytest.mark.parametrize("args", [
    ["--date", "2026-12-25"],
    ["--date", "20261224"],
    ["--backfill-start", DAY],
    ["--backfill-start", DAY, "--backfill-end", "2026-12-23"],
    ["--backfill-start", "2026-12-25", "--backfill-end", "2026-12-27"],
    ["--backfill-start", DAY, "--backfill-end", DAY, "--asof-override", ""],
    ["--backfill-start", DAY, "--backfill-end", DAY, "--asof-override", AS_OF,
     "--asof-override-readers", ""],
    ["--backfill-start", DAY, "--backfill-end", DAY, "--asof-override", AS_OF,
     "--asof-override-readers", "reference.universe"],
])
def test_dry_run_cannot_preview_invalid_requests(monkeypatch, args):
    monkeypatch.setattr(bt_export, "load_universe", Mock(side_effect=AssertionError))
    with pytest.raises(SystemExit) as exc:
        bt_export.main(["--dry-run", *args])
    assert exc.value.code == 2


def test_backfill_preview_reports_actual_first_session_and_override(capsys):
    override = "2027-01-06T00:00:00+00:00"
    assert bt_export.main(["--dry-run", "--backfill-start", "2026-12-25",
                           "--backfill-end", "2026-12-29", "--asof-override", override]) == 0
    preview = json.loads(capsys.readouterr().out)
    assert preview["scope"] == "rebuild" and preview["session_count"] == 2
    assert preview["out_dir"].endswith("/_rebuild/2026-12-28")
    entries = {e["dataset"]: e for e in preview["datasets"]}
    assert entries["equity_core.vol_1d"]["read_as_of"] == override
    assert entries["reference.universe:stocks"]["read_as_of"] == preview["membership_at"]
    assert entries[PANEL.dataset]["read_as_of"] == preview["as_of"]


def test_positional_override_keeps_legacy_backfill_in_rebuild(tmp_path, monkeypatch):
    later = "2026-12-28T13:00:00+00:00"
    monkeypatch.setenv("SIGMAFI_DATA_RELEASE", "v1")
    monkeypatch.setattr(bt_export, "ALL_DATASETS", [PANEL])
    monkeypatch.setattr(bt_export, "load_universe", lambda *_: ["A"])
    reader = Mock(return_value=pd.DataFrame({"price": [20]}))
    monkeypatch.setattr(bt_export, "resolve_reader", lambda spec: reader)
    assert bt_export.run_one_day(DAY, [PANEL], tmp_path, False, {"equity.bars": later}) == 0
    assert reader.call_args.args[-1] == later
    doc = json.loads((tmp_path / "_rebuild" / DAY / "manifest.json").read_text())
    assert doc["scope"] == "rebuild" and doc["request_id"] == ""
    assert doc["entries"][0]["read_as_of"] == later
    assert not (tmp_path / DAY).exists()


def test_early_close_roster_clock_checked_before_fetch(tmp_path, monkeypatch):
    m, data = _cached(tmp_path, "daily1")
    m.update(membership_at=AS_OF)
    m["entries"][0].update(dataset="reference.universe:stocks", read_as_of=AS_OF)
    (tmp_path / "manifest.json").write_text(json.dumps(m))
    data.unlink()
    cmd = Mock(return_value=SimpleNamespace(returncode=0))
    monkeypatch.setattr(orch, "run_cmd", cmd)
    assert orch.pull(DAY, tmp_path, request_id="daily1") is None
    assert cmd.call_count == 1
