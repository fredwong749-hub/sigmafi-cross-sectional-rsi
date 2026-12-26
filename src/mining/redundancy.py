"""Offline factor redundancy diagnostics (Astra 10, RD01–15).

Inputs must already be aligned to the same immutable PIT snapshot, universe,
units and decision calendar. No market readers, candidate feedback, search
state updates or trial credits are exposed here.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from itertools import combinations, product
from math import fsum, isfinite, sqrt
import re
from typing import Iterable, Mapping, Sequence

import numpy as np
from scipy.stats import rankdata


_FIELDS = frozenset("""
assets book_eq debt profit ocf sales market_cap ret dvol si_ratio
ins_buy ins_sell n_buy n_sell n8k n13f industry
""".split())
_WINDOWS = {"5", "21", "63", "126", "252"}
_UNARY = {"rank", "zscore", "neg"}
_BINARY = {"add", "sub", "mul", "div"}
_TEMPORAL = {"lag", "delta", "mean", "sum", "std", "cumret"}
_OPERATORS = _UNARY | _BINARY | _TEMPORAL | {"neutral"}
_TOKEN = re.compile(r"[a-z][a-z0-9_]*|[0-9]+|[(),]|[ \t\r\n]+")


def canonical_expression(text: str, fields: Iterable[str] = _FIELDS) -> str:
    """Normalize DSL syntax and limits only. Type/PIT validation is separate."""
    enabled = frozenset(fields)
    if not enabled <= _FIELDS:
        raise ValueError("unknown first-season field")
    tokens = _TOKEN.findall(text)
    if "".join(tokens) != text:
        raise ValueError("invalid DSL token")
    stream = iter(t for t in tokens if not t.isspace())
    seen = set()
    nodes = windows = interactions = 0

    def take(expected: str | None = None) -> str:
        t = next(stream, None)
        if t is None or (expected is not None and expected != t):
            raise ValueError("unexpected DSL token")
        return t

    def parse() -> str:
        nonlocal nodes, windows, interactions
        nodes += 1
        if nodes > 15:
            raise ValueError("too many nodes")
        op = take()
        if op in enabled and op != "industry":
            seen.add(op)
            return op
        if op not in _OPERATORS:
            raise ValueError("unknown operator or unavailable field")
        take("(")
        parts = [parse()]
        if op in _BINARY:
            interactions += int(op in {"mul", "div"})
            take(",")
            parts.append(parse())
            if op in {"mul", "add"}:
                parts.sort()
        elif op in _TEMPORAL:
            take(",")
            window = take()
            if window not in _WINDOWS:
                raise ValueError("unsupported window")
            windows += 1
            nodes += 1
            parts.append(window)
        elif op == "neutral":
            take(",")
            if "industry" not in enabled:
                raise ValueError("industry disabled")
            parts.append(take("industry"))
            seen.add("industry")
            nodes += 1
        take(")")
        return f"{op}({','.join(parts)})"

    result = parse()
    if next(stream, None) is not None:
        raise ValueError("trailing DSL tokens")
    if nodes > 15 or len(seen) > 3 or windows > 2 or interactions > 1:
        raise ValueError("DSL budget exceeded")
    return result


@dataclass(frozen=True)
class Expression:
    """Versioned expression identity. Keep the source for lineage inspection."""
    original: str = field(compare=False)
    grammar: str
    registry: str
    normalized: str = field(init=False)

    def __post_init__(self):
        if not self.grammar or not self.registry:
            raise ValueError("both versions are required")
        object.__setattr__(self, "normalized", canonical_expression(self.original))


def _array(values, ndim: int = 1, *, allow_missing: bool = False) -> np.ndarray:
    a = np.asarray(values, dtype=float)
    if a.ndim != ndim or a.size == 0:
        raise ValueError("empty or wrong-dimensional input")
    if np.isinf(a).any() or (not allow_missing and np.isnan(a).any()):
        raise ValueError("nonfinite or missing input")
    return a


def _rho(a, b) -> float | None:
    if len(a) < 2:
        return None
    x, y = rankdata(a), rankdata(b)
    x -= x.mean()
    y -= y.mean()
    denom = sqrt((x @ x) * (y @ y))
    return float(x @ y / denom) if denom else None


@dataclass(frozen=True)
class Pair:
    universe: int
    valid_x: int
    valid_y: int
    common: int
    rho: float | None
    status: str

    @property
    def union(self):
        return self.valid_x + self.valid_y - self.common

    @property
    def coverage(self):
        return tuple(n / self.universe for n in (self.valid_x, self.valid_y, self.common))

    @property
    def fraction_of_smaller(self):
        smaller = min(self.valid_x, self.valid_y)
        return self.common / smaller if smaller else None


def compare_scores(x, y, *, signs: tuple[int, int], min_common: int | None = None) -> Pair:
    """Align on the intersection without redefining the eligible population."""
    a, b = (_array(v, allow_missing=True) for v in (x, y))
    if a.shape != b.shape or len(signs) != 2 or any(s not in (-1, 1) for s in signs):
        raise ValueError("expected aligned scores and two registered directions")
    if min_common is not None and min_common < 2:
        raise ValueError("common support must be at least two")
    vx, vy = np.isfinite(a), np.isfinite(b)
    both = vx & vy
    n = int(both.sum())
    rho = _rho(signs[0] * a[both], signs[1] * b[both])
    status = "INCOMPLETE"
    if min_common is not None and n >= min_common:
        status = "NO_VARIATION" if rho is None else "SUPPORTED"
    return Pair(a.size, int(vx.sum()), int(vy.sum()), n, rho, status)


def weekly_similarity(pairs: Sequence[Pair], *, min_weeks: int | None = None) -> dict:
    """Return descriptive means and independent support status, never a decision."""
    if min_weeks is not None and min_weeks < 1:
        raise ValueError("invalid minimum weeks")
    raw = [p.rho for p in pairs if p.rho is not None]
    supported = [p.rho for p in pairs if p.status == "SUPPORTED"]
    mean = fsum(raw) / len(raw) if raw else None
    return {
        "weeks": len(pairs), "valid": len(raw), "supported": len(supported),
        "positive": sum(v > 0 for v in raw), "negative": sum(v < 0 for v in raw),
        "mean": mean, "abs_mean": abs(mean) if mean is not None else None,
        "mean_abs": fsum(map(abs, raw)) / len(raw) if raw else None,
        "supported_abs_mean": (abs(fsum(supported) / len(supported))
                               if min_weeks is not None and len(supported) >= min_weeks else None),
    }


@dataclass(frozen=True)
class Lineage:
    """Expanded raw identifiers, after resolving vendor aliases."""
    chains: frozenset[str]
    concepts: frozenset[str]
    denominators: frozenset[str]


def compare_lineage(x: Lineage, y: Lineage) -> dict:
    union = x.concepts | y.concepts
    return {
        "unique_chains": len(x.chains | y.chains),
        "shared_chains": x.chains & y.chains,
        "concept_jaccard": len(x.concepts & y.concepts) / len(union) if union else None,
        "shared_denominators": x.denominators & y.denominators,
    }


@dataclass(frozen=True)
class Projection:
    status: str
    rank: int
    condition: float
    residual_fraction: float | None
    residual_ic: float | None


def conditional_ic(target, neighbors, realized, *, residual_tol: float, styles=None) -> Projection:
    """Project oriented ranks onto neighbor ranks and optional unranked styles.

    The input rows must already share a common valid mask. Include an intercept.
    The tolerance applies to SSE / SST, not to a coefficient or a correlation.
    """
    y = rankdata(_array(target))
    x = rankdata(_array(neighbors, 2), axis=0)
    r = _array(realized)
    if len(y) != len(x) or y.shape != r.shape or not 0 <= residual_tol < 1:
        raise ValueError("unaligned inputs or invalid variance tolerance")
    design = np.column_stack((np.ones(len(y)), x))
    if styles is not None:
        design = np.column_stack((design, _array(styles, 2)))
    coef, _, rank, singular = np.linalg.lstsq(design, y, rcond=None)
    rank = int(rank)
    if rank < design.shape[1]:
        return Projection("RANK_DEFICIENT", rank, float("inf"), None, None)
    cond = float(singular[0] / singular[-1])
    if len(y) <= rank:
        return Projection("NO_DOF", rank, cond, None, None)
    if np.ptp(y) == 0:
        return Projection("CONSTANT_TARGET", rank, cond, None, None)
    residual = y - design @ coef
    fraction = float((residual @ residual) / np.sum((y - y.mean()) ** 2))
    floor = (np.finfo(float).eps * max(design.shape)) ** 2
    if fraction <= max(floor, residual_tol):
        return Projection("SPANNED", rank, cond, fraction, None)
    ic = _rho(residual, r)
    return Projection("OK" if ic is not None else "NO_VARIATION", rank, cond, fraction, ic)


def leg_overlap(x: Mapping[str, float] | None, y: Mapping[str, float] | None) -> float | None:
    """Complete sparse absolute legs only. None indicates an unobserved leg."""
    if not x or not y:
        return None
    if any(not isfinite(v) or v < 0 for leg in (x, y) for v in leg.values()):
        raise ValueError("invalid absolute weights")
    gross_x, gross_y = fsum(x.values()), fsum(y.values())
    if not gross_x or not gross_y:
        return None
    return fsum(min(x[i] / gross_x, y[i] / gross_y) for i in x.keys() & y.keys())


@dataclass(frozen=True)
class OrderOverlap:
    gross: float
    same: float | None
    opposite: float | None
    active_windows: int
    one_sided_windows: int


def order_overlap(x: Mapping[tuple[str, str], float],
                  y: Mapping[tuple[str, str], float]) -> OrderOverlap:
    """Signed net dollars keyed by (window ID, permanent security ID).

    Both sparse histories must be complete, with omitted keys verified flat.
    """
    same, opposite = [], []
    active_x, active_y = set(), set()
    for key in x.keys() | y.keys():
        if not isinstance(key, tuple) or len(key) != 2:
            raise ValueError("orders require window and security")
        a, b = x.get(key, 0), y.get(key, 0)
        if not (isfinite(a) and isfinite(b)):
            raise ValueError("unknown order amount")
        if a:
            active_x.add(key[0])
        if b:
            active_y.add(key[0])
        if a and b:
            bucket = same if (a > 0) == (b > 0) else opposite
            bucket.append(min(abs(a), abs(b)))
    gross = fsum(abs(v) for side in (x, y) for v in side.values())
    return OrderOverlap(gross, 2 * fsum(same) / gross if gross else None,
                        2 * fsum(opposite) / gross if gross else None,
                        len(active_x | active_y), len(active_x ^ active_y))


def correlation_checks(rho: float) -> dict:
    """Illustrate separate gate contracts. No authority to promote."""
    a = abs(rho)
    if not 0 <= a <= 1:
        raise ValueError("invalid correlation")
    band = "LOW" if a < .3 else "MID" if a <= .7 else "HIGH" if a <= .85 else None
    return {"archive": band, "variant": a > .7, "library_pass": a < .7,
            "promotion_correlation_pass": a <= .7,
            "status": "UNRESOLVED" if a == .7 else "DIAGNOSTIC"}


@dataclass(frozen=True)
class Clusters:
    groups: tuple[tuple[str, ...], ...]
    unknown: frozenset[tuple[str, str]]
    bridges: frozenset[tuple[str, str]]


def trade_clusters(nodes: Sequence[str], edges: Mapping[tuple[str, str], float | None]) -> Clusters:
    """Complete linkage on pre-qualified positive evidence.

    A numeric edge carries O+ after all support and quality checks pass.
    None explicitly fails an edge. Absent pairs have no evidence, including
    when they are the only pair separating two groups.
    """
    groups = sorted((n,) for n in nodes)
    if not nodes or len(set(nodes)) != len(nodes):
        raise ValueError("expected distinct node IDs")
    pairs = set(combinations(sorted(nodes), 2))
    seen, valid = set(), {}
    for key, strength in edges.items():
        pair = tuple(sorted(key))
        if pair not in pairs or pair in seen:
            raise ValueError("unknown or conflicting edge")
        seen.add(pair)
        if strength is not None:
            if not 0 <= strength <= 1:
                raise ValueError("invalid overlap")
            valid[pair] = strength

    while True:
        candidates = []
        for left, right in combinations(groups, 2):
            weakest = min(valid.get(tuple(sorted(pair)), -1) for pair in product(left, right))
            if weakest >= 0:
                candidates.append((-weakest, left, right))
        if not candidates:
            break
        _, left, right = min(candidates)
        groups.remove(left)
        groups.remove(right)
        groups.append(tuple(sorted(left + right)))
        groups.sort()
    membership = {node: i for i, group in enumerate(groups) for node in group}
    bridges = frozenset((a, b) for a, b in valid if membership[a] != membership[b])
    return Clusters(tuple(groups), frozenset(pairs - seen), bridges)


def spectral_participation(net_returns, *, min_weeks: int) -> float | None:
    """Columns are fixed strategies, rows the same complete sequence of weeks."""
    x = _array(net_returns, 2, allow_missing=True)
    if min_weeks < 2:
        raise ValueError("invalid minimum")
    if len(x) < min_weeks or np.isnan(x).any() or (np.ptp(x, axis=0) == 0).any():
        return None
    corr = np.atleast_2d(np.corrcoef(x, rowvar=False))
    if not np.isfinite(corr).all():
        return None
    return float(np.trace(corr) ** 2 / np.sum(corr ** 2))


@dataclass(frozen=True)
class Observation:
    """One weekly block for a fixed diagnostic. Scalar label time includes fees."""
    decision_at: datetime
    exit_at: datetime
    settled_at: datetime | None
    features: np.ndarray
    target: np.ndarray


@dataclass(frozen=True)
class PrefixFit:
    used_weeks: tuple[datetime, ...]
    intercept: float
    slopes: tuple[float, ...]


def fit_prefix(rows: Sequence[Observation], start: datetime, *, penalty: float,
               min_weeks: int) -> PrefixFit:
    """Fit a prespecified ridge diagnostic with equal weight per complete week.

    Pass the earliest protected instant as start, including any embargo.
    Feature columns (and their scale) must be frozen before this block. Never
    access outcomes from the protected period or unsettled weeks.
    """
    if start.utcoffset() is None or not isfinite(penalty) or penalty <= 0 or min_weeks < 1:
        raise ValueError("aware cutoff, positive ridge penalty and minimum required")
    weeks, xx, yy = [], [], []
    for r in sorted(rows, key=lambda row: row.decision_at):
        if r.decision_at >= start:
            break
        if r.settled_at is None or r.settled_at >= start or r.exit_at >= start:
            continue
        if not r.decision_at < r.exit_at <= r.settled_at or r.decision_at in weeks:
            raise ValueError("invalid or duplicate training period")
        x, y = _array(r.features, 2), _array(r.target)
        if len(x) != len(y):
            raise ValueError("unaligned weekly block")
        xx.append(np.column_stack((np.ones(len(y)), x)) / sqrt(len(y)))
        yy.append(y / sqrt(len(y)))
        weeks.append(r.decision_at)
    if len(weeks) < min_weeks:
        raise ValueError("insufficient settled prefix")
    design = np.vstack(xx)
    ridge = np.eye(design.shape[1]) * penalty
    ridge[0, 0] = 0
    beta = np.linalg.solve(design.T @ design + ridge, design.T @ np.concatenate(yy))
    return PrefixFit(tuple(weeks), float(beta[0]), tuple(map(float, beta[1:])))


def marginal_returns(base, with_x, with_y, with_both) -> dict[str, np.ndarray]:
    """Aligned realized net returns on four independently funded paths."""
    b, x, y, both = map(_array, (base, with_x, with_y, with_both))
    if len({b.shape, x.shape, y.shape, both.shape}) != 1:
        raise ValueError("path coverage differs")
    return {"y_given_x": both - x, "x_given_y": both - y,
            "replace_x": y - x, "interaction": both - x - y + b}


def combine_targets(groups: Mapping[str, Sequence[float]],
                    budgets: Mapping[str, float]) -> float:
    """Combine same-security target shares within fixed budgets before lot rounding."""
    if not groups or groups.keys() != budgets.keys():
        raise ValueError("budget and group identities differ")
    if any(not isfinite(b) or b < 0 for b in budgets.values()) or fsum(budgets.values()) != 1:
        raise ValueError("expected nonnegative weights summing to one")
    contributions = []
    for key, values in groups.items():
        targets = _array(values)
        contributions.append(budgets[key] * fsum(targets) / len(targets))
    return fsum(contributions)


def redundancy_evidence(interval: tuple[float, float], delta: float, *,
                        shared_origin: bool, same_side: bool,
                        protection_excluded: bool | None) -> dict:
    """Caller supplies a calibrated simultaneous interval and separate evidence.

    Failing to exclude value leaves the relationship unresolved. This routine
    cannot issue a production edge or trigger an order.
    """
    lo, hi = interval
    if not all(map(isfinite, (lo, hi, delta))) or lo > hi or delta < 0:
        raise ValueError("invalid economic bound")
    small = hi < delta
    supported = small and all(v is True for v in (shared_origin, same_side, protection_excluded))
    return {"below_bound": small, "redundancy_supported": supported}
