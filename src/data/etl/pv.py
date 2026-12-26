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
from .validate import (CheckResult, ValidationReport, check_pit, check_primary_key,
                       check_schema, coverage_report, split_quarantine)

ETL_VERSION = "pv-0.2.0"

PV_CONTRACT = TableContract(
    name="pv_daily", version=2,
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
        ColumnSpec("gap_known", "bool", nullable=False),
        ColumnSpec("availability_basis", "string", nullable=False),
        ColumnSpec("revision_seq", "int", nullable=False),
        ColumnSpec("sid", "string"),
        ColumnSpec("entity_resolved", "bool", nullable=False),
    ) + LINEAGE_COLUMNS,
    primary_key=("symbol", "date", "revision_seq", "corpus_available_at"),
    licence_class="red",
    source="defeatbeta/yahoo-finance-data US stock_prices (prototype)")


def _map_sid(df, master):
    """Map only versioned, effective share-class records. An issuer list is insufficient."""
    sid = pd.Series(pd.NA, index=df.index, dtype="string")
    columns = {"primary_ticker", "sid", "valid_from", "valid_to", "known_at"}
    if master is None or master.empty or not columns.issubset(master):
        return sid
    m = master[sorted(columns)].copy()
    if not isinstance(m.known_at.dtype, pd.DatetimeTZDtype) or m.known_at.isna().any():
        raise ValueError("security master needs an aware known_at")
    m["symbol"] = normalize_ticker(m["primary_ticker"])
    m["valid_from"] = pd.to_datetime(m.valid_from, utc=True)
    m["valid_to"] = pd.to_datetime(m.valid_to, utc=True)
    if (m.valid_from.isna() | (m.valid_to <= m.valid_from)).any():
        raise ValueError("invalid security-master interval")
    keys = df[["symbol", "date", "market_available_at"]].reset_index(names="_row")
    joined = keys.merge(m.dropna(subset=["symbol"]), on="symbol", how="inner")
    eligible = joined.loc[(joined.valid_from <= joined.date) &
                          (joined.valid_to.isna() | (joined.date < joined.valid_to)) &
                          (joined.known_at <= joined.market_available_at)]
    if eligible._row.duplicated().any() or eligible.sid.astype("string").fillna("").eq("").any():
        raise ValueError("ambiguous security mapping")
    sid.loc[eligible._row] = eligible.sid.astype(str).to_numpy()
    return sid


def _continuous(df):
    """Conservative prototype segmentation. Holidays may cause extra resets.

    No ID mapping means symbol-only research diagnostics, never PIT approval.
    Explicit identity changes, revisions and missing weekdays break a series.
    """
    delta = df.date.diff()
    adjacent = delta.eq(pd.Timedelta(days=1)) | (
        delta.eq(pd.Timedelta(days=3)) & df.date.dt.weekday.eq(0))
    identity = df.sid.fillna("").eq(df.sid.shift().fillna(""))
    # Adjusted prices from different vendor snapshots may have incompatible
    # bases even when both expose the same close_adj field name.
    identity &= df.source_revision.eq(df.source_revision.shift())
    unique = ~df.duplicated(["symbol", "date"], keep=False)
    return (adjacent & identity & df.symbol.eq(df.symbol.shift()) &
            unique & unique.shift(fill_value=False)).fillna(False)


def clean_pv(raw: pd.DataFrame, source_revision: str,
             corpus_available_at: pd.Timestamp,
             security_master: pd.DataFrame | None = None,
             gap_threshold: float = 0.5):
    """Prototype only. Missing historical vintages are marked receipt_only.

    Explicit market_available_at must be timezone-aware and version-specific.
    If there are multiple versions, revision_seq must be provided by the
    source. An unversioned conflicting pair is quarantined in full.
    """
    if pd.isna(corpus_available_at) or pd.Timestamp(corpus_available_at).tzinfo is None:
        raise ValueError("explicit timezone-aware receipt required")
    if not source_revision:
        raise ValueError("missing source revision")
    raw = raw.reset_index(drop=True)
    df = pd.DataFrame()
    df["symbol"] = normalize_ticker(raw["symbol"])
    df["date"] = pd.to_datetime(raw["date"], utc=True).dt.normalize()
    for c in ["open", "high", "low", "close", "close_adj", "volume"]:
        df[c] = pd.to_numeric(raw[c], errors="coerce").astype(float) if c in raw else np.nan
    df["adj_factor"] = df["close_adj"] / df["close"].where(df["close"] > 0)
    df["zero_volume"] = df.volume.eq(0)
    df["event_time"] = df["date"]
    df["corpus_available_at"] = corpus_available_at
    if "market_available_at" in raw:
        if not isinstance(raw.market_available_at.dtype, pd.DatetimeTZDtype):
            raise ValueError("market_available_at must be timezone aware")
        df["market_available_at"] = raw.market_available_at.dt.tz_convert("UTC")
        df["availability_basis"] = "source_version"
    else:
        # Receipt bounds this physical snapshot only. No historical inference.
        df["market_available_at"] = corpus_available_at
        df["availability_basis"] = "receipt_only"
    df["revision_seq"] = raw.get("revision_seq", 0)
    if (not pd.api.types.is_integer_dtype(df.revision_seq) or df.revision_seq.isna().any()
            or (df.revision_seq < 0).any()):
        raise ValueError("invalid revision sequence")
    for name in ("processed_at", "withdrawn"):
        if name in raw:
            df[name] = raw[name]
    df["sid"] = _map_sid(df, security_master)
    df["entity_resolved"] = df.sid.notna()
    df = add_lineage(df, source_dataset="pv_daily_defeatbeta",
                     source_revision=source_revision,
                     etl_version=ETL_VERSION, licence_class="red")

    reasons = pd.Series("", index=df.index, dtype=object)
    reasons[df.symbol.isna()] += "bad_symbol;"
    reasons[df.date.isna() | df.market_available_at.isna()] += "missing_clock;"
    for name in ("open", "high", "low", "close"):
        reasons[~np.isfinite(df[name]) | (df[name] <= 0)] += f"bad_{name};"
    reasons[df.close_adj.notna() & (~np.isfinite(df.close_adj) | (df.close_adj <= 0))] += "bad_adjusted;"
    reasons[~(df.open.between(df.low, df.high) & df.close.between(df.low, df.high))] += "ohlc_order;"
    reasons[df.volume < 0] += "negative_volume;"
    reasons[~np.isfinite(df.volume)] += "missing_volume;"

    # Collapse exact retransmissions only. All conflicting rows, including
    # retransmissions of a conflict, stay outside the curated table.
    keys = ["symbol", "date", "revision_seq"]
    distinct = df.loc[df.duplicated(keys, keep=False)].drop_duplicates()
    conflicts = distinct[distinct.duplicated(keys, keep=False)]
    if not conflicts.empty:
        mask = pd.MultiIndex.from_frame(df[keys]).isin(pd.MultiIndex.from_frame(conflicts[keys]))
        reasons[mask] += "revision_conflict;"
    # Avoid resurrecting an earlier price after quarantining a bad correction.
    if "revision_seq" in raw:
        bad_keys = df.loc[reasons.ne(""), ["symbol", "date"]]
        if not bad_keys.empty:
            affected = pd.MultiIndex.from_frame(df[["symbol", "date"]]).isin(
                pd.MultiIndex.from_frame(bad_keys))
            reasons[affected & reasons.eq("")] += "incomplete_revision_chain;"
    repeats = df.duplicated(keys, keep=False)
    duplicate_idx = df.loc[repeats].duplicated()
    reasons.loc[duplicate_idx.index[duplicate_idx]] += "duplicate_symbol_date;"
    curated, quarantine = split_quarantine(df, reasons.str.rstrip(";"))
    curated = curated.sort_values(keys).reset_index(drop=True)
    # The legacy gap is a snapshot diagnostic. Never precompute a flag on
    # all vintages and then smuggle future revision presence through the flag.
    known = _continuous(curated) & curated.availability_basis.eq("receipt_only")
    curated["gap_known"] = known.astype(bool)
    overnight = curated.open / curated.close.shift() - 1
    curated["gap_flag"] = (known & (overnight.abs() > gap_threshold)).astype(bool)
    report = ValidationReport(table=PV_CONTRACT.name, rows_in=len(raw),
                              rows_curated=len(curated),
                              rows_quarantined=len(quarantine))
    report.checks = [check_schema(curated, PV_CONTRACT),
                     check_primary_key(curated, PV_CONTRACT),
                     check_pit(curated, PV_CONTRACT, corpus_available_at)]
    report.checks.append(CheckResult(
        "pv_version_evidence",
        bool(len(curated) and curated.availability_basis.eq("source_version").all()
             and conflicts.empty and not df.market_available_at.isna().any()
             and not reasons.str.contains("incomplete_revision_chain").any()),
        "Receipt-only snapshots and conflicts cannot certify historical prices."))
    report.coverage = coverage_report(curated, "zero_volume")
    if len(quarantine):
        codes = (quarantine["_quarantine_reasons"].str.split(";")
                 .explode().value_counts())
        report.quarantine_reasons = {str(k): int(v)
                                     for k, v in codes.items()}
    return curated, quarantine, report


def derived_pv(curated: pd.DataFrame, windows=(20, 60)) -> pd.DataFrame:
    """Red-licence diagnostics on one as-of snapshot, never evaluator inputs.

    adv is shares, dollar_vol a close-times-shares proxy, vol and parkinson
    annualized. Use only complete windows. No raw/adjusted return fallback.
    """
    if "withdrawn" in curated and curated.withdrawn.fillna(True).any():
        raise ValueError("apply withdrawals before computing windows")
    if curated.duplicated(["symbol", "date"]).any():
        raise ValueError("resolve revisions before computing windows")
    df = curated.sort_values(["symbol", "date"]).reset_index(drop=True)
    segment = (~_continuous(df)).cumsum()
    px = df["close_adj"]
    df["_ret"] = np.log(px / px.groupby(segment).shift(1))
    df["_dvol"] = df["close"] * df["volume"]
    df["_hl"] = np.log(df["high"] / df["low"])
    # Corwin-Schultz (2012) two-day estimator, negative -> 0.
    beta = (df["_hl"] ** 2 +
            df.groupby(segment)["_hl"].shift(1) ** 2)
    h2 = pd.concat([df["high"],
                    df.groupby(segment)["high"].shift(1)], axis=1).max(axis=1)
    l2 = pd.concat([df["low"],
                    df.groupby(segment)["low"].shift(1)], axis=1).min(axis=1)
    gamma = np.log(h2 / l2) ** 2
    k = 3 - 2 * np.sqrt(2)
    alpha = ((np.sqrt(2 * beta) - np.sqrt(beta)) / k
             - np.sqrt(gamma / k))
    df["_cs"] = (2 * (np.exp(alpha) - 1) / (1 + np.exp(alpha))).clip(lower=0)
    df["_amihud"] = df["_ret"].abs() / df["_dvol"].replace(0, np.nan)

    out = df[["symbol", "date", "sid", "entity_resolved", "licence_class",
              "source_revision", "availability_basis"]].copy()
    g = df.groupby(segment)
    for w in windows:
        out[f"adv_{w}"] = g["volume"].transform(
            lambda s: s.rolling(w, min_periods=w).mean())
        out[f"dollar_vol_{w}"] = g["_dvol"].transform(
            lambda s: s.rolling(w, min_periods=w).mean())
        out[f"vol_{w}"] = g["_ret"].transform(
            lambda s: s.rolling(w, min_periods=w).std()
            * np.sqrt(252))
        out[f"parkinson_{w}"] = g["_hl"].transform(
            lambda s: np.sqrt((s ** 2).rolling(w, min_periods=w)
                              .mean() / (4 * np.log(2))) * np.sqrt(252))
        out[f"amihud_{w}"] = g["_amihud"].transform(
            lambda s: s.rolling(w, min_periods=w).mean())
        out[f"corwin_schultz_{w}"] = g["_cs"].transform(
            lambda s: s.rolling(w, min_periods=w).mean())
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
