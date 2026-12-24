"""Generic cleaning primitives shared by dataset pipelines.

Rules (data-etl-architecture.md section 4):
- explicit missingness: never fill 0/mean; sentinel values become NaN
  plus a flag column so the DSL layer can model missingness itself.
- entity keys are resolved, not guessed: unresolved rows keep their raw
  symbol and an ``entity_resolved=False`` flag.
- revisions: keep every vintage; curated exposes the revision chain,
  pit_asof picks the version visible at decision time.
"""
from __future__ import annotations

import re

import numpy as np
import pandas as pd

_TICKER_RE = re.compile(r"^[A-Z0-9][A-Z0-9.\-/]{0,11}$")


def normalize_ticker(s: pd.Series) -> pd.Series:
    """Uppercase, strip, unify class-share separators to '.' (BRK/B ->
    BRK.B). Returns NaN for strings that cannot be a ticker."""
    out = (s.astype("string").str.strip().str.upper()
           .str.replace("/", ".", regex=False)
           .str.replace("-", ".", regex=False))
    bad = ~out.str.match(_TICKER_RE.pattern, na=False)
    return out.mask(bad)


def sentinel_to_nan(df: pd.DataFrame, col: str, sentinels: list,
                    flag_col: str | None = None) -> pd.DataFrame:
    """Vendor sentinel values (e.g. FINRA days-to-cover 999.99) become
    explicit NaN; optional flag records that censoring happened."""
    df = df.copy()
    mask = df[col].isin(sentinels)
    if flag_col:
        df[flag_col] = mask.fillna(False).astype(bool)
    df.loc[mask, col] = np.nan
    return df


def dedupe_latest_revision(df: pd.DataFrame, key_cols: list[str],
                           revision_col: str) -> tuple[pd.DataFrame, int]:
    """Exact-key duplicates: keep latest revision, count removed.
    Only for true duplicates inside one vintage; cross-vintage revisions
    are kept as separate rows (dual-clock history)."""
    before = len(df)
    out = (df.sort_values(revision_col)
             .drop_duplicates(key_cols, keep="last"))
    return out, before - len(out)


def add_lineage(df: pd.DataFrame, *, source_dataset: str,
                source_revision: str, etl_version: str,
                licence_class: str) -> pd.DataFrame:
    df = df.copy()
    df["source_dataset"] = source_dataset
    df["source_revision"] = source_revision
    df["etl_version"] = etl_version
    df["licence_class"] = licence_class
    return df
