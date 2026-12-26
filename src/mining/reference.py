"""Predeclared synthetic reference exposures. No validation, labels or fitting."""
from .controls import rank_ic
from .gates import book_gate
from .ledger import Rejected


def reference(locks):
    series = {"rotation-7": [], "rotation-11": []}
    for lock in locks:
        values = lock["oriented"]
        universe = sorted(values)
        pairs = [(i, values[s]) for i, s in enumerate(universe) if values[s] is not None]
        for step in (7, 11):
            key = f"rotation-{step}"
            try:
                v = rank_ic([value for _, value in pairs],
                            [(step*i) % len(universe) for i, _ in pairs])
            except Rejected:
                v = None
            series[key].append(v)
    return dict(book_gate(("rotation-7", "rotation-11"), series, min_weeks=7),
                weekly=series)
