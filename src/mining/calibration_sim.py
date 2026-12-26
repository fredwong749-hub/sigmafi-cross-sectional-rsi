"""Synthetic checks from Astra 11 §§2–3. No production search or holdout."""
from __future__ import annotations

from dataclasses import dataclass
from itertools import product
import math

import numpy as np
from scipy.stats import norm

from .calibration import critical_value, _count, _probability


def binary_paths(steps: tuple[float, ...]) -> np.ndarray:
    """All equally probable independent symmetric two-point daily paths."""
    if not steps or any(not 0 <= s < 1 for s in steps):
        raise ValueError("invalid daily amplitude")
    signs = np.array(list(product((-1, 1), repeat=len(steps))))
    return np.prod(1 + np.asarray(steps) * signs, axis=1) - 1


def paired_rank_ic(first: np.ndarray, second: np.ndarray) -> float:
    """Mean two-name rank IC for a fixed higher score on the first name."""
    a, b = np.broadcast_arrays(first, second)
    if not a.size or not np.isfinite(a).all() or not np.isfinite(b).all() or (a == b).any():
        raise ValueError("missing, invalid or tied two-name outcome")
    return float(np.sign(a - b).mean())


@dataclass(frozen=True)
class SearchComparison:
    seasons: int
    fixed_cutoff: float
    adaptive_cutoff: float
    adaptive_using_fixed: int
    adaptive_using_own: int
    fixed_using_own: int
    independent_winner: int


def _run(rng: np.random.Generator, seasons: int, rho: float) -> tuple[np.ndarray, np.ndarray]:
    # Last axis: A is the only visible search score, B is the independent
    # counterfactual. Parent indices, survivor decisions and scheduling use A.
    maxima = np.full((seasons, 2), -np.inf)
    winner_b = np.zeros(seasons)
    rows = np.arange(seasons)
    innovation = math.sqrt(1 - rho * rho)
    for rounds, quotas in ((28, (8, 8, 4)), (31, (12,))):
        parents = np.zeros((seasons, len(quotas), 2))
        gains = np.zeros((seasons, len(quotas)))
        for step in range(rounds):
            order = np.argsort(-gains, axis=1, kind="stable")
            islands = np.repeat(order, quotas, axis=1)
            draws = rng.standard_normal((seasons, sum(quotas), 2))
            if step:
                draws = rho * parents[rows[:, None], islands] + innovation * draws
            best = draws[rows, np.argmax(draws[:, :, 0], axis=1)]
            replace = best[:, 0] > maxima[:, 0]
            winner_b[replace] = best[replace, 1]
            maxima = np.maximum(maxima, draws.max(axis=1))
            for k in range(len(quotas)):
                candidates = np.where(islands == k, draws[:, :, 0], -np.inf)
                chosen = draws[rows, np.argmax(candidates, axis=1)]
                gains[:, k] = np.maximum(0., chosen[:, 0] - parents[:, k, 0])
                if step == 0:
                    parents[:, k] = chosen
                else:
                    improved = gains[:, k] > 0
                    parents[improved, k] = chosen[improved]
    return maxima, winner_b


def compare_search(rho: float, *, seasons: int = 10_000, seed: int = 110926,
                   alpha: float = .05) -> SearchComparison:
    """Compare searching vs rescoring a frozen ancestry on synthetic Gaussian scores.

    Two consecutive batches use disjoint draws. A batch is vectorized over
    seasons, so changing its size changes the realized RNG mapping. This does
    not estimate the false-promotion rate of the real two-arm policy.
    """
    _count(seasons)
    _probability(alpha)
    if seasons == 0 or not -1 < rho < 1:
        raise ValueError("need a non-degenerate experiment")
    rng = np.random.Generator(np.random.PCG64(seed))
    calibration, _ = _run(rng, seasons, rho)
    adaptive = critical_value(calibration[:, 0], alpha)
    fixed = critical_value(calibration[:, 1], alpha)
    held, winner = _run(rng, seasons, rho)
    return SearchComparison(
        seasons, fixed, adaptive,
        int((held[:, 0] > fixed).sum()), int((held[:, 0] > adaptive).sum()),
        int((held[:, 1] > fixed).sum()), int((winner > norm.isf(alpha)).sum()),
    )
