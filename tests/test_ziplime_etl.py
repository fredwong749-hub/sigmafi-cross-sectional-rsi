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


def test_market_clock_weekend_deferral():
    con = duckdb.connect()
    # Saturday 2024-11-02 15:00Z = 11:00 EDT -> Monday 09:30 EST
    out = con.execute(f"""
        SELECT ({ziplime._MARKET_CLOCK}) FROM (
          SELECT TIMESTAMPTZ '2024-11-02T15:00:00Z' AS accepted_at)
    """).fetchone()[0]
    assert pd.Timestamp(out) == pd.Timestamp("2024-11-04T14:30:00Z")
