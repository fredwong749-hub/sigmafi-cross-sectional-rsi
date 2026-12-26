"""P04. Cross-sectional diagnostics. Keep ex ante masks and ex post pairs separate."""
from dataclasses import dataclass
from datetime import date
from math import fsum, isfinite, sqrt
from statistics import mean, stdev
from collections.abc import Mapping
from types import MappingProxyType

from scipy.stats import rankdata

from .controls import rank_ic
from .inventory import config
from .ledger import Rejected

HORIZONS = (1, 5, 10, 21, 63)


def _finite(v):
    return type(v) in (float, int) and isfinite(v)


def _ranks(values):
    keys = sorted(k for k, v in values.items() if v is not None)
    if not keys:
        return {}
    r = rankdata([values[k] for k in keys])
    return {k: (float(val) - .5) / len(keys) for k, val in zip(keys, r)}


def _ic(x, y, minimum):
    if len(x) < minimum:
        return None, "INSUFFICIENT_PAIRS"
    try:
        return rank_ic(x, y, min_names=minimum), None
    except Rejected:
        return None, "NO_VARIATION"


@dataclass(frozen=True)
class FrozenScores:
    day: date
    oriented: Mapping
    pools: Mapping
    trade_percentile: Mapping
    exclusions: Mapping


def freeze(day, scores, *, sign, excluded, core, expanded=None):
    """Orient once. Members excluded for trading retain their research signal."""
    members = frozenset(scores)
    if (type(day) is not date or type(sign) is not int or sign not in (-1, 1)
            or not members or not set(excluded) <= members
            or any(not isinstance(v, str) or not v.strip() for v in excluded.values())
            or any(v is not None and not _finite(v) for v in scores.values())):
        raise ValueError("invalid pool or signal")
    core = tuple(core)
    expanded = None if expanded is None else tuple(expanded)
    if any(p is not None and len(p) != len(set(p)) for p in (core, expanded)):
        raise ValueError("duplicate member")
    pools = dict(research=members, tradable=members.difference(excluded),
                 core=frozenset(core), expanded=None if expanded is None else frozenset(expanded))
    if any(p is not None and not p <= members for p in pools.values()):
        raise ValueError("unregistered member")
    oriented = {k: (sign * v if v is not None else None) for k, v in scores.items()}
    trades = _ranks({k: oriented[k] for k in pools["tradable"]})
    return FrozenScores(day, *map(MappingProxyType, (oriented, pools, trades, dict(excluded))))


def cross_section(frozen, outcomes, *, min_names=20):
    """Only supply mature outcomes. Missing observations retain their original bin."""
    if (type(min_names) is not int or min_names < 2 or any(type(k) is not int or k not in HORIZONS for k in outcomes)):
        raise ValueError("unexpected horizon or minimum")
    tables = {}
    for name, members in frozen.pools.items():
        if members is None:
            tables[name] = None
            continue
        scores = {k: frozen.oriented[k] for k in sorted(members)}
        pct = _ranks(scores)
        by_horizon = {}
        for days in HORIZONS:
            labels = outcomes.get(days, {})
            if not set(labels) <= set(frozen.oriented) or any(
                    v is not None and not _finite(v) for v in labels.values()):
                raise ValueError("unregistered or invalid outcome")
            matured = [k for k in scores if labels.get(k) is not None]
            paired = [k for k in matured if k in pct]
            ic, reason = _ic([scores[k] for k in paired], [labels[k] for k in paired], min_names)
            groups = [[] for _ in range(5)]
            for k in paired:
                groups[min(4, int(5 * pct[k]))].append(labels[k])
            by_horizon[days] = dict(mature=len(matured), pairs=len(paired), ic=ic, reason=reason,
                                     group_n=list(map(len, groups)),
                                     quintiles=[mean(g) if g else None for g in groups])
        tables[name] = dict(members=len(members), scored=len(pct), horizons=by_horizon)
    return tables


def weekly(values, lags=4):
    """One row per calendar week. Fill missing weeks externally or use summarize."""
    if (type(lags) is not int or lags < 0
            or any(v is not None and not _finite(v) for v in values)):
        raise ValueError("bad observations")
    valid = [v for v in values if v is not None]
    n = len(valid)
    m = mean(valid) if n else None
    s = stdev(valid) if n >= 2 else None
    counts, gamma = [], []
    for lag in range(lags + 1):
        products = [(values[i] - m) * (values[i-lag] - m) for i in range(lag, len(values))
                    if values[i] is not None and values[i-lag] is not None]
        counts.append(len(products))
        gamma.append(fsum(products) / n if n else None)
    variance = None
    if n > lags + 1 and all(counts) and s:
        variance = gamma[0] + 2 * fsum((1-j/(lags+1))*gamma[j] for j in range(1, lags+1))
    se = sqrt(variance/n) if variance and variance > 0 else None
    return dict(n=n, calendar_weeks=len(values), mean=m, sd=s, icir=m/s if s else None,
                pairs=counts, long_variance=variance, se=se, t_nw=m/se if se else None)


def monotonicity(groups):
    """Spearman on the five means. Keep exact 8/10 from falling below 0.8."""
    if len(groups) != 5 or any(v is None for v in groups):
        return None
    y = [float(i)-3 for i in rankdata(groups)]
    norm = sqrt(10*fsum(v*v for v in y))
    return fsum((i-2)*v for i, v in enumerate(y))/norm if norm else None


def summarize(tables, settings=None):
    cfg = config() if settings is None else settings
    days = sorted(tables)
    if not days or any((d-days[0]).days % 7 for d in days):
        raise ValueError("non-weekly decisions")
    result = {}
    for pool in ("research", "tradable", "core", "expanded"):
        series = {(d-days[0]).days//7: tables[d][pool] for d in days if tables[d][pool] is not None}
        if not series:
            result[pool] = None
            continue
        horizons = {}
        for h in HORIZONS:
            observations = {i: t["horizons"][h] for i, t in series.items()}
            seq = [observations[i]["ic"] if i in observations else None
                   for i in range((days[-1]-days[0]).days//7+1)]
            stats = weekly(seq, cfg["ic.newey_west_lags"])
            # A partial week cannot silently contribute a different group denominator.
            complete = [v["quintiles"] for v in observations.values()
                        if None not in v["quintiles"]]
            q = [mean(x) for x in zip(*complete)] if complete else [None]*5
            mono = monotonicity(q)
            stats.update(sequence=seq, complete_groups=len(complete), quintiles=q,
                         monotonicity=mono, audit_mono_ge_08=None if mono is None else mono >= .8,
                         long=q[-1], short=-q[0] if complete else None,
                         sensitivity={l: weekly(seq, l)["t_nw"] for l in (0, 8, 13)})
            if h == cfg["horizon_days"]:
                stats["diagnostic"] = {k: None if stats[k] is None else stats[k] >= cfg["ic."+key]
                                       for k, key in (("mean", "mean_ic_min"), ("icir", "icir_min"),
                                                      ("t_nw", "t_nw_screen"))}
                stats["review"] = (None if stats["mean"] is None else
                                   "SIGN_FLIP" if stats["mean"] < 0 else
                                   "CHECK_LEAKAGE" if stats["mean"] > .08 else None)
            horizons[h] = stats
        result[pool] = horizons
    return result
