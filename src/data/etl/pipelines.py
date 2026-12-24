"""Dataset cleaning pipelines: raw snapshot -> curated + quarantine.

Each pipeline returns (curated, quarantine, ValidationReport) and never
mutates raw. Dirt handled here is documented per dataset in
data-etl-architecture.md section 7 (observed on real snapshots).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .clean import add_lineage, normalize_ticker, sentinel_to_nan
from .contracts import LINEAGE_COLUMNS, ColumnSpec, TableContract
from .validate import (ValidationReport, check_pit, check_primary_key,
                       check_schema, coverage_report, split_quarantine)

ETL_VERSION = "etl-0.1.0"


def _contract(name: str, cols: list[ColumnSpec], pk: tuple[str, ...],
              licence: str, source: str) -> TableContract:
    return TableContract(name=name, version=1,
                         columns=tuple(cols) + LINEAGE_COLUMNS,
                         primary_key=pk, licence_class=licence, source=source)


def _finish(df: pd.DataFrame, reasons: pd.Series, contract: TableContract,
            rows_in: int, group_col: str | None = None,
            ingest_time: pd.Timestamp | None = None):
    curated, quarantine = split_quarantine(df, reasons)
    report = ValidationReport(
        table=contract.name, rows_in=rows_in,
        rows_curated=len(curated), rows_quarantined=len(quarantine))
    report.checks = [check_schema(curated, contract),
                     check_primary_key(curated, contract),
                     check_pit(curated, contract, ingest_time)]
    report.coverage = coverage_report(curated, group_col)
    if len(quarantine):
        codes = (quarantine["_quarantine_reasons"].str.split(";")
                 .explode().value_counts())
        report.quarantine_reasons = {str(k): int(v) for k, v in codes.items()}
    return curated, quarantine, report


# ---------------------------------------------------------------- FINRA
FINRA_CONTRACT = _contract(
    "finra_short_interest",
    [ColumnSpec("symbol", "string", nullable=False),
     ColumnSpec("issue_name", "string"),
     ColumnSpec("market_class", "string", nullable=False),
     ColumnSpec("is_listed", "bool", nullable=False),
     ColumnSpec("settlement_date", "datetime", nullable=False),
     ColumnSpec("short_interest", "int", nullable=False, unit="shares"),
     ColumnSpec("short_interest_prev", "int", unit="shares"),
     ColumnSpec("avg_daily_volume", "int", unit="shares"),
     ColumnSpec("days_to_cover", "float", unit="days"),
     ColumnSpec("days_to_cover_censored", "bool", nullable=False),
     ColumnSpec("adv_zero", "bool", nullable=False),
     ColumnSpec("change_pct", "float", unit="percent"),
     ColumnSpec("is_revision", "bool", nullable=False),
     ColumnSpec("has_split", "bool", nullable=False)],
    pk=("symbol", "settlement_date", "corpus_available_at"),
    licence="amber", source="FINRA consolidated short interest (vintage)")


def clean_finra(raw: pd.DataFrame, source_revision: str):
    """Dirt observed 2026-11-30 vintage: days_to_cover sentinel 999.99
    (4,482 rows >100), avg_daily_volume=0 for 2,901 illiquid names
    (days_to_cover meaningless), revisionFlag 'R' on 2 rows, split flag
    'S' on 95, empty-string flags instead of nulls, OTC names mixed with
    listed. Market clock: FINRA publishes on the 7th business day after
    settlement (Rule 4560); corpus clock is our fetch time."""
    df = pd.DataFrame()
    df["symbol"] = normalize_ticker(raw["symbolCode"])
    df["issue_name"] = raw["issueName"].astype("string")
    df["market_class"] = raw["marketClassCode"].astype("string")
    df["is_listed"] = (df["market_class"] != "OTC").astype(bool)
    settle = pd.to_datetime(raw["settlementDate"], utc=True)
    df["settlement_date"] = settle
    df["event_time"] = settle
    publish = np.busday_offset(
        settle.dt.tz_localize(None).values.astype("datetime64[D]"),
        7, roll="forward")
    df["market_available_at"] = (pd.to_datetime(publish, utc=True)
                                 + pd.Timedelta(hours=23))  # ~18:00 ET
    df["corpus_available_at"] = pd.to_datetime(
        raw["vintage_fetched_at_utc"], utc=True)
    df["short_interest"] = raw["currentShortPositionQuantity"].astype("Int64")
    df["short_interest_prev"] = raw["previousShortPositionQuantity"].astype("Int64")
    df["avg_daily_volume"] = raw["averageDailyVolumeQuantity"].astype("Int64")
    df["days_to_cover"] = raw["daysToCoverQuantity"].astype(float)
    df = sentinel_to_nan(df, "days_to_cover", [999.99],
                         flag_col="days_to_cover_censored")
    df["adv_zero"] = (df["avg_daily_volume"] == 0).fillna(False).astype(bool)
    df.loc[df["adv_zero"], "days_to_cover"] = np.nan
    df["change_pct"] = raw["changePercent"].astype(float)
    df["is_revision"] = (raw["revisionFlag"].fillna("") == "R").astype(bool)
    df["has_split"] = (raw["stockSplitFlag"].fillna("") == "S").astype(bool)
    df = add_lineage(df, source_dataset="finra_short_interest",
                     source_revision=source_revision,
                     etl_version=ETL_VERSION, licence_class="amber")

    reasons = pd.Series("", index=df.index, dtype=object)
    reasons[df["symbol"].isna()] += "bad_symbol;"
    reasons[df["short_interest"].fillna(0) < 0] += "negative_short_interest;"
    reasons[df["avg_daily_volume"].fillna(0) < 0] += "negative_adv;"
    reasons = reasons.str.rstrip(";")
    ingest = df["corpus_available_at"].max()
    return _finish(df, reasons, FINRA_CONTRACT, len(raw),
                   group_col="market_class", ingest_time=ingest)


# ------------------------------------------------------------- estimates
ESTIMATES_CONTRACT = _contract(
    "analyst_estimates_snapshot",
    [ColumnSpec("ticker", "string", nullable=False),
     ColumnSpec("period", "string", nullable=False),
     ColumnSpec("period_end", "datetime"),
     ColumnSpec("eps_avg", "float", unit="USD"),
     ColumnSpec("eps_low", "float", unit="USD"),
     ColumnSpec("eps_high", "float", unit="USD"),
     ColumnSpec("eps_n_analysts", "int"),
     ColumnSpec("rev_avg", "float", unit="USD"),
     ColumnSpec("rev_n_analysts", "int"),
     ColumnSpec("eps_trend_30d_ago", "float", unit="USD"),
     ColumnSpec("rev_up_30d", "int"),
     ColumnSpec("rev_down_30d", "int"),
     ColumnSpec("rec_strong_buy", "int"),
     ColumnSpec("rec_buy", "int"),
     ColumnSpec("rec_hold", "int"),
     ColumnSpec("rec_sell", "int"),
     ColumnSpec("rec_strong_sell", "int")],
    pk=("ticker", "period", "corpus_available_at"),
    licence="amber", source="Yahoo quoteSummary weekly snapshot (self-use)")


def clean_estimates(raw: pd.DataFrame, source_revision: str):
    """Dirt observed 2026-12-24 snapshot: rev_up/down_90d 100% null
    (source does not provide; dropped from curated, recorded in report
    coverage of raw), eps_low>eps_high on 2 rows, rev_avg<=0 on 6,
    period_end null on 4, analyst counts as float. Snapshot time is both
    clocks: consensus as known at fetch; no historical backfill claim."""
    snap = pd.to_datetime(raw["snapshot_ts"], utc=True)
    df = pd.DataFrame()
    df["ticker"] = normalize_ticker(raw["ticker"])
    df["period"] = raw["period"].astype("string")
    df["period_end"] = pd.to_datetime(raw["period_end"], utc=True,
                                      errors="coerce")
    for c in ["eps_avg", "eps_low", "eps_high", "eps_trend_30d_ago"]:
        df[c] = raw[c].astype(float)
    df["rev_avg"] = raw["rev_avg"].astype(float)
    for c in ["eps_n_analysts", "rev_n_analysts", "rev_up_30d",
              "rev_down_30d", "rec_strong_buy", "rec_buy", "rec_hold",
              "rec_sell", "rec_strong_sell"]:
        df[c] = pd.array(raw[c], dtype="Int64")
    df["event_time"] = snap
    df["market_available_at"] = snap
    df["corpus_available_at"] = snap
    df = add_lineage(df, source_dataset="analyst_estimates_snapshot",
                     source_revision=source_revision,
                     etl_version=ETL_VERSION, licence_class="amber")

    reasons = pd.Series("", index=df.index, dtype=object)
    reasons[df["ticker"].isna()] += "bad_ticker;"
    reasons[(df["eps_low"] > df["eps_high"]).fillna(False)] += "eps_range_inverted;"
    reasons[(df["rev_avg"] <= 0).fillna(False)] += "nonpositive_revenue_consensus;"
    reasons = reasons.str.rstrip(";")
    return _finish(df, reasons, ESTIMATES_CONTRACT, len(raw),
                   group_col="period", ingest_time=snap.max())


# ------------------------------------------------------- security master
SECURITY_MASTER_CONTRACT = _contract(
    "security_master_issuers",
    [ColumnSpec("cik", "string", nullable=False),
     ColumnSpec("name", "string"),
     ColumnSpec("primary_ticker", "string"),
     ColumnSpec("has_ticker", "bool", nullable=False),
     ColumnSpec("exchange", "string"),
     ColumnSpec("sic", "string"),
     ColumnSpec("is_active", "bool", nullable=False),
     ColumnSpec("first_seen", "datetime"),
     ColumnSpec("last_seen", "datetime"),
     ColumnSpec("filings_observed", "int")],
    pk=("cik", "corpus_available_at"),
    licence="green", source="ZipLime security-master (Apache-2.0)")


def clean_security_master(raw: pd.DataFrame, source_revision: str,
                          corpus_available_at: pd.Timestamp):
    """Dirt observed pin 3b922e65: primary_ticker missing 4,530/23,668
    (funds/trusts/never-traded filers), exchange missing 15,765 (only
    current snapshot, no history), sic missing 6,740, ticker_changes
    null exactly where ticker missing. Issuers table is a current-state
    snapshot: event_time=last_seen, market clock = corpus clock; PIT
    ticker history must come from identifiers/pit tables, not here."""
    df = pd.DataFrame()
    df["cik"] = raw["cik"].astype("string").str.zfill(10)
    df["name"] = raw["name"].astype("string")
    df["primary_ticker"] = normalize_ticker(raw["primary_ticker"])
    df["has_ticker"] = df["primary_ticker"].notna().astype(bool)
    df["exchange"] = raw["exchange"].astype("string")
    df["sic"] = raw["sic"].astype("string")
    df["is_active"] = raw["is_active"].fillna(False).astype(bool)
    df["first_seen"] = pd.to_datetime(raw["first_seen"], utc=True,
                                      errors="coerce")
    df["last_seen"] = pd.to_datetime(raw["last_seen"], utc=True,
                                     errors="coerce")
    df["filings_observed"] = pd.array(raw["filings_observed"], dtype="Int64")
    df["event_time"] = df["last_seen"].fillna(corpus_available_at)
    df["market_available_at"] = corpus_available_at
    df["corpus_available_at"] = corpus_available_at
    df = add_lineage(df, source_dataset="ziplime_security_master",
                     source_revision=source_revision,
                     etl_version=ETL_VERSION, licence_class="green")

    reasons = pd.Series("", index=df.index, dtype=object)
    reasons[df["cik"].isna() | (df["cik"].str.len() != 10)] += "bad_cik;"
    reasons[df.duplicated("cik", keep=False)] += "duplicate_cik;"
    reasons = reasons.str.rstrip(";")
    return _finish(df, reasons, SECURITY_MASTER_CONTRACT, len(raw),
                   group_col="exchange", ingest_time=corpus_available_at)
