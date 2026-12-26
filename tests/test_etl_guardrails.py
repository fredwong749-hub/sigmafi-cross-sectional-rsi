"""Regression cases for MP01–MP11 against the original ETL entry points."""

import numpy as np
import pandas as pd
import pytest

from data.etl.pv import PV_CONTRACT, clean_pv, derived_pv
from data.etl.validate import check_pit, pit_asof


RECEIVED = pd.Timestamp("2026-05-20T12:00:00Z")
KEY = ["symbol", "date"]


def daily(n):
    return pd.DataFrame({
        "symbol": "X", "date": pd.bdate_range("2026-05-04", periods=n),
        "open": 100, "close": 100, "low": 99, "high": 101,
        "volume": 200, "close_adj": 50,
    })


def test_legacy_snapshot_does_not_reconstruct_a_fake_historical_price():
    rows, _, report = clean_pv(daily(1), "r1", RECEIVED)
    assert not report.passed
    assert rows.iloc[0].market_available_at == RECEIVED
    assert rows.iloc[0].licence_class == "red"
    assert rows.iloc[0].availability_basis == "receipt_only"
    with pytest.raises(ValueError, match="unverified price vintage"):
        pit_asof(rows, PV_CONTRACT, RECEIVED, KEY)


def test_versions_and_independent_forward_clock():
    raw = pd.concat([daily(1), daily(1)], ignore_index=True)
    raw["revision_seq"] = [1, 2]
    raw.loc[1, ["open", "high", "low", "close"]] = 70
    raw["market_available_at"] = pd.to_datetime(["2026-05-05T11:00Z", "2026-05-06T14:00Z"])
    later = raw.market_available_at.iloc[-1]
    raw["processed_at"] = RECEIVED + pd.Timedelta(minutes=2)
    for frame in (raw, raw.iloc[::-1]):
        curated, q, report = clean_pv(frame, "r2", RECEIVED)
        assert report.passed and q.empty
        assert pit_asof(curated, PV_CONTRACT, later - pd.Timedelta(seconds=1), KEY).close.item() == 100
        assert pit_asof(curated, PV_CONTRACT, later, KEY).close.item() == 70
        assert pit_asof(curated, PV_CONTRACT, RECEIVED, KEY, mode="forward").empty
        assert pit_asof(curated, PV_CONTRACT, raw.processed_at.iloc[-1], KEY,
                        mode="forward").close.item() == 70
        with pytest.raises(ValueError, match="processed_at"):
            pit_asof(curated.drop(columns=["processed_at"]), PV_CONTRACT, RECEIVED,
                     KEY, mode="forward")
        with pytest.raises(ValueError, match="resolve revisions"):
            derived_pv(curated)


def test_conflicting_versions_and_bad_clock_fail_closed():
    raw = daily(1).assign(market_available_at=RECEIVED)
    modified = raw.assign(close=99)
    curated, q, report = clean_pv(pd.concat([raw, modified]), "r", RECEIVED)
    assert curated.empty and len(q) == 2 and not report.passed
    assert report.quarantine_reasons["revision_conflict"] == 2
    rows, _, _ = clean_pv(raw, "r", RECEIVED)
    conflict = pd.concat([rows, rows.assign(close=99)])
    with pytest.raises(ValueError, match="conflicting"):
        pit_asof(conflict, PV_CONTRACT, RECEIVED, KEY)
    cp = RECEIVED - pd.Timedelta(days=2)
    bad = check_pit(rows.assign(corpus_available_at=cp), PV_CONTRACT)
    assert not bad.passed and bad.metrics["corpus_before_market"] == 1
    assert not check_pit(rows.assign(event_time=pd.NaT), PV_CONTRACT).passed
    with pytest.raises(ValueError, match="aware"):
        pit_asof(rows, PV_CONTRACT, RECEIVED.tz_localize(None), KEY)


def test_bad_ohlc_and_unknown_volume_do_not_become_gaps_or_zero_volume():
    raw = daily(8)
    raw.loc[1, "close"] = -1
    raw.loc[3, "low"] = 0
    raw.loc[4, "open"] = 110
    raw.loc[5, "open"] = 0
    raw.loc[6, "volume"] = np.nan
    raw.loc[7, "volume"] = 0
    rows, q, report = clean_pv(raw, "r", RECEIVED)
    assert len(q) == 5 and len(rows) == 3
    assert not rows.iloc[1].gap_known and not rows.iloc[1].gap_flag
    assert rows.zero_volume.sum() == 1 and not q.zero_volume.any()
    assert set(report.quarantine_reasons) >= {
        "bad_close", "bad_low", "bad_open", "ohlc_order", "missing_volume"}
    assert derived_pv(rows, windows=(2,)).adv_2.isna().all()


def test_effective_share_class_and_complete_adjusted_windows():
    raw = daily(6)
    raw.loc[2, "close_adj"] = np.nan
    master = pd.DataFrame({
        "primary_ticker": ["X", "X"], "sid": ["A", "B"],
        "valid_from": ["2026-05-04", "2026-05-07"],
        "valid_to": ["2026-05-07", None],
        "known_at": pd.Timestamp("2026-05-01T12:00Z"),
    })
    issuer_only, _, _ = clean_pv(raw, "r", RECEIVED, master[["primary_ticker"]])
    assert not issuer_only.entity_resolved.any()
    mapped, _, _ = clean_pv(raw, "r", RECEIVED, master)
    assert mapped.sid.tolist() == ["A"] * 3 + ["B"] * 3
    out = derived_pv(mapped, (2,))
    assert out.vol_2.iloc[:5].isna().all()
    assert out.vol_2.iloc[-1] == 0 and np.isnan(out.adv_2.iloc[3])
    with pytest.raises(ValueError, match="ambiguous"):
        clean_pv(raw, "r", RECEIVED, pd.concat([master, master]))
