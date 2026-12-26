"""Tier-B aggregation functions, unit-tested locally.

These run **on bt** inside the container: raw intraday/tick products are far
too large to relay (~6.5 GB/day of L1 quotes), so only these aggregates —
plus event-window raw slices handled by ``bt_export`` — leave the machine.

Column contracts are the platform's documented shapes (handbook snapshot);
if a live联调 shows different column names, adapt the reader shim in
``bt_export.py``, not these functions.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

if __package__:
    from .config import session_bounds
else:  # bt_export invokes the staged .py files as standalone scripts.
    from config import session_bounds

MINUTE = "1min"


def _utc(ts: pd.Series) -> pd.Series:
    if not isinstance(ts.dtype, pd.DatetimeTZDtype) or ts.isna().any():
        raise ValueError("complete timezone-aware timestamps required")
    return ts.dt.tz_convert("UTC")


def nbbo_1m(quotes: pd.DataFrame) -> pd.DataFrame:
    """NBBO quotes (~1 row/sec) -> 1-minute spread/depth aggregates.

    Input columns: ``ts`` (tz-aware UTC), ``symbol``, ``bid``, ``ask``,
    ``bid_size``, ``ask_size``. Output per (symbol, minute): quote count,
    mean/median spread in bps of mid, time-weighted spread bps, mean quoted
    depth and mean depth imbalance in [-1, 1]. The input must be a
    completed minute stream. Quotes expire at the minute boundary and
    are not carried into an unobserved leading interval of the next one.

    Note the platform trap: tiger NBBO spreads read 2-5x too wide and size
    units differ per name; consumers must treat levels as relative, and the
    manifest records the source dataset so the口径 is never lost.
    """
    df = quotes.copy()
    df["ts"] = _utc(df["ts"])
    if df.duplicated(["symbol", "ts"]).any():
        raise ValueError("resolve equal-time quote revisions before aggregation")
    df["minute"] = df["ts"].dt.floor(MINUTE)
    if (df["symbol"].isna().any()
            or not np.isfinite(df[["bid", "ask", "bid_size", "ask_size"]].to_numpy(float)).all()
            or (df["bid"] <= 0).any() or (df["ask"] < df["bid"]).any()
            or (df[["bid_size", "ask_size"]] < 0).any().any()):
        raise ValueError("invalid NBBO quote")
    df["mid"] = (df["bid"] + df["ask"]) / 2.0
    df["spread_bps"] = (df["ask"] - df["bid"]) / df["mid"] * 1e4
    depth = df["bid_size"] + df["ask_size"]
    df["imbalance"] = np.where(depth > 0, (df["bid_size"] - df["ask_size"]) / depth, np.nan)
    df["depth"] = depth
    g = df.groupby(["symbol", "minute"], sort=True)
    out = g.agg(
        n_quotes=("spread_bps", "size"),
        spread_bps_mean=("spread_bps", "mean"),
        spread_bps_median=("spread_bps", "median"),
        depth_mean=("depth", "mean"),
        imbalance_mean=("imbalance", "mean"),
    ).reset_index()
    # A later minute must never change a completed minute's time weights.
    df = df.sort_values(["symbol", "ts"])
    nxt = df.groupby(["symbol", "minute"])["ts"].shift(-1)
    end = nxt.fillna(df["minute"] + pd.Timedelta(minutes=1))
    df["w"] = (end - df["ts"]).dt.total_seconds()
    df["w_spread"] = df["w"] * df["spread_bps"]
    tw = df.groupby(["symbol", "minute"], sort=True).agg(
        covered_seconds=("w", "sum"), _ws=("w_spread", "sum")).reset_index()
    tw["spread_bps_tw"] = tw.pop("_ws") / tw["covered_seconds"]
    tw["missing_seconds"] = 60.0 - tw["covered_seconds"]
    return out.merge(tw, on=["symbol", "minute"], how="left")


def trades_1m(trades: pd.DataFrame) -> pd.DataFrame:
    """Trades -> 1-minute aggregates.

    Input: ``ts``, ``symbol``, ``price``, ``size``. Output per
    (symbol, minute): trade count, total volume, VWAP, share of volume in
    large prints (>= 10,000 shares).
    """
    df = trades.copy()
    df["minute"] = _utc(df["ts"]).dt.floor(MINUTE)
    prints = df[["price", "size"]].to_numpy(float)
    if df["symbol"].isna().any() or not np.isfinite(prints).all() or (prints <= 0).any():
        raise ValueError("trade VWAP requires eligible, positive prints")
    df["px_vol"] = df["price"] * df["size"]
    df["large_vol"] = np.where(df["size"] >= 10_000, df["size"], 0)
    g = df.groupby(["symbol", "minute"], sort=True)
    out = g.agg(
        n_trades=("size", "size"),
        volume=("size", "sum"),
        _px_vol=("px_vol", "sum"),
        large_vol=("large_vol", "sum"),
    ).reset_index()
    out["vwap"] = out["_px_vol"] / out["volume"]
    out["large_share"] = out["large_vol"] / out["volume"]
    return out.drop(columns=["_px_vol", "large_vol"])


def minute_daily_features(bars: pd.DataFrame) -> pd.DataFrame:
    """1-minute bars -> per (symbol, session) daily feature row.

    Input: ``ts``, ``symbol``, ``open``, ``high``, ``low``, ``close``,
    ``volume``. Output: intraday realized vol (from 1m log returns), range,
    close_volume_proxy, first/last-30-minute volume shares, max intraday
    drawdown. Timestamps label minute starts. Only the XNYS regular session
    contributes, using actual early closes. A minute close times volume
    cannot stand in for tick turnover or execution VWAP.
    """
    ts = _utc(bars["ts"])
    if not ts.eq(ts.dt.floor(MINUTE)).all():
        raise ValueError("minute-start timestamps required")
    dates = ts.dt.tz_convert("America/New_York").dt.date
    bounds = {d: session_bounds(d) for d in dates.unique()}
    opens = pd.to_datetime(dates.map({d: b[0] for d, b in bounds.items() if b}), utc=True)
    closes = pd.to_datetime(dates.map({d: b[1] for d, b in bounds.items() if b}), utc=True)
    half_hour = pd.Timedelta(minutes=30)
    regular = ts.ge(opens) & ts.lt(closes)
    df = bars.assign(ts=ts, session=dates,
                     first=ts < opens + half_hour,
                     last=ts >= closes - half_hour).loc[regular].sort_values(["symbol", "ts"])
    if df.duplicated(["symbol", "ts"]).any() or df["symbol"].isna().any():
        raise ValueError("ambiguous minute bar")
    prices = df[["open", "high", "low", "close"]].to_numpy(float)
    if (not np.isfinite(prices).all() or (prices <= 0).any()
            or not np.isfinite(df["volume"].to_numpy(float)).all() or (df["volume"] < 0).any()):
        raise ValueError("invalid minute price or volume")
    previous = df.groupby(["symbol", "session"])
    adjacent = previous["ts"].diff().eq(pd.Timedelta(minutes=1))
    df["logret"] = np.log(df["close"] / previous["close"].shift(1)).where(adjacent)
    df["px_vol"] = df["close"] * df["volume"]
    df["vol_first30"] = df["volume"].where(df["first"], 0)
    df["vol_last30"] = df["volume"].where(df["last"], 0)

    def _dd(x: pd.Series) -> float:
        peak = x.cummax()
        return float(((x - peak) / peak).min()) if len(x) else np.nan

    g = df.groupby(["symbol", "session"], sort=True)
    out = g.agg(
        n_bars=("close", "size"),
        open_first=("open", "first"),
        close_last=("close", "last"),
        high_max=("high", "max"),
        low_min=("low", "min"),
        volume=("volume", "sum"),
        _px_vol=("px_vol", "sum"),
        n_returns=("logret", "count"),
        rv_1m=("logret", lambda s: (s ** 2).sum(min_count=1)),
        max_dd_intraday=("close", _dd),
        vol_first30=("vol_first30", "sum"),
        vol_last30=("vol_last30", "sum"),
    ).reset_index()
    denom = out["volume"].where(out["volume"] > 0)
    out["close_volume_proxy"] = out["_px_vol"] / denom
    out["range_pct"] = (out["high_max"] - out["low_min"]) / out["close_last"]
    out["vol_first30_share"] = out["vol_first30"] / denom
    out["vol_last30_share"] = out["vol_last30"] / denom
    return out.drop(columns=["_px_vol", "vol_first30", "vol_last30"])


def options_daily_summary(chain: pd.DataFrame) -> pd.DataFrame:
    """Option EOD chain -> per (root, session) summary.

    Input: ``session``, ``root``, ``type`` ('C'/'P'), ``volume``,
    ``open_interest``, ``iv`` (any subset beyond the keys may be absent).
    Output: contracts traded, total OI, put/call volume ratio, mean IV.
    """
    df = chain.copy()
    df["call_vol"] = np.where(df["type"] == "C", df["volume"], 0)
    df["put_vol"] = np.where(df["type"] == "P", df["volume"], 0)
    agg = {"n_contracts": ("volume", "size"),
           "volume": ("volume", "sum"),
           "call_vol": ("call_vol", "sum"),
           "put_vol": ("put_vol", "sum")}
    if "open_interest" in df.columns:
        agg["open_interest"] = ("open_interest", "sum")
    if "iv" in df.columns:
        agg["iv_mean"] = ("iv", "mean")
    out = df.groupby(["root", "session"], sort=True).agg(**agg).reset_index()
    out["pc_volume_ratio"] = np.where(out["call_vol"] > 0,
                                       out["put_vol"] / out["call_vol"], np.nan)
    return out.drop(columns=["call_vol", "put_vol"])


AGGREGATES = {
    "nbbo_1m": nbbo_1m,
    "trades_1m": trades_1m,
    "minute_daily_features": minute_daily_features,
    "options_daily_summary": options_daily_summary,
}
