"""Reproducible RD19 synthetic source shock, independent of all strategy inputs."""
from __future__ import annotations

import numpy as np
from scipy.stats import rankdata


def synthetic_market(rng: np.random.Generator):
    """Draw 260 weekly panels. Columns are X, Z, future innovation and 9 noises."""
    z = rng.standard_normal((260, 234, 12))
    x, other, epsilon = z[:, :, 0], z[:, :, 1], z[:, :, 2]
    factors = np.sqrt(.6) * x[:, :, None] + np.sqrt(.4) * z[:, :, 3:]
    first = np.arange(len(x))[:, None] < 130
    labels = np.where(first, .025, -.01) * x + np.where(first, .01, .025) * other + epsilon
    return factors, other, labels


def frozen_scores(factors: np.ndarray, other: np.ndarray) -> np.ndarray:
    """Columns: first proxy + Z, equal columns, equal sources, G, Z."""
    group = factors.mean(axis=2)
    return np.stack((factors[:, :, 0] + other, factors.shape[2] * group + other,
                     group + other, group, other), axis=2)


def _weekly_rank_z(values: np.ndarray) -> np.ndarray:
    ranks = rankdata(values, axis=1, nan_policy="raise")
    return (ranks - ranks.mean(axis=1, keepdims=True)) / ranks.std(axis=1, keepdims=True)


def weekly_ic(scores: np.ndarray, labels: np.ndarray) -> np.ndarray:
    if scores.ndim != 3 or labels.shape != scores.shape[:2]:
        raise ValueError("unaligned synthetic panel")
    return (_weekly_rank_z(scores) * _weekly_rank_z(labels)[:, :, None]).mean(axis=1)


def run_stress() -> dict:
    """Reproduce the diagnostic in research-astra-10 §9, without any trading."""
    rng = np.random.Generator(np.random.PCG64(100926))
    paths = []
    for world in range(64):
        factors, other, labels = synthetic_market(rng)
        if world == 0:
            ranked = _weekly_rank_z(factors).reshape(-1, 9)
            pairs = (ranked.T @ ranked / len(ranked))[np.triu_indices(9, 1)]
        ic = weekly_ic(frozen_scores(factors, other), labels).reshape(2, 130, 5)
        mean = ic.mean(axis=1)
        paths.append(np.stack((mean, mean / ic.std(axis=1, ddof=1))))
    results = np.stack(paths)
    delta = results[:, 1, :, 2] - results[:, 1, :, 1]
    return {"mean_ic": results[:, 0].mean(axis=0),
            "mean_icir": results[:, 1].mean(axis=0),
            "pairs": pairs, "wins": (delta > 0).sum(axis=0),
            "paired_delta": delta.mean(axis=0),
            "paired_se": delta.std(axis=0, ddof=1) / np.sqrt(len(paths))}


if __name__ == "__main__":
    for name, value in run_stress().items():
        print(name, value)
