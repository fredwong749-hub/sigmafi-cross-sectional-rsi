"""Verification gates: schema, PIT leakage, coverage, drift.

Every gate returns a CheckResult; a ValidationReport aggregates them.
Row-level failures are quarantined with reasons, never silently dropped.
Table-level failures (schema mismatch, PIT leakage) fail the gate and
block promotion from staging to curated.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from .contracts import TableContract

def _dtype_family(dtype) -> str:
    s = str(dtype)
    if s.startswith("datetime64"):
        return "datetime"
    if s in ("object", "string", "str", "category") or s.startswith("string"):
        return "string"
    if s.startswith(("float", "Float")):
        return "float"
    if s.startswith(("int", "Int", "uint")):
        return "int"
    if s in ("bool", "boolean"):
        return "bool"
    return s


@dataclass
class CheckResult:
    name: str
    passed: bool
    detail: str = ""
    metrics: dict = field(default_factory=dict)


@dataclass
class ValidationReport:
    table: str
    rows_in: int
    rows_curated: int
    rows_quarantined: int
    checks: list[CheckResult] = field(default_factory=list)
    coverage: dict = field(default_factory=dict)
    quarantine_reasons: dict = field(default_factory=dict)

    @property
    def passed(self) -> bool:
        return all(c.passed for c in self.checks)

    def to_dict(self) -> dict:
        return {
            "table": self.table,
            "rows_in": self.rows_in,
            "rows_curated": self.rows_curated,
            "rows_quarantined": self.rows_quarantined,
            "passed": self.passed,
            "checks": [
                {"name": c.name, "passed": c.passed, "detail": c.detail,
                 "metrics": c.metrics}
                for c in self.checks
            ],
            "coverage": self.coverage,
            "quarantine_reasons": self.quarantine_reasons,
        }


def check_schema(df: pd.DataFrame, contract: TableContract) -> CheckResult:
    missing = [c for c in contract.column_names if c not in df.columns]
    extra = [c for c in df.columns if c not in contract.column_names]
    bad_dtype, null_violations = [], []
    for spec in contract.columns:
        if spec.name not in df.columns:
            continue
        if _dtype_family(df[spec.name].dtype) != spec.dtype:
            # int columns that legitimately hold NaN arrive as float; the
            # cleaning layer must cast to nullable Int64 before this gate.
            bad_dtype.append(f"{spec.name}:{df[spec.name].dtype}!={spec.dtype}")
        if not spec.nullable and df[spec.name].isna().any():
            null_violations.append(
                f"{spec.name} nulls={int(df[spec.name].isna().sum())}")
    passed = not missing and not bad_dtype and not null_violations
    return CheckResult(
        "schema", passed,
        detail="; ".join(missing + bad_dtype + null_violations),
        metrics={"missing": missing, "extra_columns": extra,
                 "bad_dtype": bad_dtype, "null_violations": null_violations})


def check_primary_key(df: pd.DataFrame, contract: TableContract) -> CheckResult:
    dup = int(df.duplicated(list(contract.primary_key)).sum())
    return CheckResult("primary_key_unique", dup == 0,
                       detail=f"duplicate keys={dup}",
                       metrics={"duplicate_keys": dup})


def check_pit(df: pd.DataFrame, contract: TableContract,
              ingest_time: pd.Timestamp | None = None) -> CheckResult:
    """PIT leakage checks on the dual clock.

    - market_available_at must not precede event_time (information cannot
      be public before the event it describes, except scheduled events
      whose event_time is in the future by design; those datasets must
      set event_time to the announcement time instead).
    - corpus_available_at must not precede market_available_at by more
      than clock skew: we cannot ingest before the market could know,
      unless the source is a private channel (then it is not market data
      and must be flagged, not silently accepted).
    - no market_available_at after ingest_time (future-dated rows).
    """
    ev = pd.to_datetime(df[contract.event_time_col], utc=True)
    mk = pd.to_datetime(df[contract.market_available_col], utc=True)
    cp = pd.to_datetime(df[contract.corpus_available_col], utc=True)
    before_event = int((mk < ev).sum())
    corpus_before_market = int((cp < mk - pd.Timedelta(days=1)).sum())
    future = 0
    if ingest_time is not None:
        future = int((mk > ingest_time).sum())
    passed = before_event == 0 and future == 0
    return CheckResult(
        "pit_dual_clock", passed,
        detail=(f"market_before_event={before_event} "
                f"corpus_before_market={corpus_before_market} "
                f"future_dated={future}"),
        metrics={"market_before_event": before_event,
                 "corpus_before_market": corpus_before_market,
                 "future_dated": future})


def pit_asof(df: pd.DataFrame, contract: TableContract,
             decision_time: pd.Timestamp,
             key_cols: list[str]) -> pd.DataFrame:
    """Rows visible at decision_time: market clock only, latest revision
    per key. This is the only sanctioned read path for backtests."""
    mk = pd.to_datetime(df[contract.market_available_col], utc=True)
    visible = df[mk <= decision_time].copy()
    visible["_mk"] = pd.to_datetime(
        visible[contract.market_available_col], utc=True)
    visible = visible.sort_values("_mk").drop_duplicates(
        key_cols, keep="last").drop(columns="_mk")
    return visible


def coverage_report(df: pd.DataFrame,
                    group_col: str | None = None) -> dict:
    cov = {
        "rows": int(len(df)),
        "null_rate": {c: round(float(df[c].isna().mean()), 6)
                      for c in df.columns},
    }
    if group_col and group_col in df.columns:
        cov["by_group"] = {str(k): int(v) for k, v in
                           df[group_col].value_counts(dropna=False).items()}
    return cov


def drift_report(current: pd.DataFrame, previous: pd.DataFrame,
                 numeric_cols: list[str]) -> dict:
    """Distribution drift vs previous vintage: median/IQR shift in IQR
    units. Large shifts flag vendor restatement or pipeline breakage."""
    out = {}
    for c in numeric_cols:
        if c not in current or c not in previous:
            continue
        a = pd.to_numeric(current[c], errors="coerce").dropna()
        b = pd.to_numeric(previous[c], errors="coerce").dropna()
        if len(a) < 10 or len(b) < 10:
            continue
        iqr_b = float(b.quantile(0.75) - b.quantile(0.25))
        shift = (float(a.median() - b.median()) / iqr_b) if iqr_b else np.nan
        out[c] = {"median_shift_iqr": None if np.isnan(shift) else round(shift, 4),
                  "null_rate_delta": round(
                      float(current[c].isna().mean()
                            - previous[c].isna().mean()), 6)}
    return out


def split_quarantine(df: pd.DataFrame,
                     reasons: pd.Series) -> tuple[pd.DataFrame, pd.DataFrame]:
    """reasons: Series of '' (clean) or ';'-joined reason codes per row."""
    bad = reasons.fillna("") != ""
    curated = df[~bad].copy()
    quarantine = df[bad].copy()
    quarantine["_quarantine_reasons"] = reasons[bad]
    return curated, quarantine
