import numpy as np
import pandas as pd
import pytest

from data.etl.pv import clean_pv, coverage_stats, derived_pv

TS = pd.Timestamp("2026-12-24", tz="UTC")


def make_raw(n=60, symbol="AAPL"):
    dates = pd.bdate_range("2026-01-01", periods=n)
    close = 100 * np.exp(np.cumsum(np.full(n, 0.001)))
    return pd.DataFrame({
        "symbol": symbol, "date": dates,
        "open": close * 0.999, "high": close * 1.01,
        "low": close * 0.99, "close": close,
        "close_adj": close * 0.98, "volume": 1_000_000.0})


def test_clean_quarantine_and_flags():
    raw = make_raw()
    raw.loc[5, "close"] = -1            # bad_close
    raw.loc[6, "high"] = raw.loc[6, "low"] - 1  # ohlc_order
    raw.loc[7, "volume"] = 0            # zero volume kept, flagged
    raw = pd.concat([raw, raw.iloc[[10]]], ignore_index=True)  # dup
    curated, quarantine, report = clean_pv(raw, "test", TS)
    assert report.rows_quarantined == 3
    assert set(report.quarantine_reasons) >= {
        "bad_close", "ohlc_order", "duplicate_symbol_date"}
    assert curated["zero_volume"].sum() == 1
    assert np.allclose(curated["adj_factor"], 0.98)
    assert (curated["market_available_at"]
            > curated["event_time"]).all()


def test_gap_flag():
    raw = make_raw()
    raw.loc[30:, ["open", "high", "low", "close", "close_adj"]] *= 2
    curated, _, _ = clean_pv(raw, "test", TS)
    assert curated["gap_flag"].sum() == 1


def test_derived_trailing_only():
    raw = make_raw(120)
    curated, _, _ = clean_pv(raw, "test", TS)
    out = derived_pv(curated, windows=(20,))
    assert out["adv_20"].iloc[-1] == pytest.approx(1_000_000)
    assert out["dollar_vol_20"].iloc[-1] > 0
    assert out["amihud_20"].iloc[-1] > 0
    assert out["corwin_schultz_20"].iloc[-1] >= 0
    # no look-ahead: truncating future rows cannot change past values
    out2 = derived_pv(curated.iloc[:80], windows=(20,))
    pd.testing.assert_series_equal(
        out["vol_20"].iloc[:80].reset_index(drop=True),
        out2["vol_20"].reset_index(drop=True))


def test_coverage_stats_delisted_proxy():
    a = make_raw(300, "AAA")
    b = make_raw(60, "BBB")  # ends early -> stale
    curated, _, _ = clean_pv(pd.concat([a, b]), "test", TS)
    stats = coverage_stats(curated, listed_symbols={"AAA"})
    assert stats["symbols"] == 2
    assert stats["stale_gt_30d"] == 1
    assert stats["not_in_today_directory"] == 1
