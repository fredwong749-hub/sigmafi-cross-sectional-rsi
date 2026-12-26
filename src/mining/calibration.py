"""Arithmetic for pre-registered null experiments, not a market-data sign-off.

Callers supply a frozen comparison universe and the full weekly calendars.
Missing statistical evidence raises an exception; it is never a negative label.
"""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from decimal import Decimal, ROUND_CEILING
from itertools import combinations
import math

import numpy as np
from scipy.stats import beta, norm, rankdata


class IncompleteEvidence(ValueError):
    """A comparison cannot be interpreted under its declared protocol."""


def _probability(x: float) -> None:
    if isinstance(x, bool) or not 0 < x < 1:
        raise ValueError("probability must lie strictly between zero and one")


def _count(x: int) -> None:
    if type(x) is not int or x < 0:
        raise ValueError("expected a nonnegative integer")


def _ids(ids: Sequence[str]) -> None:
    if (not ids or any(not isinstance(x, str) or not x.strip() for x in ids)
            or len(ids) != len(set(ids))):
        raise IncompleteEvidence("missing or duplicated identifiers")


def placebo_check(group: str, planned: Sequence[str], passed: Mapping[str, bool]) -> bool:
    """Return the original screen alarm test for *one* complete list of IDs."""
    expected = {"random": 1000, "designated": 114}[group]
    _ids(planned)
    if len(planned) != expected or set(planned) != set(passed):
        raise IncompleteEvidence("incomplete or substituted placebo panel")
    if any(type(value) is not bool for value in passed.values()):
        raise IncompleteEvidence("unresolved placebo outcomes")
    return sum(passed.values()) * 100 < expected


def _matrix(ids: Sequence[str], weekly: Mapping[str, Sequence[float]],
            n_weeks: int) -> np.ndarray:
    """Columns must already be aligned to the same audited, gap-free calendar."""
    _count(n_weeks)
    _ids(ids)
    if n_weeks < 4 or len(ids) < 2 or set(weekly) != set(ids):
        raise IncompleteEvidence("invalid return matrix membership or length")
    vectors = [np.asarray(weekly[k], dtype=float) for k in ids]
    if any(v.shape != (n_weeks,) or not np.isfinite(v).all() for v in vectors):
        raise IncompleteEvidence("missing or invalid weekly returns")
    return np.column_stack(vectors)


def _sharpe(x: np.ndarray) -> np.ndarray:
    if len(x) < 2 or (np.ptp(x, axis=0) == 0).any():
        raise IncompleteEvidence("insufficient or constant Sharpe series")
    s = x.mean(axis=0) / x.std(axis=0, ddof=1)
    if not np.isfinite(s).all():
        raise IncompleteEvidence("non-finite Sharpe")
    return s


def dsr(ids: Sequence[str], weekly: Mapping[str, Sequence[float]], *,
        n_weeks: int, n_effective: float) -> dict[str, float]:
    """T2 §5.3 weekly net excess returns. Arithmetic only, no dependence waiver."""
    x = _matrix(ids, weekly, n_weeks)
    if not 1 < n_effective <= len(ids):
        raise IncompleteEvidence("unsupported effective trial count")
    a = ((1 - np.euler_gamma) * norm.isf(1 / n_effective)
         + np.euler_gamma * norm.isf(1 / (math.e * n_effective)))
    s = _sharpe(x)
    scale = s.std(ddof=1)
    if a <= 0 or scale <= 0:
        raise IncompleteEvidence("degenerate multiple-selection correction")
    centered = x - x.mean(axis=0)
    z = centered / np.sqrt(np.mean(centered ** 2, axis=0))
    g3, g4 = (z ** 3).mean(axis=0), (z ** 4).mean(axis=0)
    variance = 1 - g3 * s + (g4 - 1) * s ** 2 / 4
    if (variance <= 0).any() or not np.isfinite(variance).all():
        raise IncompleteEvidence("invalid Sharpe variance")
    confidence = norm.cdf((s - a * scale) * np.sqrt((n_weeks - 1) / variance))
    if not np.isfinite(confidence).all():
        raise IncompleteEvidence("undefined confidence")
    return dict(zip(ids, map(float, confidence), strict=True))


@dataclass(frozen=True)
class Split:
    train: tuple[int, ...]
    test: tuple[int, ...]
    winner: str
    relative_rank: float


def pbo(ids: Sequence[str], weekly: Mapping[str, Sequence[float]], *,
        n_weeks: int, blocks: int, overlaps: np.ndarray) -> tuple[float, tuple[Split, ...]]:
    """T2 §5.4. overlaps[i,j] marks row i forbidden when row j is protected.

    Include embargo and label overlap in this matrix; a non-overlapping weekly
    series with no embargo uses the identity. IDs must be canonical hashes.
    """
    x = _matrix(ids, weekly, n_weeks)
    _count(blocks)
    if blocks < 2 or blocks % 2 or n_weeks // blocks == 0:
        raise ValueError("need an even block count and nonempty blocks")
    overlaps = np.asarray(overlaps)
    if overlaps.shape != (n_weeks, n_weeks) or overlaps.dtype != np.bool_:
        raise IncompleteEvidence("invalid overlap matrix")
    days = np.arange(n_weeks % blocks, n_weeks).reshape(blocks, -1)
    records = []
    for selected in combinations(range(blocks), blocks // 2):
        keep = np.isin(np.arange(blocks), selected)
        train = days[keep].ravel()
        test = days[~keep].ravel()
        train = train[~overlaps[np.ix_(train, test)].any(axis=1)]
        inside, outside = _sharpe(x[train]), _sharpe(x[test])
        winner = min(range(len(ids)), key=lambda k: (-inside[k], ids[k]))
        rank = rankdata(outside, method="average")[winner] / (len(ids) + 1)
        records.append(Split(tuple(map(int, train)), tuple(map(int, test)),
                             ids[winner], float(rank)))
    return sum(s.relative_rank <= .5 for s in records) / len(records), tuple(records)


def bh(planned: Sequence[str], p_values: Mapping[str, float], *,
       approved: bool, q: float = .10) -> tuple[str, ...]:
    """Fixed-family BH step-up; never infer a family from the winners."""
    _ids(planned)
    _probability(q)
    if approved is not True or set(planned) != set(p_values):
        raise IncompleteEvidence("comparison family absent, changed or unapproved")
    if any(isinstance(v, bool) or v is None or not 0 <= v <= 1 for v in p_values.values()):
        raise IncompleteEvidence("invalid p-values")
    order = sorted(planned, key=lambda i: (p_values[i], i))
    k = max((j for j, i in enumerate(order, 1)
             if Decimal(str(p_values[i])) * len(order) <= j * Decimal(str(q))), default=0)
    return tuple(order[:k])


def _maxima(values: Sequence[float]) -> np.ndarray:
    v = np.asarray(values, dtype=float)
    # Empty valid seasons must be explicitly encoded upstream. A failed season
    # cannot be converted to a zero maximum or dropped from a calibration run.
    if not len(v) or v.ndim != 1 or not np.isfinite(v).all():
        raise IncompleteEvidence("finite, complete null maxima required")
    return v


def critical_value(maxima: Sequence[float], alpha: float) -> float:
    _probability(alpha)
    sample = _maxima(maxima)
    rank = int(((len(sample) + 1) * (1 - Decimal(str(alpha)))).to_integral_value(
        rounding=ROUND_CEILING))
    if rank > len(sample):
        raise IncompleteEvidence("not enough seasons to estimate this quantile")
    return float(np.partition(sample, rank - 1)[rank - 1])


def right_tail(maxima: Sequence[float], observed: float, *, exchangeable: bool) -> float:
    if exchangeable is not True or not math.isfinite(observed):
        raise IncompleteEvidence("no justified randomization p-value")
    sample = _maxima(maxima)
    return (1 + int((sample >= observed).sum())) / (len(sample) + 1)


def lcb(ir: float, se: float, k: float) -> float:
    if not all(map(math.isfinite, (ir, se, k))) or se <= 0 or k < 0:
        raise IncompleteEvidence("invalid LCB inputs")
    return ir - k * se


@dataclass(frozen=True)
class SeasonRisk:
    observed_fraction: float
    worst_fraction: float
    lower: float
    upper: float


def season_risk(total: int, false_seasons: int, unresolved: int, *,
                delta: float, claims: int = 1) -> SeasonRisk:
    """One-sided bounds for independent, pre-registered market clusters.

    Missing outcomes count against the upper bound. Protocol invalidity still
    blocks certification, even if this descriptive sensitivity passes.
    """
    for v in (total, false_seasons, unresolved, claims):
        _count(v)
    _probability(delta)
    worst = false_seasons + unresolved
    if total == 0 or claims == 0 or worst > total:
        raise ValueError("invalid independent-season counts")
    p = delta / claims
    low = 0 if not false_seasons else beta.ppf(p, false_seasons, total - false_seasons + 1)
    high = 1 if worst == total else beta.isf(p, worst + 1, total - worst)
    return SeasonRisk(false_seasons / total, worst / total, float(low), float(high))
