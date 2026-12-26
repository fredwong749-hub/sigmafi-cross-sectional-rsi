"""Deterministic season diagnostics. These are not authorization to mine."""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
import math

from .calibration import IncompleteEvidence, _count, _ids


def check_quota(quotas: Sequence[int]) -> None:
    if (len(quotas) != 3 or any(type(q) is not int or not 1 <= q <= 8 for q in quotas)
            or sum(quotas) != 20):
        raise ValueError("invalid island allocation")


def archive_size(cells: Mapping[tuple[int, int, int], Sequence[str]]) -> int:
    """Keys are zero-based island, turnover, correlation. Elite is first."""
    seen = set()
    for key, entries in cells.items():
        if len(key) != 3 or any(type(i) is not int or i not in range(3) for i in key):
            raise ValueError("invalid archive cell")
        if len(entries) > 3 or seen.intersection(entries):
            raise ValueError("oversized cell or replicated identity")
        _ids(entries)
        seen.update(entries)
    return len(seen)


def promotable(turnover: float, *, train_pass: bool, validation_pass: bool,
               correlation_pass: bool) -> bool:
    """Eligibility only. A parent in a high-turnover bin need not be eligible."""
    if not math.isfinite(turnover) or turnover < 0:
        raise ValueError("invalid turnover")
    if not all(type(v) is bool for v in (train_pass, validation_pass, correlation_pass)):
        raise IncompleteEvidence("missing promotion decision")
    return turnover < .5 and train_pass and validation_pass and correlation_pass


@dataclass(frozen=True)
class Improvement:
    cell: str
    new_lcb: float
    prior_lcb: float
    promoted: bool | None


def island_reward(winners: Sequence[Improvement], *, quota: int, scale: float,
                  protocol: str) -> float:
    """One winning entry per cell, measured against the frozen pre-round elite.

    Legacy promotions count twice and do not earn improvement points again.
    The HC6 candidate is insensitive to the entire validation input.
    """
    if protocol not in ("legacy", "HC6"):
        raise ValueError("unknown feedback policy")
    _count(quota)
    if not 4 <= quota <= 8 or len(winners) > quota or not math.isfinite(scale) or scale <= 0:
        raise ValueError("invalid quota, scale or winner count")
    if winners:
        _ids([w.cell for w in winners])
    score = 0.
    for w in winners:
        if not math.isfinite(w.prior_lcb) or not math.isfinite(w.new_lcb):
            raise IncompleteEvidence("incomplete quality data")
        if protocol == "legacy":
            if type(w.promoted) is not bool:
                raise IncompleteEvidence("missing legacy promotion bit")
            if w.promoted:
                score += 2
                continue
        score += min(1., max(0., (w.new_lcb - max(0., w.prior_lcb)) / scale))
    return score / quota


def bernoulli_observation(reward: float) -> int:
    """Reject fractional or out-of-support rewards, never clip to fit a model."""
    if reward not in (0, 1):
        raise ValueError("island rewards are not Bernoulli observations")
    return int(reward)


def control_restart(no_acceptances: int, seed_corr: float, ordered_pool: Sequence[str],
                    *, charged: int) -> tuple[str | None, int]:
    """Take the frozen head of the G1-D dormancy pool, keeping the trial count."""
    _count(charged)
    _count(no_acceptances)
    if not -1 <= seed_corr <= 1 or len(ordered_pool) > 12:
        raise ValueError("bad seed correlation or pool size")
    if ordered_pool:
        _ids(ordered_pool)
    if no_acceptances < 30 and abs(seed_corr) <= .85:
        return None, charged
    if not ordered_pool:
        raise IncompleteEvidence("required restart without a signed seed")
    return ordered_pool[0], charged


@dataclass(frozen=True)
class Arm:
    evaluated: int
    screened: int
    promoted: int

    def __post_init__(self):
        for n in (self.evaluated, self.screened, self.promoted):
            _count(n)
        if self.evaluated == 0 or not self.promoted <= self.screened <= self.evaluated:
            raise IncompleteEvidence("invalid arm totals")

    @property
    def s(self) -> float:
        return self.screened * 100 / self.evaluated

    @property
    def h(self) -> float:
        return self.promoted * 100 / self.evaluated


def organization(main: Arm, control: Arm, attributed: int | None, *,
                 protocol_valid: bool) -> str:
    """Attribute by union before calling. Never default an invalid season."""
    if (not isinstance(main, Arm) or not isinstance(control, Arm)
            or protocol_valid is not True or type(attributed) is not int
            or not 0 <= attributed <= main.promoted):
        raise IncompleteEvidence("invalid protocol or attribution")
    if (main.evaluated > 560 or control.evaluated > 372
            or main.promoted > 28 or control.promoted > 27):
        raise IncompleteEvidence("budget violation")
    # Cross-multiply at the 2x and 1.25x boundaries, avoiding a ratio at H=0.
    hm, hc = main.promoted * control.evaluated, control.promoted * main.evaluated
    sm, sc = main.screened * control.evaluated, control.screened * main.evaluated
    if hm >= 2 * hc and main.promoted >= 4 and 4 * sm >= 5 * sc and attributed >= 1:
        return "G2-A"
    if (hm <= hc and 4 * sm <= 5 * sc) or (main.promoted <= 1 and control.promoted >= 2):
        return "G1-D"
    return "INCONCLUSIVE_DEFAULT_G1-D"


@dataclass(frozen=True)
class Outcome:
    """Visibility is the last candidate slot observed when the result arrived."""
    screened: bool | None
    visible_after: int | None
    submitted: bool = False
    validation: bool | None = None

    def __post_init__(self):
        if type(self.submitted) is not bool:
            raise IncompleteEvidence("submission status unknown")
        if (self.validation is not None and
                (type(self.validation) is not bool or not self.submitted)):
            raise IncompleteEvidence("validation without submission")
        if (self.screened is not None and type(self.screened) is not bool
                or (self.screened is None) != (self.visible_after is None)):
            raise IncompleteEvidence("screen verdict and visibility must be paired")


@dataclass(frozen=True)
class Prefix:
    complete_rounds: int
    open_slots: int
    first: tuple[bool | None, ...]
    second: tuple[bool | None, ...]

    @property
    def slope(self) -> float | None:
        if None in self.first or None in self.second:
            return None
        return 100 * (sum(self.second) / len(self.second) - sum(self.first) / len(self.first))


def main_prefix(ordered: Sequence[Outcome], *, cutoff: int = 372) -> Prefix:
    """Booked slot order only. Never backfill a verdict earned after cutoff."""
    _count(cutoff)
    if not 2 <= cutoff <= min(len(ordered), 560) or cutoff % 2:
        raise IncompleteEvidence("need two equal halves of the observed prefix")
    verdicts = []
    for slot, outcome in enumerate(ordered[:cutoff], 1):
        when = outcome.visible_after
        if when is not None and (type(when) is not int or when < slot):
            raise IncompleteEvidence("impossible outcome time")
        verdicts.append(outcome.screened if when is not None and when <= cutoff else None)
    mid = cutoff // 2
    return Prefix(*divmod(cutoff, 20), tuple(verdicts[:mid]), tuple(verdicts[mid:]))


def shadow_support(evaluated: int, covered: int, positives: int,
                   negatives: int) -> tuple[bool, bool]:
    """Only the coverage and sample-size components of the five shadow gates."""
    for v in (evaluated, covered, positives, negatives):
        _count(v)
    if (not 0 < evaluated <= 932 or covered > evaluated
            or positives + negatives > min(covered, 55)):
        raise IncompleteEvidence("invalid shadow counts")
    return (100 * covered >= 95 * evaluated,
            positives + negatives >= 30 and min(positives, negatives) >= 8)


@dataclass(frozen=True)
class Discovery:
    candidate: str
    mechanism: str
    trading_group: str
    claimed_independent: bool


@dataclass(frozen=True)
class Attribution:
    candidates: int
    mechanisms: int
    trading_groups: int
    excess_claims: int
    true_families: int
    false_families: int
    unknown_families: int

    @property
    def false_share_bounds(self) -> tuple[float, float]:
        denom = max(self.mechanisms, 1)
        return self.false_families / denom, (self.false_families + self.unknown_families) / denom


def attribute(discoveries: Sequence[Discovery],
              truth: Mapping[str, bool | None]) -> Attribution:
    """Use oracle truth in the declared regime; None means attribution unknown."""
    if discoveries:
        _ids([d.candidate for d in discoveries])
    mechanisms = set()
    groups = set()
    claims = set()
    excess = 0
    for d in discoveries:
        if not d.mechanism or not d.trading_group or d.mechanism not in truth:
            raise IncompleteEvidence("unregistered attribution")
        if type(d.claimed_independent) is not bool:
            raise IncompleteEvidence("independence claim missing")
        if truth[d.mechanism] is not None and type(truth[d.mechanism]) is not bool:
            raise ValueError("invalid oracle label")
        mechanisms.add(d.mechanism)
        groups.add(d.trading_group)
        if d.claimed_independent:
            excess += d.mechanism in claims
            claims.add(d.mechanism)
    return Attribution(len(discoveries), len(mechanisms), len(groups), excess,
                       sum(truth[m] is True for m in mechanisms),
                       sum(truth[m] is False for m in mechanisms),
                       sum(truth[m] is None for m in mechanisms))
