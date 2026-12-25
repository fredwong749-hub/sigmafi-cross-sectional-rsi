"""ZipLime fundamentals + 13F pipelines: raw -> staging -> curated PIT.

Scale forces a different shape from pipelines.py (in-memory pandas):
facts 99.5M rows, 13F holdings 128.3M rows on a 7GB VM. This module
streams one raw partition at a time through DuckDB:

  raw parquet partition
    -> staging parquet (typed, dual-clock lineage, _quarantine_reasons)
    -> curated parquet (clean rows only, partitioned by knowledge year)
    -> quarantine parquet (dirty rows + reason codes)

Contracts and gates are the same TableContract / ValidationReport
machinery as the small pipelines; gate checks that need whole-table
scans (PK uniqueness, PIT) run as DuckDB aggregates over staging, and
pit_asof() compatibility is exercised on curated samples in tests.

Dual-clock rules (data-etl-architecture.md section 3):
- fundamentals: event_time = period_end; market_available_at = EDGAR
  accepted_at, deferred past 17:30 ET to next business day 09:30 ET
  (conservative: an after-hours filing is not tradeable that evening
  for a weekly decision made on the close).
- 13F: event_time = period_of_report (quarter end);
  market_available_at = accepted_at as delivered. 92.7% of holdings
  rows carry knowledge_estimated=true (filing-date EOD fallback,
  <=1 day late, PIT-safe direction); the flag is preserved per row.
- insider (Form 4): event_time = event_date; market_available_at =
  knowledge_date -- ZipLime's EDGAR acceptance-equivalent clock for
  the filing (knowledge_date_source flags the 41 filing-date EOD
  fallback rows, knowledge_estimated=true) -- deferred by the same
  17:30 ET / weekend market clock as accepted_at. The delivered
  accepted_at column is preserved as its own column (NULL on those
  41 fallback rows). The transactions/ tree is the main table; the
  pit/ Delta Lake export is not used.
- corpus_available_at = pinned-snapshot download time from the
  warehouse manifest, identical for every row of the vintage.

Dirt observed on the pinned revisions (2026-12-24 audit + profile):
- facts: value NULL 2.85M (footnote-only facts), period_end years
  1011..2923 (6,454 rows period_end after acceptance), 10.5M
  non-standard-taxonomy facts (kept, flagged is_standard_taxonomy).
- concepts (ZipLime derived): period_end stops at 2021 -- the derived
  table is stale for recent periods; facts is the primary source.
  Curated anyway with the staleness recorded in the report.
- 13F holdings: issuer_cik NULL 18.2% (kept, entity resolution is a
  separate channel), ticker NULL 3.6%, malformed CUSIP 185K rows,
  value units unknown 14K rows, match_confidence none/low kept+flagged.
- insider transactions (pin 56fc3c1d, 10,011,767 rows measured
  2026-12-24): knowledge_date NULL 0, bad issuer_cik 0,
  transaction_id NULL 0; event_date/transaction_date NULL 258 rows
  (quarantined event_date_null); knowledge_date < event_date 2,650
  rows (quarantined knowledge_before_event -- judged against
  event_date, not transaction_date midnight, to avoid date-boundary
  false positives); ticker NULL 55,850 (kept, ticker is not a key);
  accepted_at NULL 41 (= the knowledge_estimated EOD-fallback rows);
  shares/price negative 0 measured, zero shares 26,595 / zero price
  1,359,339 (kept, counted in report coverage anomalies only).
"""
from __future__ import annotations

import glob
import json
import os
import re

import duckdb
import pandas as pd

from .contracts import LINEAGE_COLUMNS, ColumnSpec, TableContract
from .validate import CheckResult, ValidationReport

ETL_VERSION = "etl-0.3.0"  # 0.3.0: insider_transactions table added.
# 0.2.1: pin DuckDB session TimeZone='UTC' in _connect (0.2.0 casts of
# naive timestamps followed the host timezone; rows stamped 0.2.0 from
# a non-UTC host carry shifted event_time / accepted_at and must be
# re-run, not patched in place)
LICENCE = "green"  # ZipLime Apache-2.0, SEC public filings

FUND_REV = "33eee0de"
F13_REV = "ffac5124"
INSIDER_REV = "56fc3c1d"


def _contract(name, cols, pk, source, notes=""):
    return TableContract(name=name, version=1,
                         columns=tuple(cols) + LINEAGE_COLUMNS,
                         primary_key=pk, licence_class=LICENCE,
                         source=source, notes=notes)


FACTS_CONTRACT = _contract(
    "fundamentals_facts",
    [ColumnSpec("cik", "string", nullable=False),
     ColumnSpec("accession_number", "string", nullable=False),
     ColumnSpec("tag", "string", nullable=False),
     ColumnSpec("taxonomy", "string"),
     ColumnSpec("is_standard_taxonomy", "bool", nullable=False),
     ColumnSpec("period_end", "datetime", nullable=False),
     ColumnSpec("quarters", "int", nullable=False),
     ColumnSpec("period_kind", "string"),
     ColumnSpec("period_end_quality", "string"),
     ColumnSpec("unit", "string"),
     ColumnSpec("value", "float", nullable=False),
     ColumnSpec("form", "string"),
     ColumnSpec("fiscal_year", "int"),
     ColumnSpec("fiscal_period", "string"),
     ColumnSpec("filed_date", "datetime"),
     ColumnSpec("accepted_at", "datetime", nullable=False)],
    pk=("cik", "accession_number", "tag", "period_end", "quarters",
        "unit", "corpus_available_at"),
    source="ZipLime/company-fundamentals facts (Apache-2.0)")

CONCEPTS_CONTRACT = _contract(
    "fundamentals_concepts",
    [ColumnSpec("cik", "string", nullable=False),
     ColumnSpec("accession_number", "string", nullable=False),
     ColumnSpec("concept", "string", nullable=False),
     ColumnSpec("statement", "string"),
     ColumnSpec("period_end", "datetime", nullable=False),
     ColumnSpec("quarters", "int", nullable=False),
     ColumnSpec("period_kind", "string"),
     ColumnSpec("value", "float", nullable=False),
     ColumnSpec("currency", "string"),
     ColumnSpec("source_tag", "string"),
     ColumnSpec("tag_priority", "int"),
     ColumnSpec("candidate_tags", "int"),
     ColumnSpec("form", "string"),
     ColumnSpec("fiscal_year", "int"),
     ColumnSpec("fiscal_period", "string"),
     ColumnSpec("filed_date", "datetime"),
     ColumnSpec("accepted_at", "datetime", nullable=False),
     ColumnSpec("revision", "int")],
    pk=("cik", "accession_number", "concept", "period_end", "quarters",
        "corpus_available_at"),
    source="ZipLime/company-fundamentals fundamentals (Apache-2.0)",
    notes="derived table; period_end coverage stops 2021 at pin "
          "33eee0de -- stale for recent periods, facts is primary")

HOLDINGS_CONTRACT = _contract(
    "holdings_13f",
    [ColumnSpec("holding_id", "string", nullable=False),
     ColumnSpec("accession_number", "string", nullable=False),
     ColumnSpec("manager_cik", "string", nullable=False),
     ColumnSpec("period_of_report", "datetime", nullable=False),
     ColumnSpec("accepted_at", "datetime", nullable=False),
     ColumnSpec("knowledge_estimated", "bool", nullable=False),
     ColumnSpec("issuer_name", "string"),
     ColumnSpec("title_of_class", "string"),
     ColumnSpec("cusip", "string", nullable=False),
     ColumnSpec("figi", "string"),
     ColumnSpec("ticker", "string"),
     ColumnSpec("issuer_cik", "string"),
     ColumnSpec("match_confidence", "string"),
     ColumnSpec("value_usd", "float", nullable=False, unit="USD"),
     ColumnSpec("value_flagged", "bool", nullable=False),
     ColumnSpec("shares_or_principal", "float"),
     ColumnSpec("shares_or_principal_type", "string"),
     ColumnSpec("put_call", "string"),
     ColumnSpec("investment_discretion", "string"),
     ColumnSpec("voting_sole", "float"),
     ColumnSpec("voting_shared", "float"),
     ColumnSpec("voting_none", "float")],
    pk=("holding_id", "corpus_available_at"),
    source="ZipLime/institutional-portfolio-13f holdings (Apache-2.0)")

FILINGS13_CONTRACT = _contract(
    "filings_13f",
    [ColumnSpec("accession_number", "string", nullable=False),
     ColumnSpec("form_type", "string"),
     ColumnSpec("manager_cik", "string", nullable=False),
     ColumnSpec("manager_name", "string"),
     ColumnSpec("period_of_report", "datetime", nullable=False),
     ColumnSpec("filing_date", "datetime"),
     ColumnSpec("accepted_at", "datetime", nullable=False),
     ColumnSpec("accepted_at_source", "string"),
     ColumnSpec("knowledge_estimated", "bool", nullable=False),
     ColumnSpec("is_amendment", "bool", nullable=False),
     ColumnSpec("amendment_type", "string"),
     ColumnSpec("is_confidential_omitted", "bool"),
     ColumnSpec("table_entry_total", "int"),
     ColumnSpec("table_value_total", "float", unit="USD"),
     ColumnSpec("rows_parsed", "int"),
     ColumnSpec("control_totals_match", "bool"),
     ColumnSpec("parse_status", "string")],
    pk=("accession_number", "corpus_available_at"),
    source="ZipLime/institutional-portfolio-13f filings (Apache-2.0)")

INSIDER_CONTRACT = _contract(
    "insider_transactions",
    [ColumnSpec("id", "string"),
     ColumnSpec("transaction_id", "string", nullable=False),
     ColumnSpec("logical_transaction_id", "string"),
     ColumnSpec("accession_number", "string", nullable=False),
     ColumnSpec("issuer_cik", "string", nullable=False),
     ColumnSpec("ticker", "string"),
     ColumnSpec("insider_cik", "string"),
     ColumnSpec("insider_name", "string"),
     ColumnSpec("is_director", "bool"),
     ColumnSpec("is_officer", "bool"),
     ColumnSpec("is_ten_percent_owner", "bool"),
     ColumnSpec("primary_role", "string"),
     ColumnSpec("transaction_date", "datetime"),
     ColumnSpec("event_date", "datetime", nullable=False),
     ColumnSpec("transaction_code", "string"),
     ColumnSpec("acquired_disposed", "string"),
     ColumnSpec("shares", "float"),
     ColumnSpec("price", "float"),
     ColumnSpec("transaction_value", "float"),
     ColumnSpec("shares_owned_after", "float"),
     ColumnSpec("is_derivative", "bool"),
     ColumnSpec("economic_type", "string"),
     ColumnSpec("signal_type", "string"),
     ColumnSpec("holding_change_pct", "float"),
     ColumnSpec("disclosure_lag_days", "int"),
     ColumnSpec("accepted_at", "datetime"),
     ColumnSpec("knowledge_date", "datetime", nullable=False),
     ColumnSpec("knowledge_date_source", "string"),
     ColumnSpec("knowledge_estimated", "bool", nullable=False),
     ColumnSpec("revision", "int", nullable=False),
     ColumnSpec("supersedes_transaction_id", "string"),
     ColumnSpec("superseded_by", "string"),
     ColumnSpec("amendment_status", "string"),
     ColumnSpec("form_type", "string"),
     ColumnSpec("filing_date", "datetime")],
    # revision is part of the key: an amended Form 4 re-states the
    # same transaction_id at a higher revision (supersedes /
    # superseded_by chain), and every version must coexist so
    # pit_asof() can pick the version visible at decision time;
    # corpus_available_at separates the same revision re-ingested
    # from a later vintage, as in the other four tables.
    pk=("transaction_id", "revision", "corpus_available_at"),
    source="ZipLime/insider-trading transactions (Apache-2.0)",
    notes="PIT clock is knowledge_date (EDGAR acceptance-equivalent); "
          "the pit/ Delta Lake export in the same dataset is unused")

CONTRACTS = {c.name: c for c in (FACTS_CONTRACT, CONCEPTS_CONTRACT,
                                 HOLDINGS_CONTRACT, FILINGS13_CONTRACT,
                                 INSIDER_CONTRACT)}

# market clock for SEC acceptance: defer >17:30 ET to next business
# day 09:30 ET. DuckDB timezone conversion handles DST.
_MARKET_CLOCK = """
CASE
  WHEN (accepted_at AT TIME ZONE 'America/New_York')::TIME
       > TIME '17:30:00'
  THEN (date_trunc('day', accepted_at AT TIME ZONE 'America/New_York')
        + (CASE WHEN extract(dow FROM accepted_at
                      AT TIME ZONE 'America/New_York') = 5
                THEN INTERVAL '3 days' ELSE INTERVAL '1 day' END)
        + INTERVAL '9 hours 30 minutes')
       AT TIME ZONE 'America/New_York'
  ELSE accepted_at
END
"""
# weekend acceptance also defers: Sat/Sun -> Monday 09:30 ET. EDGAR
# accepts weekend filings; they are not tradeable until Monday open.
_MARKET_CLOCK = f"""
CASE
  WHEN extract(dow FROM accepted_at AT TIME ZONE 'America/New_York')
       IN (0, 6)
  THEN (date_trunc('day', accepted_at AT TIME ZONE 'America/New_York')
        + (CASE WHEN extract(dow FROM accepted_at
                      AT TIME ZONE 'America/New_York') = 6
                THEN INTERVAL '2 days' ELSE INTERVAL '1 day' END)
        + INTERVAL '9 hours 30 minutes')
       AT TIME ZONE 'America/New_York'
  ELSE ({_MARKET_CLOCK})
END
"""


# Insider variant of the market clock: _MARKET_CLOCK is written
# against a column named accepted_at, but for Form 4 rows the
# acceptance-equivalent PIT clock is knowledge_date (same semantics:
# the moment EDGAR accepted the filing and the market could first
# know it). Substituting the column name reuses the exact deferral
# logic; the delivered accepted_at column cannot be aliased over
# because it is preserved as its own (nullable) column in staging.
_MARKET_CLOCK_KNOWLEDGE = _MARKET_CLOCK.replace(
    "accepted_at", "knowledge_date")


def _reasons_sql(pairs: list[tuple[str, str]]) -> str:
    """pairs: (condition_sql, reason_code) -> ';'-joined codes or ''."""
    parts = [f"CASE WHEN {cond} THEN '{code};' ELSE '' END"
             for cond, code in pairs]
    return "rtrim(" + " || ".join(parts) + ", ';')"


def facts_staging_sql(src_glob: str, corpus_ts: str) -> str:
    reasons = _reasons_sql([
        ("value IS NULL", "value_null"),
        ("cik IS NULL OR length(cik) <> 10", "bad_cik"),
        ("period_end < DATE '1990-01-01'", "period_end_out_of_range"),
        ("period_end > accepted_at::DATE", "period_after_acceptance"),
        ("tag IS NULL OR tag = ''", "bad_tag"),
    ])
    return f"""
    SELECT cik, accession_number, tag, taxonomy,
      coalesce(is_standard_taxonomy, false) AS is_standard_taxonomy,
      period_end::TIMESTAMPTZ AS period_end, quarters, period_kind,
      period_end_quality, unit, value, form, fiscal_year,
      fiscal_period, filed_date::TIMESTAMPTZ AS filed_date,
      accepted_at::TIMESTAMPTZ AS accepted_at,
      period_end::TIMESTAMPTZ AS event_time,
      ({_MARKET_CLOCK})::TIMESTAMPTZ AS market_available_at,
      TIMESTAMPTZ '{corpus_ts}' AS corpus_available_at,
      'ziplime_company_fundamentals_facts' AS source_dataset,
      '{FUND_REV}' AS source_revision, '{ETL_VERSION}' AS etl_version,
      '{LICENCE}' AS licence_class,
      {reasons} AS _quarantine_reasons
    FROM read_parquet('{src_glob}', hive_partitioning=false)
    """


def concepts_staging_sql(src_glob: str, corpus_ts: str) -> str:
    reasons = _reasons_sql([
        ("value IS NULL", "value_null"),
        ("cik IS NULL OR length(cik) <> 10", "bad_cik"),
        ("period_end < DATE '1990-01-01'", "period_end_out_of_range"),
        ("period_end > accepted_at::DATE", "period_after_acceptance"),
        ("concept IS NULL OR concept = ''", "bad_concept"),
    ])
    return f"""
    SELECT cik, accession_number, concept, statement,
      period_end::TIMESTAMPTZ AS period_end, quarters, period_kind,
      value, currency, source_tag, tag_priority, candidate_tags, form,
      fiscal_year, fiscal_period, filed_date::TIMESTAMPTZ AS filed_date,
      accepted_at::TIMESTAMPTZ AS accepted_at, revision,
      period_end::TIMESTAMPTZ AS event_time,
      ({_MARKET_CLOCK})::TIMESTAMPTZ AS market_available_at,
      TIMESTAMPTZ '{corpus_ts}' AS corpus_available_at,
      'ziplime_company_fundamentals_concepts' AS source_dataset,
      '{FUND_REV}' AS source_revision, '{ETL_VERSION}' AS etl_version,
      '{LICENCE}' AS licence_class,
      {reasons} AS _quarantine_reasons
    FROM read_parquet('{src_glob}', hive_partitioning=false)
    """


def holdings_staging_sql(src_glob: str, corpus_ts: str) -> str:
    reasons = _reasons_sql([
        ("cusip IS NULL OR length(cusip) <> 9", "bad_cusip"),
        ("value_usd IS NULL", "value_null"),
        ("value_usd < 0", "negative_value"),
        ("shares_or_principal < 0", "negative_shares"),
        ("value_reported_units = 'unknown'", "value_units_unknown"),
        ("manager_cik IS NULL OR length(manager_cik) <> 10",
         "bad_manager_cik"),
        ("period_of_report >= accepted_at::DATE",
         "period_not_before_acceptance"),
    ])
    return f"""
    SELECT holding_id, accession_number, manager_cik,
      period_of_report::TIMESTAMPTZ AS period_of_report,
      accepted_at::TIMESTAMPTZ AS accepted_at,
      coalesce(knowledge_estimated, true) AS knowledge_estimated,
      issuer_name, title_of_class, cusip, figi,
      upper(trim(ticker)) AS ticker, issuer_cik, match_confidence,
      value_usd, coalesce(value_flagged, false) AS value_flagged,
      shares_or_principal, shares_or_principal_type, put_call,
      investment_discretion, voting_sole, voting_shared, voting_none,
      period_of_report::TIMESTAMPTZ AS event_time,
      accepted_at::TIMESTAMPTZ AS market_available_at,
      TIMESTAMPTZ '{corpus_ts}' AS corpus_available_at,
      'ziplime_13f_holdings' AS source_dataset,
      '{F13_REV}' AS source_revision, '{ETL_VERSION}' AS etl_version,
      '{LICENCE}' AS licence_class,
      {reasons} AS _quarantine_reasons
    FROM read_parquet('{src_glob}', hive_partitioning=false)
    """


def filings13_staging_sql(src_glob: str, corpus_ts: str) -> str:
    reasons = _reasons_sql([
        ("manager_cik IS NULL OR length(manager_cik) <> 10",
         "bad_manager_cik"),
        ("parse_status <> 'ok'", "parse_not_ok"),
        ("period_of_report >= accepted_at::DATE",
         "period_not_before_acceptance"),
    ])
    return f"""
    SELECT accession_number, form_type, manager_cik, manager_name,
      period_of_report::TIMESTAMPTZ AS period_of_report,
      filing_date::TIMESTAMPTZ AS filing_date,
      accepted_at::TIMESTAMPTZ AS accepted_at,
      accepted_at_source,
      coalesce(knowledge_estimated, true) AS knowledge_estimated,
      coalesce(is_amendment, false) AS is_amendment, amendment_type,
      is_confidential_omitted, table_entry_total, table_value_total,
      rows_parsed, control_totals_match, parse_status,
      period_of_report::TIMESTAMPTZ AS event_time,
      accepted_at::TIMESTAMPTZ AS market_available_at,
      TIMESTAMPTZ '{corpus_ts}' AS corpus_available_at,
      'ziplime_13f_filings' AS source_dataset,
      '{F13_REV}' AS source_revision, '{ETL_VERSION}' AS etl_version,
      '{LICENCE}' AS licence_class,
      {reasons} AS _quarantine_reasons
    FROM read_parquet('{src_glob}', hive_partitioning=false)
    """


def insider_staging_sql(src_glob: str, corpus_ts: str) -> str:
    """Form 4 transactions staging.

    Dual clock: event_time = event_date; market_available_at =
    knowledge_date run through the market-clock deferral (see
    _MARKET_CLOCK_KNOWLEDGE: knowledge_date is the acceptance-
    equivalent clock for this table, so it -- not the nullable
    delivered accepted_at -- drives PIT visibility).

    Quarantine is limited to broken keys / clocks: NULL
    transaction_id, bad issuer_cik, NULL knowledge_date, NULL
    event_date, and knowledge_before_event judged against
    event_date (comparing against transaction_date cast to midnight
    UTC flags 2,650 rows, some of them date-boundary artifacts;
    event_date is the event the knowledge clock must not precede).
    Everything else anomalous -- NULL ticker (55,850 rows; ticker is
    not a key), NULL accepted_at (41 EOD-fallback rows), zero or
    negative shares/price -- is kept and only counted in the report
    coverage anomalies.
    """
    reasons = _reasons_sql([
        ("transaction_id IS NULL", "transaction_id_null"),
        ("issuer_cik IS NULL OR length(issuer_cik) <> 10",
         "bad_issuer_cik"),
        ("knowledge_date IS NULL", "knowledge_date_null"),
        ("event_date IS NULL", "event_date_null"),
        ("knowledge_date < event_date::TIMESTAMPTZ",
         "knowledge_before_event"),
    ])
    return f"""
    SELECT id, transaction_id, logical_transaction_id,
      accession_number, issuer_cik, upper(trim(ticker)) AS ticker,
      insider_cik, insider_name, is_director, is_officer,
      is_ten_percent_owner, primary_role,
      transaction_date::TIMESTAMPTZ AS transaction_date,
      event_date::TIMESTAMPTZ AS event_date,
      transaction_code, acquired_disposed, shares, price,
      transaction_value, shares_owned_after, is_derivative,
      economic_type, signal_type, holding_change_pct,
      disclosure_lag_days,
      accepted_at::TIMESTAMPTZ AS accepted_at,
      knowledge_date::TIMESTAMPTZ AS knowledge_date,
      knowledge_date_source,
      coalesce(knowledge_estimated, true) AS knowledge_estimated,
      revision, supersedes_transaction_id, superseded_by,
      amendment_status, form_type,
      filing_date::TIMESTAMPTZ AS filing_date,
      event_date::TIMESTAMPTZ AS event_time,
      ({_MARKET_CLOCK_KNOWLEDGE})::TIMESTAMPTZ
        AS market_available_at,
      TIMESTAMPTZ '{corpus_ts}' AS corpus_available_at,
      'ziplime_insider_transactions' AS source_dataset,
      '{INSIDER_REV}' AS source_revision,
      '{ETL_VERSION}' AS etl_version, '{LICENCE}' AS licence_class,
      {reasons} AS _quarantine_reasons
    FROM read_parquet('{src_glob}', hive_partitioning=false)
    """


# table -> (raw relative glob under warehouse/raw/ziplime, sql builder,
#           curated partition expression)
TABLES = {
    "fundamentals_facts": (
        f"company-fundamentals/{FUND_REV}/data/facts/*/*.parquet",
        facts_staging_sql, "year(market_available_at)"),
    "fundamentals_concepts": (
        f"company-fundamentals/{FUND_REV}/data/fundamentals/*/*.parquet",
        concepts_staging_sql, "year(market_available_at)"),
    "holdings_13f": (
        f"institutional-portfolio-13f/{F13_REV}/data/holdings/*/*.parquet",
        holdings_staging_sql, "year(market_available_at)"),
    "filings_13f": (
        f"institutional-portfolio-13f/{F13_REV}/data/filings/*/*.parquet",
        filings13_staging_sql, "year(market_available_at)"),
    "insider_transactions": (
        f"insider-trading/{INSIDER_REV}/data/transactions/"
        "**/*.parquet",
        insider_staging_sql, "year(market_available_at)"),
}


def _connect() -> duckdb.DuckDBPyConnection:
    con = duckdb.connect()
    # TimeZone pinned to UTC: the staging SQL casts naive DATE/TIMESTAMP
    # columns (period_end, period_of_report, accepted_at) to TIMESTAMPTZ,
    # and DuckDB interprets naive values in the session timezone. On a
    # non-UTC host (e.g. America/Mexico_City) every event_time silently
    # shifted +06:00 -- caught by test_holdings_pipeline 2026-12-24.
    # Source timestamps are UTC (EDGAR/ZipLime); never inherit host TZ.
    con.execute("SET memory_limit='4GB'; SET threads=4; "
                "SET preserve_insertion_order=false; "
                "SET TimeZone='UTC'")
    return con


def _copy(con, sql: str, path: str) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    con.execute(f"COPY ({sql}) TO '{path}' "
                f"(FORMAT PARQUET, COMPRESSION ZSTD)")


def run_table(root: str, table: str, corpus_ts: str,
              sample_partitions: int | None = None) -> ValidationReport:
    """Stream raw partitions -> staging -> curated/quarantine.

    Curated/quarantine are partitioned by knowledge year under
    warehouse/{curated,quarantine}/<table>/knowledge_year=YYYY/.
    Staging partitions land in warehouse/staging/<table>/ and are the
    audit trail for the split (kept; delete manually to reclaim disk).
    """
    raw_glob, builder, _ = TABLES[table]
    contract = CONTRACTS[table]
    # recursive=True is required for the insider '**' glob (474 files
    # under knowledge_year=/knowledge_month= two levels deep; without
    # it '**' degrades to a single-level '*' and matches nothing).
    # Verified no side effect on the four existing tables: their
    # '*/*.parquet' patterns contain no '**' and match identical file
    # sets with recursive on or off (facts 71 = 71, 2026-12-24).
    files = sorted(glob.glob(os.path.join(
        root, "warehouse/raw/ziplime", raw_glob), recursive=True))
    if not files:
        raise FileNotFoundError(raw_glob)
    if sample_partitions:
        files = files[-sample_partitions:]
    con = _connect()
    wh = os.path.join(root, "warehouse")
    rows_in = rows_cur = rows_q = 0
    reason_counts: dict[str, int] = {}
    for f in files:
        part = re.sub(r"[^A-Za-z0-9]+", "_",
                      os.path.relpath(f, os.path.join(
                          root, "warehouse/raw/ziplime")))
        staging = os.path.join(wh, "staging", table, part + ".parquet")
        _copy(con, builder(f, corpus_ts), staging)
        stats = con.execute(f"""
            SELECT count(*),
                   count(*) FILTER (_quarantine_reasons = ''),
                   count(*) FILTER (_quarantine_reasons <> '')
            FROM read_parquet('{staging}')""").fetchone()
        rows_in += stats[0]; rows_cur += stats[1]; rows_q += stats[2]
        for code, n in con.execute(f"""
                SELECT unnest(string_split(_quarantine_reasons, ';')),
                       count(*) FROM read_parquet('{staging}')
                WHERE _quarantine_reasons <> '' GROUP BY 1""").fetchall():
            reason_counts[code] = reason_counts.get(code, 0) + n
        # split into curated / quarantine, partitioned by knowledge
        # year in a single COPY pass per layer
        for layer, cond in (("curated", "_quarantine_reasons = ''"),
                            ("quarantine", "_quarantine_reasons <> ''")):
            out_dir = os.path.join(wh, layer, table)
            os.makedirs(out_dir, exist_ok=True)
            cols = ", ".join(contract.column_names)
            extra = (", _quarantine_reasons"
                     if layer == "quarantine" else "")
            con.execute(f"""
                COPY (SELECT {cols}{extra},
                             year(market_available_at)
                               AS knowledge_year
                      FROM read_parquet('{staging}') WHERE {cond})
                TO '{out_dir}'
                (FORMAT PARQUET, COMPRESSION ZSTD,
                 PARTITION_BY (knowledge_year),
                 FILENAME_PATTERN '{part}_{{i}}',
                 OVERWRITE_OR_IGNORE)""")
    report = ValidationReport(table=table, rows_in=rows_in,
                              rows_curated=rows_cur,
                              rows_quarantined=rows_q,
                              quarantine_reasons=reason_counts)
    report.checks = _gate_checks(con, root, table, contract, corpus_ts)
    report.coverage = _coverage(con, root, table, contract)
    os.makedirs(os.path.join(wh, "reports"), exist_ok=True)
    with open(os.path.join(wh, "reports", f"{table}.json"), "w") as fh:
        json.dump(report.to_dict(), fh, indent=1, default=str)
    return report


def _curated_glob(root: str, table: str) -> str:
    return os.path.join(root, "warehouse/curated", table, "**/*.parquet")


def _gate_checks(con, root, table, contract, corpus_ts):
    """Whole-table gates as DuckDB aggregates over curated."""
    g = _curated_glob(root, table)
    src = f"read_parquet('{g}', hive_partitioning=true)"
    # schema: column presence + non-null contract
    cols = [r[0] for r in con.execute(
        f"DESCRIBE SELECT * FROM {src} LIMIT 0").fetchall()]
    missing = [c for c in contract.column_names if c not in cols]
    null_viol = {}
    nn = [spec.name for spec in contract.columns
          if not spec.nullable and spec.name in cols]
    if nn:
        row = con.execute(
            "SELECT " + ", ".join(
                f"count(*) FILTER ({c} IS NULL)" for c in nn)
            + f" FROM {src}").fetchone()
        null_viol = {c: int(n) for c, n in zip(nn, row) if n}
    schema = CheckResult(
        "schema", not missing and not null_viol,
        detail=f"missing={missing} null_violations={null_viol}",
        metrics={"missing": missing, "null_violations": null_viol})
    # primary key uniqueness (multi-version rows differ by corpus clock;
    # within one vintage the key must be unique)
    # duplicates share accession/market year, so check per knowledge
    # year partition: same verdict, bounded memory
    pk = ", ".join(contract.primary_key)
    dup = 0
    year_dirs = sorted(glob.glob(os.path.join(
        root, "warehouse/curated", table, "knowledge_year=*")))
    for yd in year_dirs:
        dup += con.execute(f"""
            SELECT coalesce(sum(c - 1), 0) FROM (
              SELECT count(*) AS c
              FROM read_parquet('{yd}/*.parquet')
              GROUP BY {pk} HAVING count(*) > 1)""").fetchone()[0]
    pk_check = CheckResult("primary_key_unique", dup == 0,
                           detail=f"duplicate keys={int(dup)}",
                           metrics={"duplicate_keys": int(dup)})
    # PIT dual clock
    pit = con.execute(f"""
        SELECT count(*) FILTER (market_available_at < event_time),
               count(*) FILTER (corpus_available_at
                                < market_available_at
                                  - INTERVAL '1 day'),
               count(*) FILTER (market_available_at
                                > TIMESTAMPTZ '{corpus_ts}')
        FROM {src}""").fetchone()
    pit_check = CheckResult(
        "pit_dual_clock", pit[0] == 0 and pit[2] == 0,
        detail=(f"market_before_event={pit[0]} "
                f"corpus_before_market={pit[1]} future_dated={pit[2]}"),
        metrics={"market_before_event": int(pit[0]),
                 "corpus_before_market": int(pit[1]),
                 "future_dated": int(pit[2])})
    return [schema, pk_check, pit_check]


def _coverage(con, root, table, contract) -> dict:
    g = _curated_glob(root, table)
    src = f"read_parquet('{g}', hive_partitioning=true)"
    names = [spec.name for spec in contract.columns]
    row = con.execute(
        "SELECT count(*), " + ", ".join(
            f"count(*) FILTER ({c} IS NULL)" for c in names)
        + f" FROM {src}").fetchone()
    n = row[0]
    null_rate = {c: (round(k / n, 6) if n else None)
                 for c, k in zip(names, row[1:])}
    cov = {"rows": int(n), "null_rate": null_rate}
    # knowledge lag: event -> market clock, days
    lag = con.execute(f"""
        SELECT quantile_cont(epoch(market_available_at - event_time)
                             / 86400, [0.1, 0.5, 0.9, 0.99]),
               min(market_available_at), max(market_available_at),
               min(event_time), max(event_time)
        FROM {src}""").fetchone()
    cov["knowledge_lag_days_p10_p50_p90_p99"] = [
        round(float(x), 2) for x in lag[0]]
    cov["market_available_range"] = [str(lag[1]), str(lag[2])]
    cov["event_range"] = [str(lag[3]), str(lag[4])]
    entity = {"fundamentals_facts": "cik",
              "fundamentals_concepts": "cik",
              "holdings_13f": "issuer_cik",
              "filings_13f": "manager_cik",
              "insider_transactions": "issuer_cik"}[table]
    cov[f"distinct_{entity}"] = int(con.execute(
        f"SELECT count(DISTINCT {entity}) FROM {src}").fetchone()[0])
    if table == "holdings_13f":
        cov["distinct_manager_cik"] = int(con.execute(
            f"SELECT count(DISTINCT manager_cik) FROM {src}"
        ).fetchone()[0])
        cov["knowledge_estimated_rate"] = round(float(con.execute(
            f"SELECT avg(knowledge_estimated::INT) FROM {src}"
        ).fetchone()[0]), 6)
    if table == "fundamentals_concepts":
        cov["distinct_concept"] = int(con.execute(
            f"SELECT count(DISTINCT concept) FROM {src}").fetchone()[0])
        cov["staleness_note"] = ("period_end coverage stops 2021 at "
                                 "this pin; see contract notes")
    if table == "insider_transactions":
        cov["distinct_insider_cik"] = int(con.execute(
            f"SELECT count(DISTINCT insider_cik) FROM {src}"
        ).fetchone()[0])
        cov["knowledge_estimated_rate"] = round(float(con.execute(
            f"SELECT avg(knowledge_estimated::INT) FROM {src}"
        ).fetchone()[0]), 6)
        cov["transaction_code_top"] = {
            str(code): int(n) for code, n in con.execute(f"""
                SELECT transaction_code, count(*) FROM {src}
                GROUP BY 1 ORDER BY 2 DESC LIMIT 10""").fetchall()}
        # kept-but-anomalous values: counted here, never quarantined
        # (see insider_staging_sql docstring)
        row = con.execute(f"""
            SELECT count(*) FILTER (shares < 0),
                   count(*) FILTER (shares = 0),
                   count(*) FILTER (price < 0),
                   count(*) FILTER (price = 0),
                   count(*) FILTER (ticker IS NULL),
                   count(*) FILTER (accepted_at IS NULL)
            FROM {src}""").fetchone()
        cov["anomaly_counts"] = {
            "negative_shares": int(row[0]), "zero_shares": int(row[1]),
            "negative_price": int(row[2]), "zero_price": int(row[3]),
            "ticker_null": int(row[4]),
            "accepted_at_null": int(row[5])}
    if table == "fundamentals_facts":
        cov["distinct_tag"] = int(con.execute(
            f"SELECT count(DISTINCT tag) FROM {src}").fetchone()[0])
        cov["standard_taxonomy_rate"] = round(float(con.execute(
            f"SELECT avg(is_standard_taxonomy::INT) FROM {src}"
        ).fetchone()[0]), 6)
    return cov


def corpus_ts_from_manifest(root: str) -> str:
    path = os.path.join(root, "warehouse/raw/ziplime/manifest.json")
    with open(path) as fh:
        return json.load(fh)["downloaded_at"]


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", default=os.path.expanduser(
        "~/workspace/sigmafi-cross-sectional"))
    ap.add_argument("--tables", nargs="*", default=list(TABLES))
    ap.add_argument("--sample-partitions", type=int, default=None,
                    help="only the last N raw partitions per table")
    args = ap.parse_args(argv)
    corpus_ts = corpus_ts_from_manifest(args.root)
    for table in args.tables:
        report = run_table(args.root, table, corpus_ts,
                           args.sample_partitions)
        print(json.dumps({
            "table": table, "rows_in": report.rows_in,
            "curated": report.rows_curated,
            "quarantined": report.rows_quarantined,
            "passed": report.passed,
            "quarantine_reasons": report.quarantine_reasons,
            "checks": [(c.name, c.passed, c.detail)
                       for c in report.checks],
        }, default=str))


if __name__ == "__main__":
    main()
