"""ZipLime fundamentals/13F ETL: synthetic raw partitions end-to-end.

Covers staging->curated/quarantine split, quarantine reason codes,
17:30 ET market-clock deferral, weekend deferral, contract schema on
curated output, and pit_asof() compatibility (the sanctioned read
path) against the curated parquet layout.
"""
import os
from datetime import date

import duckdb
import pandas as pd
import pytest

from data.etl import ziplime
from data.etl.validate import check_schema, pit_asof

CORPUS = "2026-12-25T00:10:54+00:00"


def _write_raw(root, rel, df):
    path = os.path.join(root, "warehouse/raw/ziplime", rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    df.to_parquet(path, index=False)
    return path


def facts_raw():
    base = dict(
        cik=["0000320193"] * 5,
        accession_number=["0000320193-24-000123"] * 5,
        tag=["Revenues", "NetIncomeLoss", "Assets", "Revenues",
             "Revenues"],
        taxonomy=["us-gaap"] * 5,
        taxonomy_version=["2024"] * 5,
        is_standard_taxonomy=[True] * 5,
        period_end=[date(2024, 9, 28)] * 4 + [date(2999, 12, 31)],
        quarters=[4, 4, 0, 4, 4],
        period_kind=["year", "year", "instant", "year", "year"],
        period_end_quality=["exact"] * 5,
        unit=["USD"] * 5,
        value=[1.0e11, 9.0e10, 3.0e11, None, 1.0],
        footnote=[None] * 5,
        form=["10-K"] * 5,
        fiscal_year=[2024] * 5,
        fiscal_period=["FY"] * 5,
        filed_date=pd.to_datetime(["2024-11-01"] * 5).date,
        # 2024-11-01 is a Friday. 21:00Z = 17:00 EDT (before cutoff);
        # row 2 accepted 23:00Z = 19:00 EDT (after 17:30 -> defer to
        # Monday 2024-11-04 09:30 EST = 14:30Z).
        accepted_at=pd.to_datetime(
            ["2024-11-01T21:00:00Z", "2024-11-01T21:00:00Z",
             "2024-11-01T23:00:00Z", "2024-11-01T21:00:00Z",
             "2024-11-01T21:00:00Z"]),
        source_quarter=["2024q4"] * 5,
        inserted_at=pd.to_datetime(["2024-11-02T00:00:00Z"] * 5),
    )
    return pd.DataFrame(base)


def holdings_raw():
    return pd.DataFrame(dict(
        holding_id=["h1", "h2", "h3"],
        accession_number=["0001-24-000001"] * 3,
        row_index=[0, 1, 2],
        manager_cik=["0001067983"] * 3,
        period_of_report=pd.to_datetime(["2024-09-30"] * 3).date,
        accepted_at=pd.to_datetime(["2024-11-14T05:00:00Z"] * 3),
        knowledge_estimated=[True, True, False],
        issuer_name=["APPLE INC", "BAD CUSIP CO", "MICROSOFT"],
        title_of_class=["COM"] * 3,
        cusip=["037833100", "SHORT", "594918104"],
        figi=[None] * 3,
        ticker=["aapl", "BAD", None],
        issuer_cik=["0000320193", None, "0000789019"],
        match_confidence=["high", "none", "high"],
        value_usd=[1.0e9, 5.0e5, -1.0],
        value_reported_units=["dollars", "dollars", "dollars"],
        value_flagged=[False] * 3,
        shares_or_principal=[1.0e6, 1.0e3, 10.0],
        shares_or_principal_type=["SH"] * 3,
        put_call=[None] * 3,
        investment_discretion=["SOLE"] * 3,
        other_managers=[None] * 3,
        voting_sole=[1.0e6, 0.0, 0.0],
        voting_shared=[0.0] * 3,
        voting_none=[0.0] * 3,
        source_url=["https://example.invalid"] * 3,
        parser_version=["1"] * 3,
        inserted_at=pd.to_datetime(["2024-11-15T00:00:00Z"] * 3),
    ))


def insider_raw():
    n = 6
    return pd.DataFrame(dict(
        id=[f"row{i}" for i in range(n)],
        transaction_id=["t1", "t2", "t3", "t4", "t5", "t6"],
        logical_transaction_id=[f"lt{i}" for i in range(n)],
        accession_number=["0000320193-24-000100"] * n,
        issuer_cik=["0000320193"] * 3 + ["123", "0000320193",
                                         "0000320193"],
        ticker=["aapl", "AAPL", "AAPL", "AAPL", "AAPL", None],
        insider_cik=["0001234567"] * n,
        insider_name=["Doe Jane"] * n,
        is_director=[True] * n,
        is_officer=[False] * n,
        is_ten_percent_owner=[False] * n,
        primary_role=["director"] * n,
        transaction_date=pd.to_datetime(
            ["2024-10-31", "2024-10-31", "2024-11-05", "2024-10-31",
             "2024-10-31", "2024-10-30"]).date,
        event_date=pd.to_datetime(
            ["2024-10-31", "2024-10-31", "2024-11-05", "2024-10-31",
             "2024-10-31", "2024-10-30"]).date,
        transaction_code=["P", "P", "P", "P", "P", "S"],
        acquired_disposed=["A", "A", "A", "A", "A", "D"],
        shares=[100.0, 200.0, 50.0, 10.0, 10.0, -5.0],
        price=[220.0, 220.0, 220.0, 220.0, 220.0, 0.0],
        transaction_value=[22000.0, 44000.0, 11000.0, 2200.0, 2200.0,
                           0.0],
        shares_owned_after=[1000.0] * n,
        is_derivative=[False] * n,
        economic_type=["open_market"] * n,
        signal_type=["purchase"] * 5 + ["sale"],
        holding_change_pct=[0.1] * n,
        disclosure_lag_days=[1, 1, 0, 1, 1, 2],
        accepted_at=pd.to_datetime(
            ["2024-11-01T21:00:00Z", "2024-11-01T23:00:00Z",
             "2024-11-04T15:00:00Z", "2024-11-01T21:00:00Z",
             "2024-11-01T21:00:00Z", None]),
        # knowledge clock: t1 Fri 17:00 EDT (before 17:30 cutoff),
        # t2 Fri 19:00 EDT (deferred to Monday 09:30 EST), t3 knows
        # before its event_date, t5 has no knowledge clock at all,
        # t6 is the kept-anomalies row (no ticker / accepted_at,
        # negative shares, estimated knowledge).
        knowledge_date=pd.to_datetime(
            ["2024-11-01T21:00:00Z", "2024-11-01T23:00:00Z",
             "2024-11-04T15:00:00Z", "2024-11-01T21:00:00Z", None,
             "2024-11-01T15:00:00Z"]),
        knowledge_date_source=["edgar_acceptance_datetime"] * 5
        + ["filing_date_eod_fallback"],
        knowledge_estimated=[False] * 5 + [True],
        revision=[1] * n,
        supersedes_transaction_id=[None] * n,
        superseded_by=[None] * n,
        amendment_status=["original"] * n,
        form_type=["4"] * n,
        filing_date=pd.to_datetime(
            ["2024-11-01", "2024-11-01", "2024-11-04", "2024-11-01",
             "2024-11-01", "2024-11-01"]).date,
    ))


@pytest.fixture()
def root(tmp_path):
    _write_raw(str(tmp_path),
               f"company-fundamentals/{ziplime.FUND_REV}/data/facts/"
               "knowledge_quarter=2024q4/part-00000.parquet",
               facts_raw())
    _write_raw(str(tmp_path),
               f"institutional-portfolio-13f/{ziplime.F13_REV}/data/"
               "holdings/knowledge_year=2024/part-0000.parquet",
               holdings_raw())
    _write_raw(str(tmp_path),
               f"insider-trading/{ziplime.INSIDER_REV}/data/"
               "transactions/knowledge_year=2024/knowledge_month=11/"
               "part-00000.parquet",
               insider_raw())
    return str(tmp_path)


def test_facts_pipeline_quarantine_and_clock(root):
    report = ziplime.run_table(root, "fundamentals_facts", CORPUS)
    assert report.rows_in == 5
    assert report.rows_curated == 3
    assert report.rows_quarantined == 2
    assert report.quarantine_reasons == {
        "value_null": 1, "period_after_acceptance": 1}
    assert report.passed, [(c.name, c.detail) for c in report.checks]

    curated = pd.read_parquet(os.path.join(
        root, "warehouse/curated/fundamentals_facts"))
    assert check_schema(curated, ziplime.FACTS_CONTRACT).passed
    rev = curated[curated.tag == "Revenues"].iloc[0]
    # before 17:30 ET: market clock = acceptance
    assert rev.market_available_at == pd.Timestamp(
        "2024-11-01T21:00:00Z")
    assets = curated[curated.tag == "Assets"].iloc[0]
    # after 17:30 ET Friday -> Monday 09:30 EST
    assert assets.market_available_at == pd.Timestamp(
        "2024-11-04T14:30:00Z")
    assert (curated.corpus_available_at
            == pd.Timestamp(CORPUS)).all()
    assert set(curated.licence_class) == {"green"}


def test_facts_pit_asof_visibility(root):
    ziplime.run_table(root, "fundamentals_facts", CORPUS)
    curated = pd.read_parquet(os.path.join(
        root, "warehouse/curated/fundamentals_facts"))
    # Sunday decision: deferred Assets row not yet visible
    visible = pit_asof(curated, ziplime.FACTS_CONTRACT,
                       pd.Timestamp("2024-11-03T00:00:00Z"),
                       ["cik", "tag", "period_end", "quarters"])
    assert set(visible.tag) == {"Revenues", "NetIncomeLoss"}
    # Tuesday decision: all three visible
    visible = pit_asof(curated, ziplime.FACTS_CONTRACT,
                       pd.Timestamp("2024-11-05T00:00:00Z"),
                       ["cik", "tag", "period_end", "quarters"])
    assert set(visible.tag) == {"Revenues", "NetIncomeLoss", "Assets"}


def test_holdings_pipeline(root):
    report = ziplime.run_table(root, "holdings_13f", CORPUS)
    assert report.rows_in == 3
    assert report.rows_curated == 1
    assert report.quarantine_reasons == {
        "bad_cusip": 1, "negative_value": 1}
    assert report.passed, [(c.name, c.detail) for c in report.checks]
    curated = pd.read_parquet(os.path.join(
        root, "warehouse/curated/holdings_13f"))
    assert check_schema(curated, ziplime.HOLDINGS_CONTRACT).passed
    row = curated.iloc[0]
    assert row.ticker == "AAPL"  # normalized
    assert row.event_time == pd.Timestamp("2024-09-30", tz="UTC")
    assert row.market_available_at == row.accepted_at
    assert report.coverage["distinct_manager_cik"] == 1
    assert report.coverage["knowledge_estimated_rate"] == 1.0


def test_insider_pipeline_quarantine_and_clock(root):
    report = ziplime.run_table(root, "insider_transactions", CORPUS)
    assert report.rows_in == 6
    assert report.rows_curated == 3
    assert report.rows_quarantined == 3
    assert report.quarantine_reasons == {
        "knowledge_before_event": 1, "bad_issuer_cik": 1,
        "knowledge_date_null": 1}
    assert report.passed, [(c.name, c.detail) for c in report.checks]

    curated = pd.read_parquet(os.path.join(
        root, "warehouse/curated/insider_transactions"))
    assert check_schema(curated, ziplime.INSIDER_CONTRACT).passed
    by_id = curated.set_index("transaction_id")
    # knowledge before 17:30 ET: market clock = knowledge_date
    assert by_id.loc["t1", "market_available_at"] == pd.Timestamp(
        "2024-11-01T21:00:00Z")
    assert by_id.loc["t1", "event_time"] == pd.Timestamp(
        "2024-10-31", tz="UTC")
    assert by_id.loc["t1", "ticker"] == "AAPL"  # normalized
    # knowledge after 17:30 ET Friday -> Monday 09:30 EST
    assert by_id.loc["t2", "market_available_at"] == pd.Timestamp(
        "2024-11-04T14:30:00Z")
    # kept anomalies: NULL ticker / accepted_at, negative shares
    t6 = by_id.loc["t6"]
    assert pd.isna(t6.ticker) and t6.shares == -5.0
    assert bool(t6.knowledge_estimated)
    assert report.coverage["distinct_issuer_cik"] == 1
    assert report.coverage["distinct_insider_cik"] == 1
    assert report.coverage["knowledge_estimated_rate"] == \
        round(1 / 3, 6)
    assert report.coverage["anomaly_counts"]["negative_shares"] == 1
    assert report.coverage["anomaly_counts"]["ticker_null"] == 1
    assert report.coverage["anomaly_counts"]["accepted_at_null"] == 1
    assert report.coverage["transaction_code_top"] == {"P": 2, "S": 1}


def test_insider_pit_asof_visibility(root):
    ziplime.run_table(root, "insider_transactions", CORPUS)
    curated = pd.read_parquet(os.path.join(
        root, "warehouse/curated/insider_transactions"))
    # Sunday decision: deferred t2 not yet visible
    visible = pit_asof(curated, ziplime.INSIDER_CONTRACT,
                       pd.Timestamp("2024-11-03T00:00:00Z"),
                       ["transaction_id", "revision"])
    assert set(visible.transaction_id) == {"t1", "t6"}
    # Tuesday decision: all three curated rows visible
    visible = pit_asof(curated, ziplime.INSIDER_CONTRACT,
                       pd.Timestamp("2024-11-05T00:00:00Z"),
                       ["transaction_id", "revision"])
    assert set(visible.transaction_id) == {"t1", "t2", "t6"}


def test_market_clock_weekend_deferral():
    con = duckdb.connect()
    # Saturday 2024-11-02 15:00Z = 11:00 EDT -> Monday 09:30 EST
    out = con.execute(f"""
        SELECT ({ziplime._MARKET_CLOCK}) FROM (
          SELECT TIMESTAMPTZ '2024-11-02T15:00:00Z' AS accepted_at)
    """).fetchone()[0]
    assert pd.Timestamp(out) == pd.Timestamp("2024-11-04T14:30:00Z")
