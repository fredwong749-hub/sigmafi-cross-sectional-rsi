"""Synthetic G1-D. Private search state and receipts stay with the scheduler.

Only proposer_view() crosses the proposal boundary. The caller supplies paid,
fully evaluated, hard-clear control rows and their same-window correlations.
Invalid or failed rows still count in the caller's trial ledger. Nothing in this
module reads labels, issues a promotion or adds/removes a trial.
"""
from dataclasses import dataclass, replace
from math import isfinite

from .ledger import Rejected
from .search_types import Candidate


def _rank(x):
    return -x.fitness, x.identity, x.request


def _rho(pairs, x, y):
    v = pairs.get(tuple(sorted((x.identity, y.identity))))
    if v is not None and (type(v) not in (float, int) or not -1 <= v <= 1):
        raise Rejected("invalid pairwise correlation")
    return None if v is None else abs(v)


def _reason(x, refs, pairs):
    """Synthetic slash policy: require both cutoffs against every reference."""
    if x.lcb <= 0:
        return "NONPOSITIVE_LCB"
    a = set(x.tokens)
    for y in refs:
        if x.identity == y.identity:
            return "DUPLICATE"
        b = set(y.tokens)
        rho = _rho(pairs, x, y)
        if not a or not b or rho is None:
            return "MISSING_EVIDENCE"
        if rho > .5 or len(a & b) / len(a | b) > .5:
            return "SIMILAR"
    return None


@dataclass(frozen=True)
class Dormant:
    """One control incumbent. A restart changes the parent, never the hurdle.

    Synthetic choices: rank sleepers by training fitness, tie-break by canonical
    identity then locked request. Greedy top 12 over prior pool and new receipts.
    The initial seed is also the declared fallback when no sleeper is eligible.
    """
    branch: str
    epsilon: float
    seed: Candidate
    incumbent: Candidate | None = None
    parent: Candidate | None = None
    pool: tuple[Candidate, ...] = ()
    generation: int = 0
    stagnant: int = 0

    def __post_init__(self):
        if (self.branch not in ("hc6", "original") or type(self.epsilon) not in (float, int)
                or not isfinite(self.epsilon) or self.epsilon < 0 or type(self.seed) is not Candidate
                or type(self.generation) is not int or not 0 <= self.generation <= 31
                or type(self.stagnant) is not int or not 0 <= self.stagnant <= min(self.generation, 29)):
            raise Rejected("invalid control policy or counters")
        if not self.generation:
            if self.incumbent or self.parent or self.pool:
                raise Rejected("unexpected warm start")
            object.__setattr__(self, "incumbent", self.seed)
            object.__setattr__(self, "parent", self.seed)
        if (type(self.incumbent) is not Candidate or type(self.parent) is not Candidate
                or type(self.pool) is not tuple or len(self.pool) > 12
                or any(type(x) is not Candidate or x.lcb <= 0 for x in self.pool)
                or len({x.identity for x in self.pool}) != len(self.pool)):
            raise Rejected("invalid control state")

    def proposer_view(self) -> str:
        return self.parent.identity

    def step(self, rows, *, pairwise: dict[tuple[str, str], float],
             promotion: str | None = None):
        """Advance a generation. promotion is an original-branch fixture only.

        For the original arithmetic example None means no confirmed promotion,
        not a negative validation label. An unconfirmed challenger cannot become
        the parent through either the acceptance or same-round restart path.
        """
        if (self.generation >= 31 or not isinstance(rows, (list, tuple)) or len(rows) > 12
                or any(type(x) is not Candidate for x in rows)
                or len({x.request for x in rows}) != len(rows) or not isinstance(pairwise, dict)):
            raise Rejected("invalid control generation")
        if {x.request for x in rows}.intersection(x.request for x in self.pool):
            raise Rejected("reused dormant receipt")
        # Re-evaluation is still a charged trial, not a free redraw of an
        # active score. Keep the first locked request per new identity.
        seen = {x.identity for x in (self.seed, self.incumbent, self.parent, *self.pool)}
        decisions, unique = {}, []
        for x in sorted(rows, key=lambda v: v.request):
            if x.identity in seen:
                decisions[x.request] = "DUPLICATE"
                continue
            seen.add(x.identity)
            unique.append(x)
        rows = sorted(unique, key=_rank)
        seed_corr = {}
        for x in rows:
            rho = _rho(pairwise, x, self.seed)
            if rho is None:
                raise Rejected("missing seed correlation")
            seed_corr[x.request] = rho

        hurdle = self.incumbent.fitness + self.epsilon
        if not isfinite(hurdle):
            raise Rejected("invalid hurdle")
        best = next((x for x in rows if x.eligible and x.turnover < .50 and x.correlation <= .70
                     and x.fitness > hurdle), None)
        if promotion is not None and (self.branch != "original" or best is None
                                      or type(promotion) is not str or best.request != promotion):
            raise Rejected("unexpected control promotion")
        accepted = best if self.branch == "hc6" or promotion is not None else None
        incumbent = accepted or self.incumbent
        parent = accepted or self.parent
        stagnant = 0 if accepted else self.stagnant + 1

        refs = [self.seed, incumbent, parent]
        pool = []
        for x in sorted((*self.pool, *rows), key=_rank):
            if best and x.identity == best.identity:
                reason = "ACCEPTED" if accepted else "ROLLED_BACK"
            else:
                reason = "CAPACITY" if len(pool) >= 12 else _reason(x, refs + pool, pairwise)
            if reason is None:
                pool.append(x)
            decisions[x.request] = reason or "RETAIN"

        causes = []
        if stagnant >= 30:
            causes.append("NO_ACCEPTANCE")
        if any(v > .85 for v in seed_corr.values()):
            causes.append("SEED_CORRELATION")
        source = None
        if causes:
            source = "DORMANT" if pool else "FROZEN_SEED"
            parent = pool.pop(0) if pool else self.seed
        state = replace(self, generation=self.generation+1, incumbent=incumbent,
                        parent=parent, pool=tuple(pool), stagnant=0 if causes else stagnant)
        event = dict(branch=self.branch, generation=state.generation, hurdle=hurdle,
                     challenger=best.request if best else None,
                     accepted=accepted.request if accepted else None,
                     rollback=best is not None and accepted is None,
                     seed_correlations=seed_corr, no_acceptances=stagnant,
                     decisions=decisions, pool=[x.request for x in state.pool],
                     restart=bool(causes), causes=causes, source=source,
                     previous_parent=self.parent.request, parent=parent.request,
                     incumbent=incumbent.request, trial_delta=0)
        return state, event
