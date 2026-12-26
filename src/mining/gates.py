"""P06a diagnostic gates. Never a release, holdout or trading capability."""
from __future__ import annotations

from dataclasses import dataclass
from math import fsum, isfinite
from statistics import mean, NormalDist
from typing import Mapping

from .inventory import config

PENALTIES = ("crowding", "complexity", "turnover", "exposure", "cost_share")
STATES = ("REJECT", "INCOMPLETE", "UNRESOLVED", "PASS")
RULES = "T2.5/synthetic-1"


def _number(x):
    return type(x) in (int, float) and isfinite(x)


def _combine(checks):
    return next(s for s in STATES if s in checks)


def _condition(b):
    if b is None:
        return "INCOMPLETE"
    if type(b) is not bool:
        raise ValueError("a gate requires a boolean or missing evidence")
    return "PASS" if b else "REJECT"


@dataclass(frozen=True)
class Evidence:
    """Exact values, never rounded inputs. None means evidence unavailable."""
    mean_ic: float | None = None
    icir: float | None = None
    t_nw: float | None = None
    sharpe: float | None = None
    turnover: float | None = None
    gross: float | None = None
    costs: float | None = None
    dsr: float | None = None
    pbo: float | None = None
    family_verified: bool | None = None
    matrix_verified: bool | None = None
    data_ok: bool | None = None
    borrow_ok: bool | None = None
    execution_ok: bool | None = None
    no_hard_failure: bool | None = None
    sharpe_unit: str | None = None
    turnover_basis: str | None = None
    # Only for offline analysis of the conflicting live rules.
    promoted: bool | None = None
    holdout_pass: bool | None = None
    post_cutoff: bool | None = None
    cost_review: bool | None = None
    paper_months: int | None = None

    def __post_init__(self):
        for key in ("mean_ic", "icir", "t_nw", "sharpe", "turnover", "gross", "costs", "dsr", "pbo"):
            x = getattr(self, key)
            if x is None:
                continue
            if (not _number(x) or (key in ("dsr", "pbo") and not 0 <= x <= 1)
                    or (key == "turnover" and x < 0) or (key == "mean_ic" and abs(x) > 1)):
                raise ValueError(key)
        if self.paper_months is not None and (type(self.paper_months) is not int or self.paper_months < 0):
            raise ValueError("paper months")
        if self.sharpe_unit not in ("weekly", "annual", None):
            raise ValueError("bad Sharpe unit")
        if self.turnover_basis not in ("target", "actual", None):
            raise ValueError("bad turnover basis")


def judge(x: Evidence, stage: str):
    """Round-end HC6 shortlist, sealed training gates, or offline E04 comparison.

    BH membership is a separate family report. The family protocol must exist,
    but no undocumented requirement of a BH discovery is added to T2 §5.1.
    """
    if stage not in ("round", "train", "live"):
        raise ValueError("unknown decision stage")
    cfg = config()
    live = stage == "live"
    rows = {}

    def note(key, value, op, limit, status):
        rows[key] = dict(value=value, comparator=op, threshold=limit, status=status)

    def compare(key, v, op, limit):
        hit = None if v is None else {">=": v >= limit, ">": v > limit,
                                       "<": v < limit, "<=": v <= limit}[op]
        note(key, v, op, limit, _condition(hit))
        return hit

    for k in ("data_ok", "borrow_ok", "execution_ok", "no_hard_failure"):
        value = getattr(x, k)
        note(k, value, "is", True, _condition(value))
    compare("mean_ic", x.mean_ic, ">" if live else ">=", 0 if live else cfg["ic.mean_ic_min"])
    compare("icir", x.icir, ">=", cfg["ic.icir_min"])
    if x.sharpe_unit is None:
        note("sharpe", x.sharpe, "unit", None, "UNRESOLVED")
    else:
        compare("sharpe", x.sharpe, ">=", .5 if live else cfg["portfolio.net_sharpe_min"])
    if not live:
        if x.turnover_basis is None:
            note("turnover", x.turnover, "basis", None, "UNRESOLVED")
        else:
            compare("turnover", x.turnover, "<", cfg["portfolio.weekly_one_way_turnover_max"])
    else:
        for k in ("promoted", "holdout_pass", "post_cutoff", "cost_review"):
            note(k, getattr(x, k), "is", True, _condition(getattr(x, k)))
        compare("paper_months", x.paper_months, ">=", 3)
    compare("gross", x.gross, ">", 0)
    ratio = None if x.gross is None or x.gross <= 0 or x.costs is None else x.costs/x.gross
    compare("cost_share", ratio, "<", cfg["portfolio.cost_share_of_gross_max"])
    if stage != "round":
        for k in ("matrix_verified", "family_verified"):
            b = getattr(x, k)
            _condition(b)
            note(k, b, "verified", True, "PASS" if b else "INCOMPLETE")
        compare("pbo", x.pbo, "<", cfg["multiple_testing.pbo_max"] if live else .35)
        compare("batch_veto", x.pbo, "<=", .50)
    branches = None
    if live:
        limit_t, limit_d = cfg["ic.t_nw_live"], cfg["multiple_testing.dsr_live"]
        if x.t_nw is None or x.dsr is None:
            consensus = "INCOMPLETE"
        else:
            t, d = x.t_nw >= limit_t, x.dsr >= limit_d
            branches = dict(original_or=t or d, mandatory_dsr=d, joint=t and d)
            consensus = _condition(d) if len(set(branches.values())) == 1 else "UNRESOLVED"
        note("E04", [x.t_nw, x.dsr], "parallel", [limit_t, limit_d], consensus)
    else:
        compare("t_nw", x.t_nw, ">=", cfg["ic.t_nw_screen"])
        if stage == "train":
            compare("dsr", x.dsr, ">=", cfg["multiple_testing.dsr_screen"])
    status = _combine({v["status"] for v in rows.values()})
    if stage == "round" and status == "PASS":
        status = "ELIGIBLE"
    return dict(rules=RULES, stage=stage, status=status, rows=rows, branches=branches,
                sharpe_unit=x.sharpe_unit, turnover_basis=x.turnover_basis,
                gross=x.gross, costs=x.costs, deferred=["dsr", "pbo", "family"] if stage == "round" else [],
                authorizes_mining=False, authorizes_trading=False)


def book_gate(expected, signed_weekly: Mapping, *, min_weeks: int):
    """Check every named comparator. Average the signed ICs before absolute value."""
    if (not expected or len(set(expected)) != len(expected) or type(min_weeks) is not int
            or min_weeks < 1 or set(expected) != set(signed_weekly)):
        return dict(status="INCOMPLETE", maximum=None, correlations={})
    values = {}
    for key in expected:
        v = signed_weekly[key]
        if len(v) < min_weeks or any(not _number(x) or abs(x) > 1 for x in v):
            return dict(status="INCOMPLETE", maximum=None, correlations={})
        values[key] = mean(v)
    maximum = max(map(abs, values.values()))
    return dict(status=_condition(maximum <= .70), maximum=maximum, correlations=values)


def archive_cell(island, turnover, correlation):
    """Frozen training-book coordinates, independent of promotion eligibility."""
    if island not in ("value", "momentum", "event"):
        raise ValueError("unknown island")
    if turnover is None or correlation is None:
        return None
    if not (_number(turnover) and turnover >= 0 and _number(correlation) and 0 <= correlation <= 1):
        raise ValueError("invalid coordinates")
    if correlation > .85:
        return None
    return [island, 0 if turnover < .20 else 1 if turnover <= .50 else 2,
            0 if correlation < .30 else 1 if correlation <= .70 else 2]


def archive(*, arm, island, turnover, correlation, lcb, penalties, epsilon, incumbent,
            hard_clear, empty_floor=None):
    """Per-candidate comparison. No implied empty-cell threshold or B-arm archive."""
    if arm not in ("main", "control") or island not in ("value", "momentum", "event"):
        raise ValueError("unknown arm or island")
    if any(x is not None and not _number(x)
           for x in (turnover, correlation, lcb, epsilon, incumbent, empty_floor)):
        raise ValueError("invalid archive measurement")
    if ((turnover is not None and turnover < 0) or (epsilon is not None and epsilon < 0)
            or (correlation is not None and not 0 <= correlation <= 1)):
        raise ValueError("invalid archive domain")
    if penalties is not None and (set(penalties) != set(PENALTIES) or
                                  any(not _number(v) or v < 0 for v in penalties.values())):
        raise ValueError("five nonnegative penalties required")
    cell = archive_cell(island, turnover, correlation) if arm == "main" else None
    cutoff = incumbent if incumbent is not None else empty_floor
    score = None if lcb is None or penalties is None else lcb - fsum(penalties.values())
    if score is not None and not isfinite(score):
        raise ValueError("fitness overflow")
    eligible = _condition(hard_clear)
    if eligible == "PASS":
        if None in (score, epsilon, turnover, correlation, cutoff):
            eligible = "INCOMPLETE"
        elif arm == "main" and cell is None:
            eligible = "REJECT"
        else:
            eligible = _condition(score > cutoff + epsilon)
    return dict(status=eligible, cell=cell, fitness=score, lcb=lcb, penalties=penalties,
                threshold=cutoff, epsilon=epsilon, incumbent=incumbent,
                entered=arm == "main" and eligible == "PASS",
                beats_control=arm == "control" and eligible == "PASS")


def bonferroni(charged, alpha=.05):
    if type(charged) is not int or charged <= 0 or not _number(alpha) or not 0 < alpha < 1:
        raise ValueError("invalid disclosure inputs")
    return dict(charged=charged, alpha=alpha, z=-NormalDist().inv_cdf(alpha/(2*charged)),
                disclosure_only=True)
