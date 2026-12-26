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


def test_previous_trading_day_skips_weekend_and_exchange_holidays():
    assert not config.is_trading_day(date(2026, 12, 25))
    assert config.is_trading_day(date(2026, 12, 24))
    assert config.previous_trading_day(date(2026, 12, 28)) == date(2026, 12, 24)
    assert config.previous_trading_day(date(2026, 12, 24)) == date(2026, 12, 23)
    assert config.previous_trading_day(
        date(2026, 12, 28), holidays=frozenset({date(2026, 12, 24)})
    ) == date(2026, 12, 23)


def test_as_of_is_next_day_1300_utc():
    assert config.as_of_for("2026-12-23") == "2026-12-24T13:00:00+00:00"
    ny = "America/New_York"
    assert pd.Timestamp(config.as_of_for("2026-07-07")).tz_convert(ny).hour == 9
    assert pd.Timestamp(config.as_of_for("2026-12-23")).tz_convert(ny).hour == 8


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
    assert out.iloc[1]["covered_seconds"] == 55
    assert out.iloc[1]["missing_seconds"] == 5


@pytest.mark.parametrize("after", [None, 61, 90])
def test_nbbo_next_minute_cannot_change_completed_weights(after):
    df = _nbbo_frame().iloc[:3].copy()
    base = df.iloc[0]["ts"]
    df["ts"] = [base + pd.Timedelta(seconds=s) for s in (0, 50, after or 90)]
    df["bid"] = [99.95, 99.85, 99.0]
    df["ask"] = [100.05, 100.15, 101.0]
    if after is None:
        df = df.iloc[:2]
    first = aggregates.nbbo_1m(df.iloc[::-1]).iloc[0]
    assert first["covered_seconds"] == 60 and first["missing_seconds"] == 0
    assert first["spread_bps_tw"] == pytest.approx((10 * 50 + 30 * 10) / 60)


def test_nbbo_rejects_ambiguous_revisions_and_naive_clocks():
    df = _nbbo_frame()
    with pytest.raises(ValueError, match="equal-time"):
        aggregates.nbbo_1m(pd.concat([df, df.iloc[:1]]))
    with pytest.raises(ValueError, match="timezone-aware"):
        aggregates.nbbo_1m(df.assign(ts=df["ts"].dt.tz_localize(None)))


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
    assert r["rv_1m"] > 0 and r["close_volume_proxy"] > 100
    assert "vwap" not in out


def _bars(times, prices):
    return pd.DataFrame({"symbol": "AAA",
                         "ts": pd.DatetimeIndex(times).tz_localize("America/New_York"),
                         "open": prices, "high": prices, "low": prices, "close": prices,
                         "volume": 10})


@pytest.mark.parametrize("day,last_start,close", [
    ("2026-11-27", "12:30", "13:00"),
    ("2026-12-24", "12:30", "13:00"),
    ("2026-07-07", "15:30", "16:00"),
])
def test_regular_session_edges(day, last_start, close):
    times = [f"{day} {x}" for x in ("09:29", "09:30", "10:00", last_start, close)]
    bars = _bars(times, [200, 30, 40, 50, 200])
    row = aggregates.minute_daily_features(bars).iloc[0]
    assert row["n_bars"] == 3 and row["volume"] == 30
    assert (row["open_first"], row["close_last"]) == (30, 50)
    assert row["vol_first30_share"] == row["vol_last30_share"] == pytest.approx(1 / 3)
    assert row["n_returns"] == 0 and pd.isna(row["rv_1m"])
    assert row["close_volume_proxy"] == 40


def test_intraday_returns_never_bridge_sessions_or_holidays():
    bars = _bars(["2026-12-24 12:59", "2026-12-25 09:30",
                  "2026-12-28 09:30", "2026-12-28 09:31"], [5, 1000, 100, 110])
    out = aggregates.minute_daily_features(bars)
    assert out["session"].tolist() == [date(2026, 12, 24), date(2026, 12, 28)]
    assert out.iloc[-1]["rv_1m"] == pytest.approx(np.log(1.1) ** 2)
    assert aggregates.minute_daily_features(bars.iloc[1:2]).empty


def test_close_proxy_cannot_replace_eligible_trade_vwap():
    bars = _bars(["2026-12-24 09:30"], [20]).assign(volume=100)
    trades = pd.DataFrame({"symbol": "AAA", "price": [10, 20, 101],
                           "size": [90, 10, 100],
                           "ts": bars["ts"].iloc[0] + pd.to_timedelta([0, 20, 60], unit="s")})
    tick = aggregates.trades_1m(trades)
    assert tick["vwap"].tolist() == [11, 101]
    output = aggregates.minute_daily_features(bars)
    assert output.iloc[0]["close_volume_proxy"] == 20
    assert "vwap" not in output
    with pytest.raises(ValueError, match="ambiguous"):
        aggregates.minute_daily_features(pd.concat([bars, bars]))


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


# ------------------------------------------------- live-SDK adapters (2026-12-26)
# Signature fixes from bt-verification-20261226.md, tested against a fake
# sigmafi_sdk injected into sys.modules (no bt connection needed).

import types  # noqa: E402


def _install_fake_sdk(monkeypatch, **modules):
    pkg = types.ModuleType("sigmafi_sdk")
    monkeypatch.setitem(sys.modules, "sigmafi_sdk", pkg)
    for name, mod in modules.items():
        monkeypatch.setitem(sys.modules, f"sigmafi_sdk.{name}", mod)
        setattr(pkg, name, mod)
    return pkg


def test_features_reader_adapter_uses_table_id_and_no_symbols(monkeypatch):
    calls = {}

    def fake_read(ids, symbols=None, start=None, end=None, as_of=None, **kw):
        calls.update(ids=ids, symbols=symbols, start=start, end=end,
                     as_of=as_of)
        return "frame"

    mod = types.ModuleType("sigmafi_sdk.features")
    mod.read = fake_read
    _install_fake_sdk(monkeypatch, features=mod)
    spec = config.BY_DATASET["equity_core.vol_1d"]
    assert spec.reader == "features.read"
    reader = bt_export.resolve_reader(spec)
    assert reader(["AAPL"], "2026-12-17", "2026-12-17", "AO") == "frame"
    # table id (not feature names), full population: factor/session-keyed
    # tables reject a symbols filter, so the adapter must pass None
    assert calls == {"ids": ["equity_core.vol_1d"], "symbols": None,
                     "start": "2026-12-17", "end": "2026-12-17",
                     "as_of": "AO"}


def test_feature_tables_are_the_15_registry_tables():
    assert len(config.FEATURE_TABLES) == 15
    assert "equity_risk.factor_cov_1d" in config.FEATURE_TABLES
    for t in config.FEATURE_TABLES:
        spec = config.BY_DATASET[t]
        assert spec.reader == "features.read" and spec.kwargs["ids"] == [t]


def test_universe_reader_adapter_forces_all_common(monkeypatch):
    calls = {}

    def fake_universe(name="top", session=None, *, n=None, as_of=None):
        calls.update(name=name, session=session, as_of=as_of)
        return "frame"

    mod = types.ModuleType("sigmafi_sdk.reference")
    mod.universe = fake_universe
    _install_fake_sdk(monkeypatch, reference=mod)
    reader = bt_export.resolve_reader(
        config.BY_DATASET["reference.universe:stocks"])
    assert reader(["ZZZ"], "2026-12-17", "2026-12-17", "AO") == "frame"
    # default name='top' would silently return the optionable top-500
    assert calls == {"name": "all_common", "session": "2026-12-17",
                     "as_of": "AO"}


def test_load_universe_forces_all_common(monkeypatch):
    calls = {}

    def fake_universe(name="top", session=None, *, n=None, as_of=None):
        calls.update(name=name, session=session, as_of=as_of)
        return pd.DataFrame({"symbol": ["BBB", "AAA", "AAA"]})

    mod = types.ModuleType("sigmafi_sdk.reference")
    mod.universe = fake_universe
    _install_fake_sdk(monkeypatch, reference=mod)
    assert bt_export.load_universe("2026-12-17", "AO") == ["AAA", "BBB"]
    assert calls["name"] == "all_common" and calls["session"] == "2026-12-17"


def test_load_universe_handles_polars_series(monkeypatch):
    # the live SDK returns polars frames: Series has to_list, not tolist —
    # the original .tolist() call raised and silently fell back to []
    # (empty symbol list -> empty panel export), caught in联调 2026-12-26
    class PolarsishSeries:
        def __init__(self, vals):
            self._vals = vals

        def to_list(self):
            return list(self._vals)

    class PolarsishFrame:
        columns = ["session", "symbol"]

        def __getitem__(self, col):
            assert col == "symbol"
            return PolarsishSeries(["BBB", "AAA", "AAA"])

    mod = types.ModuleType("sigmafi_sdk.reference")
    mod.universe = lambda name, session, as_of=None: PolarsishFrame()
    _install_fake_sdk(monkeypatch, reference=mod)
    assert bt_export.load_universe("2026-12-17", "AO") == ["AAA", "BBB"]


def test_securities_reader_adapter_takes_full_snapshot(monkeypatch):
    calls = {}

    def fake_securities(symbols=None, *, session=None, as_of=None):
        calls.update(symbols=symbols, as_of=as_of)
        return "frame"

    mod = types.ModuleType("sigmafi_sdk.reference")
    mod.securities = fake_securities
    _install_fake_sdk(monkeypatch, reference=mod)
    spec = config.BY_DATASET["reference.security_master"]
    assert spec.reader == "reference.securities"
    reader = bt_export.resolve_reader(spec)
    assert reader(["AAPL"], "2026-12-17", "2026-12-17", "AO") == "frame"
    assert calls == {"symbols": None, "as_of": "AO"}  # full master snapshot


def test_panel_reader_adapter_reads_full_panel(monkeypatch):
    calls = {}

    def fake_bars(symbols=None, start=None, end=None, *, freq=None,
                  as_of=None, missing="raise", **kw):
        calls.update(symbols=symbols, start=start, end=end, freq=freq,
                     as_of=as_of, missing=missing)
        return "frame"

    mod = types.ModuleType("sigmafi_sdk.equity")
    mod.bars = fake_bars
    _install_fake_sdk(monkeypatch, equity=mod)
    reader = bt_export.resolve_reader(
        config.BY_DATASET["equity.bars_1d:panel"])
    assert reader(["AAPL"], "2026-12-23", "2026-12-23", "AO") == "frame"
    # full panel as published; a symbol list would narrow it and raise
    # DataMissing on names with no bar that session
    assert calls["symbols"] is None and calls["freq"] == "1d"
    assert calls["missing"] == "skip"


def test_run_one_day_merges_partial_rerun(tmp_path, monkeypatch):
    monkeypatch.setattr(bt_export, "load_universe", lambda *_: ["A"])
    monkeypatch.setenv("SIGMAFI_DATA_RELEASE", "release1")
    normal = tmp_path / "2026-12-23" / "manifest.json"
    normal.parent.mkdir()
    normal.write_text("untouched")
    # a subset re-run must not clobber manifest entries it did not run
    # (hit live 2026-12-26: a 5-dataset联调 re-run wiped a full manifest)
    labels = config.BY_DATASET["labels.forward"]
    payments = config.BY_DATASET["corpaction.payments"]
    bt_export.run_one_day("2026-12-23", [labels], str(tmp_path), False)
    bt_export.run_one_day("2026-12-23", [payments], str(tmp_path), False)
    m = json.loads((tmp_path / "_partial" / "2026-12-23" / "manifest.json").read_text())
    assert m["scope"] == "partial" and not m["request_id"]
    assert normal.read_text() == "untouched"
    assert {e["dataset"] for e in m["entries"]} == {
        "labels.forward", "corpaction.payments"}


def test_run_one_day_asof_override_is_noted(tmp_path, monkeypatch):
    monkeypatch.setattr(bt_export, "load_universe", lambda *_: ["A"])
    monkeypatch.setenv("SIGMAFI_DATA_RELEASE", "release1")
    received = []
    def read(symbols, start, end, as_of):
        received.append(as_of)
        return pd.DataFrame({"example": [1.]})
    monkeypatch.setattr(bt_export, "resolve_reader", lambda spec: read)
    spec = config.BY_DATASET["equity_core.vol_1d"]  # reader features.read
    bt_export.run_one_day("2018-06-25", [spec], str(tmp_path), False,
                          as_of_overrides={"features.read":
                                           "2026-12-26T13:00:00+00:00"})
    assert not (tmp_path / "2018-06-25").exists()
    m = json.loads((tmp_path / "_rebuild" / "2018-06-25" / "manifest.json").read_text())
    assert m["scope"] == "rebuild" and not m["request_id"]
    assert received == [m["entries"][0]["read_as_of"]] == ["2026-12-26T13:00:00+00:00"]
    assert m["as_of"] == "2018-06-26T13:00:00+00:00"
    assert "as_of override: 2026-12-26" in m["entries"][0]["note"]


def test_short_interest_reader_configured():
    spec = config.BY_DATASET["equity.short_interest"]
    assert spec.reader == "fundamentals.short_interest"


def test_labels_forward_has_no_reader_platform_product_absent():
    # verified 2026-12-26: no labels module/product on the platform; the
    # spec stays as a placeholder and must resolve to skipped:no-reader
    spec = config.BY_DATASET["labels.forward"]
    assert spec.reader == ""
    assert bt_export.resolve_reader(spec) is None
