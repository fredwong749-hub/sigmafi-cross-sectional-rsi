"""Tests for the bt -> Dropbox daily sync package.

Covers the pure/local logic only: config ordering, manifest build/verify,
idempotency + space accounting, tier-B aggregates, dry-run plans. Nothing
here touches bt or Dropbox (bt is not connected yet).
"""
import json
import sys
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

PKG = Path(__file__).resolve().parents[1] / "src" / "data" / "bt_daily_sync"
sys.path.insert(0, str(PKG))

import aggregates  # noqa: E402
import bt_export  # noqa: E402
import config  # noqa: E402
import local_orchestrator as orch  # noqa: E402
import manifest as mf  # noqa: E402
import upload_direct  # noqa: E402


# ---------------------------------------------------------------- config

def test_categories_are_valid_taxonomy():
    for s in config.ALL_DATASETS:
        assert s.category in config.DROPBOX_CATEGORIES, s.dataset


def test_export_order_priority_bands():
    ordered = config.export_order()
    prios = [s.priority for s in ordered]
    assert prios == sorted(prios)
    p1 = {s.dataset for s in ordered if s.priority == 1}
    # evaluator-direct prep set (FongFong 2026-12-24 18:34)
    for must in ["equity.bars_1d:panel", "reference.universe:stocks",
                 "reference.security_master", "corpaction.events",
                 "labels.forward"]:
        assert must in p1
    assert sum(1 for s in ordered if s.priority == 1) >= 6 + 14  # + features
    # signals/book are band 2, text index band 3
    assert config.BY_DATASET["book.positions"].priority == 2
    assert config.BY_DATASET["news.items:backfill"].priority == 3


def test_dropbox_path_shape():
    spec = config.BY_DATASET["equity.bars_1d:panel"]
    p = config.dropbox_path_for(spec, "2026-12-23", "x.parquet")
    assert p == ("/SigmaFi-Data/pv-daily/sigmafi-bt/"
                 "equity.bars_1d__panel/2026/x.parquet")


def test_previous_trading_day_skips_weekend():
    # 2026-12-28 is a Monday; previous trading day is Friday 2026-12-25
    assert config.previous_trading_day(date(2026, 12, 28)) == date(2026, 12, 25)
    assert config.previous_trading_day(date(2026, 12, 24)) == date(2026, 12, 23)


def test_as_of_is_next_day_1300_utc():
    assert config.as_of_for("2026-12-23") == "2026-12-24T13:00:00+00:00"


# ---------------------------------------------------------------- manifest

def test_manifest_roundtrip_and_verify(tmp_path):
    f = tmp_path / "a.parquet"
    f.write_bytes(b"hello world")
    e = mf.build_entry("equity.bars_1d:panel", "A", "pv-daily", f, rows=3)
    m = mf.build_manifest("2026-12-23", config.as_of_for("2026-12-23"), [e])
    assert m["totals"] == {"files": 1, "bytes": 11, "rows": 3}
    assert mf.verify_manifest(m, tmp_path) == []
    f.write_bytes(b"tampered!")
    assert any("sha256" in p or "size" in p for p in mf.verify_manifest(m, tmp_path))


def test_state_idempotency_and_space_warning(tmp_path):
    sp = tmp_path / "state.json"
    st = mf.load_state(sp)
    assert not mf.already_uploaded(st, "/x", "abc")
    mf.record_upload(st, "/x", "abc", 800)
    assert mf.already_uploaded(st, "/x", "abc")
    assert not mf.already_uploaded(st, "/x", "different")
    mf.record_upload(st, "/x", "abc", 800)  # same sha: no double counting
    assert st["cumulative_bytes"] == 800
    mf.save_state(sp, st)
    st2 = mf.load_state(sp)
    assert mf.space_status(st2, 1000)["level"] == "warn"       # 80%
    assert mf.space_status(st2, 10000)["warn"] is False
    assert mf.space_status(st2, None)["quota_bytes"] is None


# ---------------------------------------------------------------- aggregates

def _nbbo_frame():
    ts = pd.to_datetime(
        ["2026-12-23T14:30:00Z", "2026-12-23T14:30:20Z",
         "2026-12-23T14:30:40Z", "2026-12-23T14:31:05Z"], utc=True)
    return pd.DataFrame({"ts": ts, "symbol": ["AAA"] * 4,
                         "bid": [99.9, 99.9, 100.0, 100.0],
                         "ask": [100.1, 100.1, 100.2, 100.2],
                         "bid_size": [300, 300, 100, 100],
                         "ask_size": [100, 100, 300, 300]})


def test_nbbo_1m_aggregate():
    out = aggregates.nbbo_1m(_nbbo_frame())
    assert len(out) == 2
    first = out.iloc[0]
    assert first["n_quotes"] == 3
    assert first["imbalance_mean"] == pytest.approx((0.5 + 0.5 - 0.5) / 3)
    assert first["spread_bps_tw"] > 0


def test_trades_1m_aggregate():
    ts = pd.to_datetime(["2026-12-23T14:30:01Z", "2026-12-23T14:30:30Z"], utc=True)
    df = pd.DataFrame({"ts": ts, "symbol": ["AAA", "AAA"],
                       "price": [100.0, 101.0], "size": [100, 20_000]})
    out = aggregates.trades_1m(df)
    assert out.iloc[0]["volume"] == 20_100
    assert out.iloc[0]["large_share"] == pytest.approx(20_000 / 20_100)


def test_minute_daily_features():
    base = pd.Timestamp("2026-12-23T14:30:00Z")
    rows = []
    for i in range(10):
        rows.append({"ts": base + pd.Timedelta(minutes=i), "symbol": "AAA",
                     "open": 100 + i, "high": 101 + i, "low": 99 + i,
                     "close": 100 + i, "volume": 1000})
    out = aggregates.minute_daily_features(pd.DataFrame(rows))
    assert len(out) == 1
    r = out.iloc[0]
    assert r["n_bars"] == 10 and r["volume"] == 10_000
    assert r["rv_1m"] > 0 and r["vwap"] > 100


def test_options_daily_summary():
    df = pd.DataFrame({"session": ["2026-12-23"] * 3, "root": ["SPX"] * 3,
                       "type": ["C", "P", "C"], "volume": [100, 50, 300],
                       "open_interest": [1000, 500, 2000],
                       "iv": [0.2, 0.25, 0.22]})
    out = aggregates.options_daily_summary(df)
    r = out.iloc[0]
    assert r["volume"] == 450 and r["open_interest"] == 3500
    assert r["pc_volume_ratio"] == pytest.approx(50 / 400)


# ---------------------------------------------------------------- plans

def test_bt_export_dry_run_plan_is_priority_ordered():
    p = bt_export.plan("2026-12-23", list(config.ALL_DATASETS))
    prios = [d["priority"] for d in p["datasets"]]
    assert prios == sorted(prios)
    assert p["datasets"][0]["dataset"] in {
        s.dataset for s in config.ALL_DATASETS if s.priority == 1}


def test_orchestrator_dry_run_plan():
    p = orch.dry_run_plan("2026-12-23")
    assert p["manifest_dropbox_path"].endswith("2026-12-23-manifest.json")
    assert len(p["datasets"]) == len(config.ALL_DATASETS)


def test_build_upload_plan_and_decide(tmp_path):
    f = tmp_path / "equity.bars_1d__panel__2026-12-23.parquet"
    f.write_bytes(b"data")
    e = mf.build_entry("equity.bars_1d:panel", "A", "pv-daily", f, rows=10)
    m = mf.build_manifest("2026-12-23", config.as_of_for("2026-12-23"), [e])
    plan = orch.build_upload_plan(m, tmp_path)
    assert len(plan) == 1 and plan[0]["dropbox_path"].startswith("/SigmaFi-Data/pv-daily/")
    st = {"uploaded": {}, "cumulative_bytes": 0, "runs": []}
    todo, skip = orch.decide_uploads(st, plan)
    assert len(todo) == 1 and not skip
    mf.record_upload(st, plan[0]["dropbox_path"], plan[0]["sha256"], plan[0]["bytes"])
    todo, skip = orch.decide_uploads(st, plan)
    assert not todo and len(skip) == 1  # idempotent re-run


def test_upload_direct_command_has_bwlimit(tmp_path):
    d = tmp_path / "2026-12-23"
    d.mkdir()
    (d / "manifest.json").write_text("{}")
    cmd = upload_direct.build_command(d, "5M", "dropbox")
    assert "--bwlimit" in cmd and "copy" in cmd and "sync" not in cmd
