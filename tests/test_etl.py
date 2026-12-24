import numpy as np
import pandas as pd
import pytest

from data.etl import pipelines
from data.etl.clean import normalize_ticker, sentinel_to_nan
from data.etl.registry import FieldRegistry, FieldSpec, admission_errors
from data.etl.validate import check_pit, drift_report, pit_asof


def finra_raw(**over):
    base = {
        "symbolCode": ["AAPL", "BRK/B", "OTCX"],
        "issueName": ["Apple", "Berkshire B", "OTC Co"],
        "marketClassCode": ["NNM", "NYSE", "OTC"],
        "settlementDate": ["2026-11-30"] * 3,
        "vintage_fetched_at_utc": ["2026-12-24T22:34:48+00:00"] * 3,
        "currentShortPositionQuantity": [100, 200, 50],
        "previousShortPositionQuantity": [90, 210, 40],
        "averageDailyVolumeQuantity": [1000, 0, 10],
        "daysToCoverQuantity": [0.1, 999.99, 5.0],
        "changePercent": [11.1, -4.8, 25.0],
        "revisionFlag": ["", "R", ""],
        "stockSplitFlag": ["", "", "S"],
    }
    base.update(over)
    return pd.DataFrame(base)


def test_finra_cleaning_sentinel_and_flags():
    curated, quarantine, report = pipelines.clean_finra(finra_raw(), "test-rev")
    assert report.passed and len(quarantine) == 0
    brk = curated[curated.symbol == "BRK.B"].iloc[0]  # separator unified
    assert np.isnan(brk.days_to_cover) and brk.days_to_cover_censored
    assert brk.adv_zero and brk.is_revision
    otc = curated[curated.symbol == "OTCX"].iloc[0]
    assert not otc.is_listed and otc.has_split
    # market clock = settlement + 7 business days, before corpus fetch
    row = curated.iloc[0]
    assert row.event_time < row.market_available_at < row.corpus_available_at


def test_finra_quarantine_negative():
    raw = finra_raw(currentShortPositionQuantity=[-5, 200, 50])
    curated, quarantine, report = pipelines.clean_finra(raw, "test-rev")
    assert len(curated) == 2 and len(quarantine) == 1
    assert report.quarantine_reasons == {"negative_short_interest": 1}


def estimates_raw():
    n = 3
    return pd.DataFrame({
        "snapshot_ts": ["2026-12-24T22:35:46+00:00"] * n,
        "ticker": ["AAA", "BBB", "CCC"],
        "period": ["0q"] * n,
        "period_end": ["2026-12-31"] * n,
        "eps_avg": [1.0, 2.0, 3.0], "eps_low": [0.9, 2.5, 2.9],
        "eps_high": [1.1, 2.4, 3.1],  # BBB inverted range
        "eps_n_analysts": [5.0, 3.0, np.nan],
        "rev_avg": [100, 200, 0],  # CCC nonpositive revenue
        "rev_n_analysts": [4, 2, 1],
        "eps_trend_30d_ago": [0.99, 2.0, 3.0],
        "rev_up_30d": [1.0, 0.0, 0.0], "rev_down_30d": [0.0, 1.0, 0.0],
        "rec_strong_buy": [1.0] * n, "rec_buy": [2.0] * n,
        "rec_hold": [3.0] * n, "rec_sell": [0.0] * n,
        "rec_strong_sell": [0.0] * n,
    })


def test_estimates_quarantine_and_missing_explicit():
    curated, quarantine, report = pipelines.clean_estimates(
        estimates_raw(), "test-rev")
    assert report.passed
    assert set(quarantine.ticker) == {"BBB", "CCC"}
    assert curated.ticker.tolist() == ["AAA"]
    # missing analyst count stays missing, never filled with 0
    raw = estimates_raw()
    raw.loc[0, "eps_n_analysts"] = np.nan
    curated2, _, _ = pipelines.clean_estimates(raw, "test-rev")
    assert pd.isna(curated2.iloc[0].eps_n_analysts)


def test_security_master_missing_ticker_kept_flagged():
    raw = pd.DataFrame({
        "cik": ["320193", "17"], "name": ["APPLE INC", "FUND TRUST"],
        "primary_ticker": ["AAPL", None], "exchange": ["Nasdaq", None],
        "sic": ["3571", None], "is_active": [True, True],
        "first_seen": ["1994-01-01", "2025-09-04"],
        "last_seen": ["2026-12-01", "2025-09-04"],
        "filings_observed": [500, 1],
    })
    ts = pd.Timestamp("2026-12-24", tz="UTC")
    curated, quarantine, report = pipelines.clean_security_master(
        raw, "3b922e65", ts)
    assert report.passed and len(curated) == 2
    fund = curated[curated.cik == "0000000017"].iloc[0]
    assert not fund.has_ticker and pd.isna(fund.primary_ticker)


def test_pit_gate_catches_leakage():
    curated, _, _ = pipelines.clean_finra(finra_raw(), "test-rev")
    leaked = curated.copy()
    leaked.loc[leaked.index[0], "market_available_at"] = (
        leaked.loc[leaked.index[0], "event_time"] - pd.Timedelta(days=30))
    result = check_pit(leaked, pipelines.FINRA_CONTRACT)
    assert not result.passed
    assert result.metrics["market_before_event"] == 1


def test_pit_asof_visibility_and_revision():
    curated, _, _ = pipelines.clean_finra(finra_raw(), "rev1")
    later = curated.copy()
    later["corpus_available_at"] += pd.Timedelta(days=14)
    later["market_available_at"] += pd.Timedelta(days=14)
    later["short_interest"] = later["short_interest"] + 999
    both = pd.concat([curated, later], ignore_index=True)
    decision = curated["market_available_at"].iloc[0] + pd.Timedelta(days=1)
    visible = pit_asof(both, pipelines.FINRA_CONTRACT, decision, ["symbol"])
    aapl = visible[visible.symbol == "AAPL"].iloc[0]
    assert aapl.short_interest == 100  # revision not yet visible
    decision2 = decision + pd.Timedelta(days=20)
    visible2 = pit_asof(both, pipelines.FINRA_CONTRACT, decision2, ["symbol"])
    assert visible2[visible2.symbol == "AAPL"].iloc[0].short_interest == 1099


def test_normalize_ticker_rejects_garbage():
    s = pd.Series([" aapl ", "BRK/B", "not a ticker!", "", None])
    out = normalize_ticker(s)
    assert out[0] == "AAPL" and out[1] == "BRK.B"
    assert pd.isna(out[2]) and pd.isna(out[3])


def test_sentinel_to_nan_flag():
    df = pd.DataFrame({"x": [1.0, 999.99, 2.0]})
    out = sentinel_to_nan(df, "x", [999.99], flag_col="x_censored")
    assert np.isnan(out.x[1]) and out.x_censored.tolist() == [False, True, False]


def test_registry_admission():
    good = FieldSpec(name="short_days_to_cover", table="finra_short_interest",
                     family="momentum_revision", unit="days",
                     direction="unknown", pit_lag_days=10,
                     coverage_rate=0.8, licence_class="amber")
    reg = FieldRegistry()
    reg.register(good)
    assert reg.names() == ["short_days_to_cover"]
    red = FieldSpec(name="x", table="t", family="event_text", unit="score",
                    direction="unknown", pit_lag_days=1, coverage_rate=0.5,
                    licence_class="red")
    assert admission_errors(red, production=True)
    with pytest.raises(ValueError):
        reg.register(red)
    with pytest.raises(ValueError):
        reg.register(good)  # duplicate needs version bump


def test_drift_report():
    prev = pd.DataFrame({"x": np.arange(100, dtype=float)})
    cur = pd.DataFrame({"x": np.arange(100, dtype=float) + 50})
    d = drift_report(cur, prev, ["x"])
    assert d["x"]["median_shift_iqr"] > 0.9
