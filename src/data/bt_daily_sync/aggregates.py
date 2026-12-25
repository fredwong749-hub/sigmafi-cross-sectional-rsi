"""Tier-B aggregation functions (pure pandas, unit-tested locally).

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

MINUTE = "1min"


def _floor_minute(ts: pd.Series) -> pd.Series:
    return ts.dt.floor(MINUTE)


def nbbo_1m(quotes: pd.DataFrame) -> pd.DataFrame:
    """NBBO quotes (~1 row/sec) -> 1-minute spread/depth aggregates.

    Input columns: ``ts`` (tz-aware UTC), ``symbol``, ``bid``, ``ask``,
    ``bid_size``, ``ask_size``. Output per (symbol, minute): quote count,
    mean/median spread in bps of mid, time-weighted spread bps, mean quoted
    depth and mean depth imbalance in [-1, 1].

    Note the platform trap: tiger NBBO spreads read 2-5x too wide and size
    units differ per name; consumers must treat levels as relative, and the
    manifest records the source dataset so the口径 is never lost.
    """
    df = quotes.copy()
    df["minute"] = _floor_minute(df["ts"])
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
    # time-weighted spread: weight each quote by seconds until the next one
    df = df.sort_values(["symbol", "ts"])
    nxt = df.groupby("symbol")["ts"].shift(-1)
    dt = (nxt - df["ts"]).dt.total_seconds()
    df["w"] = dt.clip(lower=0, upper=60).fillna(0)
    df["w_spread"] = df["w"] * df["spread_bps"]
    tw = df.groupby(["symbol", "minute"], sort=True).agg(
        _w=("w", "sum"), _ws=("w_spread", "sum")).reset_index()
    tw["spread_bps_tw"] = np.where(tw["_w"] > 0, tw["_ws"] / tw["_w"], np.nan)
    out = out.merge(tw[["symbol", "minute", "spread_bps_tw"]],
                    on=["symbol", "minute"], how="left")
    return out


def trades_1m(trades: pd.DataFrame) -> pd.DataFrame:
    """Trades -> 1-minute aggregates.

    Input: ``ts``, ``symbol``, ``price``, ``size``. Output per
    (symbol, minute): trade count, total volume, VWAP, share of volume in
    large prints (>= 10,000 shares).
    """
    df = trades.copy()
    df["minute"] = _floor_minute(df["ts"])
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
    day VWAP, first/last-30-minute volume shares, max intraday drawdown.
    """
    df = bars.sort_values(["symbol", "ts"]).copy()
    df["session"] = df["ts"].dt.tz_convert("America/New_York").dt.date
    df["logret"] = np.log(df["close"] / df.groupby("symbol")["close"].shift(1))
    df["px_vol"] = df["close"] * df["volume"]
    mins = df["ts"].dt.tz_convert("America/New_York").dt.hour * 60 + \
        df["ts"].dt.tz_convert("America/New_York").dt.minute
    df["vol_first30"] = np.where(mins < 10 * 60, df["volume"], 0)      # <10:00 ET
    df["vol_last30"] = np.where(mins >= 15 * 60 + 30, df["volume"], 0)  # >=15:30 ET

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
        rv_1m=("logret", lambda s: float(np.nansum(s ** 2))),
        vol_first30=("vol_first30", "sum"),
        vol_last30=("vol_last30", "sum"),
    ).reset_index()
    dd = g["close"].apply(_dd).rename("max_dd_intraday").reset_index()
    out = out.merge(dd, on=["symbol", "session"], how="left")
    out["vwap"] = out["_px_vol"] / out["volume"]
    out["range_pct"] = (out["high_max"] - out["low_min"]) / out["close_last"]
    out["vol_first30_share"] = out["vol_first30"] / out["volume"]
    out["vol_last30_share"] = out["vol_last30"] / out["volume"]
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
