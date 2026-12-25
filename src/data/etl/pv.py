"""PV (price-volume) cleaning + derived layer.

Design (survey-pv-data.md + data-etl-architecture.md):
- Three price bases kept separate, never mixed: raw close, split-adjusted
  OHLC, total-return (split+dividend) close. Adjustment factors are
  derived and stored so any basis can be rebuilt/audited.
- Dirt handled: zero/negative prices, OHLC ordering violations,
  zero-volume rows (halt/illiquid flag, not dropped), duplicate
  (symbol,date), abnormal overnight gaps flagged (not removed --
  earnings gaps are signal), ticker changes linked via security-master
  validity intervals when provided.
- Derived layer (daily bars only): ADV/dollar volume, close-to-close
  vol, Parkinson vol, Amihud ILLIQ, Corwin-Schultz spread estimate.
  All rolling windows are trailing-only (no look-ahead).
- Licence: defeatbeta/Yahoo-sourced rows are licence_class='red'
  (research/prototype only, never production panel). Contract carries
  the class so the registry gate can enforce it.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .clean import add_lineage, normalize_ticker
from .contracts import LINEAGE_COLUMNS, ColumnSpec, TableContract
from .validate import (ValidationReport, check_pit, check_primary_key,
                       check_schema, coverage_report, split_quarantine)

ETL_VERSION = "etl-0.1.0"

PV_CONTRACT = TableContract(
    name="pv_daily", version=1,
    columns=(
        ColumnSpec("symbol", "string", nullable=False),
        ColumnSpec("date", "datetime", nullable=False),
        ColumnSpec("open", "float", unit="USD"),
        ColumnSpec("high", "float", unit="USD"),
        ColumnSpec("low", "float", unit="USD"),
        ColumnSpec("close", "float", nullable=False, unit="USD"),
        ColumnSpec("close_adj", "float", unit="USD"),
        ColumnSpec("adj_factor", "float"),
        ColumnSpec("volume", "float", unit="shares"),
        ColumnSpec("zero_volume", "bool", nullable=False),
        ColumnSpec("gap_flag", "bool", nullable=False),
        ColumnSpec("entity_resolved", "bool", nullable=False),
    ) + LINEAGE_COLUMNS,
    primary_key=("symbol", "date", "corpus_available_at"),
    licence_class="red",
    source="defeatbeta/yahoo-finance-data US stock_prices (prototype)")


def clean_pv(raw: pd.DataFrame, source_revision: str,
             corpus_available_at: pd.Timestamp,
             security_master: pd.DataFrame | None = None,
             gap_threshold: float = 0.5):
    """raw columns expected (defeatbeta): symbol, report_date/date,
    open, high, low, close, adj_close, volume (names normalized by
    caller via rename map if needed)."""
    df = pd.DataFrame()
    df["symbol"] = normalize_ticker(raw["symbol"])
    df["date"] = pd.to_datetime(raw["date"], utc=True).dt.normalize()
    for c in ["open", "high", "low", "close", "close_adj", "volume"]:
        df[c] = pd.to_numeric(raw[c], errors="coerce") if c in raw else np.nan
    df["adj_factor"] = df["close_adj"] / df["close"]
    df["zero_volume"] = (df["volume"].fillna(0) <= 0).astype(bool)
    df["event_time"] = df["date"]
    # EOD bar knowable after close: next UTC midnight is conservative.
    df["market_available_at"] = df["date"] + pd.Timedelta(days=1)
    df["corpus_available_at"] = corpus_available_at

    df = df.sort_values(["symbol", "date"]).reset_index(drop=True)
    prev_close = df.groupby("symbol")["close"].shift(1)
    prev_date = df.groupby("symbol")["date"].shift(1)
    overnight = df["open"] / prev_close - 1
    consecutive = (df["date"] - prev_date).dt.days <= 4
    df["gap_flag"] = (consecutive & (overnight.abs() > gap_threshold)
                      ).fillna(False).astype(bool)

    df["entity_resolved"] = False
    if security_master is not None and len(security_master):
        known = set(normalize_ticker(security_master["primary_ticker"])
                    .dropna())
        df["entity_resolved"] = df["symbol"].isin(known).astype(bool)

    df = add_lineage(df, source_dataset="pv_daily_defeatbeta",
                     source_revision=source_revision,
                     etl_version=ETL_VERSION, licence_class="red")

    reasons = pd.Series("", index=df.index, dtype=object)
    reasons[df["symbol"].isna()] += "bad_symbol;"
    reasons[df["close"].isna() | (df["close"] <= 0)] += "bad_close;"
    ohlc_bad = ((df["high"] < df["low"]) | (df["high"] < df["close"]) |
                (df["low"] > df["close"])).fillna(False)
    reasons[ohlc_bad] += "ohlc_order;"
    reasons[df["volume"].fillna(0) < 0] += "negative_volume;"
    dup = df.duplicated(["symbol", "date"], keep="last")
    reasons[dup] += "duplicate_symbol_date;"
    reasons = reasons.str.rstrip(";")

    curated, quarantine = split_quarantine(df, reasons)
    report = ValidationReport(table=PV_CONTRACT.name, rows_in=len(raw),
                              rows_curated=len(curated),
                              rows_quarantined=len(quarantine))
    report.checks = [check_schema(curated, PV_CONTRACT),
                     check_primary_key(curated, PV_CONTRACT),
                     check_pit(curated, PV_CONTRACT, corpus_available_at)]
    report.coverage = coverage_report(curated, "zero_volume")
    if len(quarantine):
        codes = (quarantine["_quarantine_reasons"].str.split(";")
                 .explode().value_counts())
        report.quarantine_reasons = {str(k): int(v)
                                     for k, v in codes.items()}
    return curated, quarantine, report


def derived_pv(curated: pd.DataFrame, windows=(20, 60)) -> pd.DataFrame:
    """Trailing-only derived features per symbol. Returns long frame
    keyed (symbol, date) with adv/dollar_vol/vol/parkinson/amihud/
    corwin_schultz columns per window. Uses split-consistent basis:
    dollar volume from raw close x raw volume; returns from close_adj
    (total return) when available else close."""
    df = curated.sort_values(["symbol", "date"]).copy()
    px = df["close_adj"].where(df["close_adj"].notna(), df["close"])
    df["_ret"] = np.log(px / px.groupby(df["symbol"]).shift(1))
    df["_dvol"] = df["close"] * df["volume"]
    df["_hl"] = np.log(df["high"] / df["low"])
    # Corwin-Schultz (2012) two-day estimator, negative -> 0.
    beta = (df["_hl"] ** 2 +
            df.groupby("symbol")["_hl"].shift(1) ** 2)
    h2 = pd.concat([df["high"],
                    df.groupby("symbol")["high"].shift(1)], axis=1).max(axis=1)
    l2 = pd.concat([df["low"],
                    df.groupby("symbol")["low"].shift(1)], axis=1).min(axis=1)
    gamma = np.log(h2 / l2) ** 2
    k = 3 - 2 * np.sqrt(2)
    alpha = ((np.sqrt(2 * beta) - np.sqrt(beta)) / k
             - np.sqrt(gamma / k))
    df["_cs"] = (2 * (np.exp(alpha) - 1) / (1 + np.exp(alpha))).clip(lower=0)
    df["_amihud"] = df["_ret"].abs() / df["_dvol"].replace(0, np.nan)

    out = df[["symbol", "date"]].copy()
    g = df.groupby("symbol")
    for w in windows:
        out[f"adv_{w}"] = g["volume"].transform(
            lambda s: s.rolling(w, min_periods=w // 2).mean())
        out[f"dollar_vol_{w}"] = g["_dvol"].transform(
            lambda s: s.rolling(w, min_periods=w // 2).mean())
        out[f"vol_{w}"] = g["_ret"].transform(
            lambda s: s.rolling(w, min_periods=w // 2).std()
            * np.sqrt(252))
        out[f"parkinson_{w}"] = g["_hl"].transform(
            lambda s: np.sqrt((s ** 2).rolling(w, min_periods=w // 2)
                              .mean() / (4 * np.log(2))) * np.sqrt(252))
        out[f"amihud_{w}"] = g["_amihud"].transform(
            lambda s: s.rolling(w, min_periods=w // 2).mean())
        out[f"corwin_schultz_{w}"] = g["_cs"].transform(
            lambda s: s.rolling(w, min_periods=w // 2).mean())
    return out


def coverage_stats(curated: pd.DataFrame,
                   listed_symbols: set | None = None) -> dict:
    """Per-symbol history length, missingness, delisted share proxy:
    symbols whose last bar predates the panel max date by >30 days and
    (if given) absent from today's listed directory."""
    per = curated.groupby("symbol").agg(
        first=("date", "min"), last=("date", "max"), n=("date", "size"))
    panel_max = curated["date"].max()
    stale = per["last"] < panel_max - pd.Timedelta(days=30)
    stats = {
        "symbols": int(len(per)),
        "rows": int(len(curated)),
        "date_min": str(curated["date"].min().date()),
        "date_max": str(panel_max.date()),
        "history_years_median": float(
            ((per["last"] - per["first"]).dt.days / 365.25).median()),
        "history_years_p10": float(
            ((per["last"] - per["first"]).dt.days / 365.25).quantile(0.1)),
        "symbols_ge_10y": int(
            ((per["last"] - per["first"]).dt.days >= 3650).sum()),
        "symbols_lt_1y": int(
            ((per["last"] - per["first"]).dt.days < 365).sum()),
        "stale_gt_30d": int(stale.sum()),
        "zero_volume_share": float(curated["zero_volume"].mean()),
        "gap_flag_share": float(curated["gap_flag"].mean()),
        "close_adj_missing_share": float(curated["close_adj"].isna().mean()),
        "entity_resolved_share": float(curated["entity_resolved"].mean()),
    }
    if listed_symbols:
        not_listed = ~per.index.isin(listed_symbols)
        stats["not_in_today_directory"] = int(not_listed.sum())
        stats["not_in_today_directory_share"] = float(not_listed.mean())
    return stats
