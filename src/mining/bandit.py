"""P08a synthetic G2-A Thompson schedule, design §6.3 and T2 §5.1.

This scheduler receives only the final training winners against pre-round LCBs.
The original branch additionally requires the contemporaneous promotion decision.
Archive admission, validation and trial charging belong to the caller.
"""
from __future__ import annotations

from math import isfinite, sqrt
from statistics import NormalDist

from .calibration_rules import Improvement, check_quota, island_reward
from .gates import archive_cell
from .journal import digest
from .search_types import Candidate, ISLANDS

_MODEL = "synthetic-normal-v1"
_SD = .25  # equal prior and round likelihood SD; uncalibrated
_UNSET = object()


def _draw(seed, generation, slot, island):
    """Independent keyed uniforms at 52-bit interval midpoints, strictly inside (0,1)."""
    key = digest([_MODEL, seed, generation, slot, island])
    return NormalDist().inv_cdf((int(key[:13], 16) + .5) / 2**52)


def _fixed(generation):
    # Rotating schedule. Each island gets exactly 20 slots over three rounds.
    return {i: 6 if (k-generation) % 3 == 1 else 7 for k, i in enumerate(ISLANDS)}


def _credits(winners, promotion, quota, scale, protocol):
    """Use only the selected elites. No Pareto, fill, diagnostic or shadow credits."""
    rows = {i: [] for i in ISLANDS}
    by_request = {}
    for c, prior in winners:
        if (type(c) is not Candidate or c.request in by_request
                or type(prior) not in (int, float) or not isfinite(prior)):
            raise ValueError("invalid winner or pre-round LCB")
        cell = archive_cell(c.island, c.turnover, c.correlation)
        if cell is None:
            raise ValueError("winner outside archive")
        by_request[c.request] = c
        rows[c.island].append((":".join(map(str, cell)), c, prior))

    if promotion is not None:
        if (type(promotion) is not Candidate or not promotion.eligible
                or promotion.turnover >= .50 or promotion.correlation > .70
                or by_request.get(promotion.request, promotion) != promotion):
            raise ValueError("inconsistent original promotion")

    result = {}
    for i in ISLANDS:
        paid = promotion.request if promotion and promotion.island == i else None
        outside = paid is not None and paid not in by_request
        if len(rows[i]) + outside > quota[i]:
            raise ValueError("more credited candidates than allocated slots")
        improvements, breakdown = [], []
        for cell, c, prior in sorted(rows[i], key=lambda row: row[0]):
            promoted = c.request == paid
            improvements.append(Improvement(cell, c.lcb, prior,
                                            promoted if protocol == "legacy" else None))
            q = min(1., max(0., (c.lcb - max(prior, 0.)) / scale))
            breakdown.append(dict(cell=cell, request=c.request, lcb=c.lcb, prior=prior,
                                  q=q, credited_q=0. if promoted else q))
        reward = island_reward(improvements, quota=quota[i], scale=scale, protocol=protocol)
        # A globally promoted candidate need not have won its archive cell.
        if outside:
            reward += 2. / quota[i]
        result[i] = dict(winners=breakdown, quota=quota[i], promotion=paid,
                         promotion_points=2 if paid else 0, reward=reward)
    return result


class Bandit:
    """One Gaussian reward observation per island per complete round.

    Prior N(0, SD²), likelihood N(mean, SD²) on the unmodified island reward.
    This is a synthetic working model, not a Bernoulli success probability.
    Restarts of the parent pool do not reset this cumulative state.
    """

    def __init__(self, *, branch: str, seed: int, scale: float):
        if (branch not in ("hc6", "original") or type(seed) is not int
                or type(scale) not in (float, int) or not isfinite(scale) or scale <= 0):
            raise ValueError("invalid bandit policy")
        self._branch, self._seed, self._scale = branch, seed, scale
        self._closed = 0
        self._total = dict.fromkeys(ISLANDS, 0.)
        self._pending = None

    def _posterior(self):
        n = 1 + self._closed
        return {i: dict(mean=self._total[i]/n, sd=_SD/sqrt(n)) for i in ISLANDS}

    def snapshot(self):
        return dict(model=_MODEL, branch=self._branch, seed=self._seed, scale=self._scale,
                    prior_mean=0., prior_sd=_SD, likelihood_sd=_SD,
                    rounds=self._closed, total=self._total.copy(), posterior=self._posterior(),
                    pending=None if self._pending is None else self._pending.copy())

    def _check(self, generation):
        if type(generation) is not int or generation != self._closed + 1 or generation > 28:
            raise ValueError("expected the next main round within budget")

    def allocate(self, generation: int):
        """Reserve the implied minimum 4 each, draw for 8 increments without updating."""
        self._check(generation)
        posterior = self._posterior()
        quota, draws = dict.fromkeys(ISLANDS, 4), []
        for slot in range(8):
            samples = {i: p["mean"] + p["sd"]*_draw(self._seed, generation, slot, i)
                       for i, p in posterior.items() if quota[i] < 8}
            # Dict iteration is the frozen ISLANDS order, including exact ties.
            selected = max(samples, key=samples.get)
            quota[selected] += 1
            draws.append(dict(slot=slot, samples=samples, selected=selected))
        check_quota(list(quota.values()))
        fixed = _fixed(generation)
        moved = sum(abs(quota[i] - fixed[i]) for i in ISLANDS) // 2
        self._pending = quota.copy()
        return dict(generation=generation, branch=self._branch, quota=quota, draws=draws,
                    posterior=posterior, fixed=fixed, moved=moved, divergence=moved/20)

    def update(self, generation: int, winners: list[tuple[Candidate, float]], *, promoted=_UNSET):
        """Atomically close one allocated round. No default negative validation label."""
        self._check(generation)
        if self._pending is None:
            raise ValueError("allocate before updating")
        if (self._branch == "hc6") != (promoted is _UNSET):
            raise ValueError("HC6 forbids and original requires promotion input")
        details = _credits(winners, None if promoted is _UNSET else promoted,
                           self._pending, self._scale, "HC6" if self._branch == "hc6" else "legacy")
        rewards = {i: d["reward"] for i, d in details.items()}
        self._total = {i: self._total[i]+rewards[i] for i in ISLANDS}
        self._closed = generation
        self._pending = None
        return dict(generation=generation, branch=self._branch, scale=self._scale,
                    reward=rewards, details=details, posterior=self._posterior())
