"""P08a synthetic G2-A archive. The evaluator owns this state, never the proposer."""
from __future__ import annotations

from collections import defaultdict
from dataclasses import asdict
from math import isfinite
from random import Random

from .gates import archive_cell
from .search_types import Candidate, ISLANDS


def _rank(c):
    return -c.fitness, c.identity, c.request


def _objectives(c):
    # All four objectives are now minimized.
    return -c.ir, c.turnover, c.correlation, c.complexity


def _retain(pool):
    """Best fitness plus up to two nondominated alternatives from this batch.

    Equal objective vectors get a single representative. The elite keeps its
    seat even if another candidate dominates it on the four auxiliary axes.
    """
    ranked = sorted(pool, key=_rank)
    vectors = {}
    for candidate in ranked:
        vectors.setdefault(_objectives(candidate), candidate)
    retained = [ranked[0]]
    for vector, candidate in vectors.items():
        if candidate is ranked[0]:
            continue
        if any(other != vector and all(a <= b for a, b in zip(other, vector))
               for other in vectors):
            continue
        retained.append(candidate)
        if len(retained) == 3:
            break
    return tuple(retained)


class Archive:
    """One frozen universe and book. Stage changes require fresh paid evaluations.

    Only fully measured, hard-clear training receipts enter this API. A backup
    must already occupy a seat or clear the same round-start hurdle as the
    winner. Neither backup retention nor occupancy earns a reward.
    """

    def __init__(self, *, epsilon: float, empty_floor: float):
        if any(type(v) not in (float, int) or not isfinite(v)
               for v in (epsilon, empty_floor)) or epsilon < 0:
            raise ValueError("explicit archive parameters required")
        self.epsilon = epsilon
        self.empty_floor = empty_floor
        self._cells: dict[tuple[str, int, int], tuple[Candidate, ...]] = {}
        self._children: dict[str, int] = {}

    def update(self, candidates: list[Candidate]) -> list[tuple[Candidate, float]]:
        """Simultaneous batch. Return one winner and prior *LCB* per changed cell."""
        if (any(type(c) is not Candidate for c in candidates) or
                len({c.request for c in candidates}) != len(candidates)):
            raise ValueError("expected unique training receipts")
        seen = {c.identity for seats in self._cells.values() for c in seats}
        newcomers = defaultdict(list)
        # Repeated identity: first booked request, never best observed score.
        for c in sorted(candidates, key=lambda x: x.request):
            if c.identity in seen:
                continue
            seen.add(c.identity)
            coords = archive_cell(c.island, c.turnover, c.correlation)
            if coords is None:
                continue
            key = tuple(coords)
            old = self._cells.get(key)
            threshold = old[0].fitness if old else self.empty_floor
            if c.fitness > threshold + self.epsilon:
                newcomers[key].append(c)

        changes = []
        for key in sorted(newcomers):
            old = self._cells.get(key, ())
            retained = _retain([*old, *newcomers[key]])
            self._cells[key] = retained
            changes.append((retained[0], old[0].lcb if old else 0.))
        return changes

    def best(self, island: str) -> Candidate | None:
        if island not in ISLANDS:
            raise ValueError("unknown island")
        return min((seats[0] for key, seats in self._cells.items() if key[0] == island),
                   key=_rank, default=None)

    def parents(self, island: str, seeds: tuple[str, ...], n: int, *,
                seed: int, reset: bool = False) -> list[str]:
        """Draw from this island only. Reset changes the parent pool for one draw batch.

        A synthetic seed weighs 1. Measured quality is excess fitness over the
        explicit empty floor. Each draw reduces that identity's next weight.
        """
        if (island not in ISLANDS or type(n) is not int or n < 0 or type(seed) is not int
                or type(reset) is not bool or type(seeds) is not tuple
                or any(not isinstance(s, str) or not s.strip() for s in seeds)
                or len(set(seeds)) != len(seeds)):
            raise ValueError("bad parent draw")
        pool = [c for key, seats in self._cells.items() if key[0] == island for c in seats]
        if reset and pool:
            pool = [self.best(island)]
        quality = dict.fromkeys(seeds, 1.) if not pool or reset else {}
        quality.update({c.identity: c.fitness - self.empty_floor for c in pool})
        if n and not quality:
            raise ValueError("no parents or seeds")
        ids = sorted(quality)
        rng = Random(seed)
        chosen = []
        for _ in range(n):
            weights = [quality[x] / (1 + self._children.get(x, 0)) for x in ids]
            parent = rng.choices(ids, weights=weights)[0]
            chosen.append(parent)
            self._children[parent] = self._children.get(parent, 0) + 1
        return chosen

    def snapshot(self):
        """Detached private audit snapshot. Recovery replays the ordered events."""
        cells = {f"{i}:{t}:{r}": [dict(asdict(c), tokens=list(c.tokens)) for c in seats]
                 for (i, t, r), seats in sorted(self._cells.items())}
        return dict(cells=cells, active=sum(map(len, cells.values())),
                    children=dict(sorted(self._children.items())),
                    epsilon=self.epsilon, empty_floor=self.empty_floor)
