"""Small replay primitives for acceptance tests. No real label access."""
from dataclasses import dataclass
from math import isfinite

import numpy as np
from scipy.stats import rankdata

from .market import Read, Revision
from .ledger import Rejected


def factor_view(request: Read, inputs: dict[str, list[Revision]],
                fields: tuple[str, ...], permitted: frozenset[str]) -> dict:
    """Project only registered features. Inspect the names before loading values."""
    if not fields or not set(fields) <= permitted or set(fields) & {
        "future_return", "exit_price", "holdout", "validation", "target"
    }:
        raise Rejected("TIME_DENIED")
    view = {}
    for name in fields:
        visible = request.select(inputs[name])
        if not visible:
            raise Rejected("empty feature")
        view[name] = {key: (v.source_id, v.value) for key, v in visible.items()
                      if v.value is not None}
        if not view[name]:
            raise Rejected("withdrawn feature")
    return view


def rank_ic(signal, label, *, min_names=20):
    x, y = np.asarray(signal, float), np.asarray(label, float)
    if (x.ndim != 1 or x.shape != y.shape or len(x) < min_names
            or not np.isfinite(x).all() or not np.isfinite(y).all()
            or not np.ptp(x) or not np.ptp(y)):
        raise Rejected("unusable IC sample")
    return float(np.corrcoef(rankdata(x), rankdata(y))[0, 1])


@dataclass(frozen=True)
class Daily:
    price: float    # one executable price throughout this synthetic session
    shares: float
    split: float = 1.0


def synthetic_path(days: tuple[Daily, ...], *, horizon: int = 5, half_spread: float = 0):
    """One stock, one initial share per trade, action effective before trading.

    Returns the dollar turnover inputs, lagged returns, split-adjusted round
    trips, and realized spread dollars. No supplied labels, no external quotes.
    """
    if (type(horizon) is not int or not 0 < horizon < len(days)
            or not isfinite(half_spread) or not 0 <= half_spread < 1):
        raise Rejected("invalid window")
    if any(not isfinite(x) or x <= 0 for d in days for x in (d.price, d.shares, d.split)):
        raise Rejected("invalid execution")
    px = np.array([d.price for d in days], dtype=float)
    units = np.cumprod([float(d.split) for d in days])
    amounts = px * [d.shares for d in days]
    growth = px * units
    if any(not np.isfinite(x).all() or (x <= 0).any() for x in (growth, amounts)):
        raise Rejected("invalid units")
    label = growth[horizon:] / growth[:-horizon] - 1
    spread = half_spread * px[:-horizon] * (2 + label)
    return {"dvol": amounts, "ret": growth[1:] / growth[:-1] - 1,
            "labels": label, "cost": spread, "net": label - spread / px[:-horizon]}


@dataclass(frozen=True)
class TrainResult:
    arm: str
    generation: int
    slot: int
    identity: str
    fitness: float
    bins: tuple[int, int, int, int]
    failure: str = ""


@dataclass(frozen=True)
class Replay:
    parents: tuple[str | None, ...]
    feedback: tuple[tuple, ...]
    nominated: tuple[str | None, ...]
    confirmed: tuple[str, ...]


_FAILURES = frozenset({"", "SIGN_FLIP", "NONMONOTONE", "COST_EATEN",
                       "BORROW_ILLUSION", "EXPOSURE_PROXY", "REGIME_LOTTERY",
                       "TAIL_DRIVEN", "TOO_CORRELATED", "COVERAGE_PROXY",
                       "DSL_ILLEGAL", "REVIEW_REJECT", "OTHER"})


def isolated_replay(arm: str, training: list[TrainResult], validation: dict,
                    *, epsilon: float, permitted_bins: frozenset[int],
                    validation_rounds: frozenset[int]) -> Replay:
    """HC6 replay fixture for one incumbent. No validation access before seal.

    Only feedback is suitable for the proposer. Accepted validation bits refer
    to previously authorized nominations, not newly evaluated candidates.
    """
    if arm not in {"main", "control"} or not isfinite(epsilon) or epsilon < 0:
        raise Rejected("invalid policy")
    if (not isinstance(validation_rounds, frozenset)
            or len(validation_rounds) > (28 if arm == "main" else 27)
            or any(type(g) is not int or not 1 <= g <= (28 if arm == "main" else 31)
                   for g in validation_rounds)):
        raise Rejected("invalid validation schedule")
    if not isinstance(permitted_bins, frozenset) or not permitted_bins:
        raise Rejected("freeze output alphabet first")
    rounds = {}
    for row in training:
        if row.arm != arm:
            continue
        if (type(row.generation) is not int or row.generation < 1
                or row.generation > (28 if arm == "main" else 31)
                or type(row.slot) is not int
                or not 1 <= row.slot <= (20 if arm == "main" else 12)
                or not row.identity or not isfinite(row.fitness)
                or type(row.bins) is not tuple or len(row.bins) != 4
                or any(type(v) is not int or v not in permitted_bins for v in row.bins)
                or row.failure not in _FAILURES):
            raise Rejected("invalid feedback")
        slots = rounds.setdefault(row.generation, {})
        if row.slot in slots:
            raise Rejected("ambiguous receipt")
        slots[row.slot] = row
    if not rounds or sorted(rounds) != list(range(1, len(rounds)+1)):
        raise Rejected("incomplete trace")
    parents, feedback, selected = [], [], []
    incumbent = None
    for generation in sorted(rounds):
        slots = rounds[generation]
        rows = [slots[s] for s in sorted(slots)]
        feedback.append(tuple((r.slot, *r.bins, r.failure) for r in rows))
        best = min((r for r in rows if not r.failure),
                   key=lambda r: (-r.fitness, r.identity, r.slot), default=None)
        improved = best and (not incumbent or best.fitness > incumbent.fitness + epsilon)
        if improved:
            incumbent = best
        parents.append(incumbent.identity if incumbent else None)
        selected.append(best.identity if improved and generation in validation_rounds else None)
    frozen = tuple(selected)
    passed = []
    for gen, name in enumerate(frozen, start=1):
        if name is None:
            continue
        key = (arm, gen, name)
        if key in validation:
            if type(validation[key]) is not bool:
                raise Rejected("invalid validation bit")
            if validation[key]:
                passed.append(name)
    return Replay(tuple(parents), tuple(feedback), frozen, tuple(passed))
