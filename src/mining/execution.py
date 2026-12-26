"""Single-currency research replay. All rates are decimal, all timestamps aware.

Quantities are signed shares, with fractional fills permitted for simulations.
The caller supplies a locked target BEFORE accessing the independent result
channel. No live orders, funding defaults, imputed locates or close-price fills.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timedelta
from math import copysign, fsum, isfinite, sqrt
from statistics import mean, stdev
from typing import Mapping, Sequence

from .market import Calendar, Mode, Read, utc
from .market_prices import Tape, liquidity_tier


def _check(*values, lower=None):
    for x in values:
        if (isinstance(x, bool) or not isinstance(x, (int, float))
                or not isfinite(x) or (lower is not None and x < lower)):
            raise ValueError("invalid quantity or units")


@dataclass(frozen=True)
class Window:
    """Verified trading window. Older windows may be confirmed or corrected later."""
    price: float
    known_at: datetime
    source: str = "vwap"
    end_at: datetime | None = None

    @property
    def end(self):
        return utc(self.end_at if self.end_at is not None else self.known_at)

    def __post_init__(self):
        _check(self.price)
        if self.price <= 0 or self.source not in ("vwap", "close_volume_proxy"):
            raise ValueError("missing price or window basis")
        if self.end > utc(self.known_at):
            raise ValueError("unconfirmed trading window")

    @classmethod
    def from_tape(cls, tape: Tape, *, end_at: datetime, known_at: datetime):
        if tape.volume <= 0 or not tape.sources:
            raise ValueError("no eligible trades")
        return cls(tape.vwap, known_at, "vwap", end_at)


@dataclass(frozen=True)
class Terms:
    """Ex-ante ADV60 dollars, DAILY sigma, full relative spread, annual fee.

    available is confirmed *additional* locate capacity in shares, net of use.
    A single named source is selected per scenario for each cost component.
    """
    adv: float
    sigma: float
    spread: float | None
    known_at: datetime
    fee: float | None = None
    available: float | None = None
    locate: str | None = None
    expires: datetime | None = None
    recall: bool = False
    spread_source: str = "quoted"
    fee_source: str = "broker"
    commission_per_share: float = 0.

    def __post_init__(self):
        _check(self.adv, self.sigma, self.commission_per_share, lower=0)
        for x in (self.fee, self.available, self.spread):
            if x is not None:
                _check(x, lower=0)
        if (self.spread_source not in ("quoted", "effective", "proxy")
                or self.fee_source not in ("broker", "proxy")
                or type(self.recall) is not bool):
            raise ValueError("cost scenario")
        if self.spread is not None and self.spread >= 2:
            raise ValueError("full relative spread required")
        utc(self.known_at)
        if self.expires is not None:
            utc(self.expires)


@dataclass(frozen=True)
class Fill:
    old: float
    target: float
    filled: float
    end: float
    gap: float
    cost: float
    reason: str | None
    window: Window
    terms: Terms
    order_at: datetime
    nav: float
    spread_cost: float
    impact_cost: float
    commission: float

    @property
    def drift_weight(self):
        return self.old * self.window.price / self.nav

    @property
    def target_weight(self):
        return self.target * self.window.price / self.nav


def execute(old: float | None, target: float, window: Window, terms: Terms, *,
            order_at: datetime, nav: float, first=False, participation=.10,
            impact_y=.5, borrow_ban=.1, max_weight=1.) -> Fill:
    """Net external order for ONE name/window. Recheck every subsequent request.

    The 10% participation and Y=.5 are scenario inputs. T2/T3 scaling and
    single-name limits must come from the locked policy, not the realized tape.
    """
    if old is None and first:
        old = 0.
    if old is None or (first and old != 0):
        raise ValueError("prior position required except at inception")
    _check(old, target)
    _check(nav, participation, impact_y, borrow_ban, max_weight, lower=0)
    if nav == 0 or participation > 1:
        raise ValueError("invalid capacity")
    if not utc(terms.known_at) <= utc(order_at) <= window.end:
        raise ValueError("future terms or late order")
    if window.source != "vwap":
        raise ValueError("non-executable price basis")
    reason = None
    px = window.price
    max_order = participation * terms.adv / px
    max_position = min(max_weight * nav / px, max_order)
    if liquidity_tier(terms.adv) in ("T4", "T5"):
        max_position = 0.  # no new risk, existing inventory may only shrink
    if terms.recall and min(old, target) < 0:
        target = max(0., target)
        reason = "RECALL"
    # A cap never creates an order bigger than the submitted request.
    bounded = max(min(-max_position, old), min(max(max_position, old), target))
    if bounded != target:
        reason = reason or "POSITION_CAP"
    if bounded < min(old, 0.):
        add = 0.
        if terms.fee is None or terms.fee_source != "broker":
            reason = "NO_BROKER_FEE"
        elif terms.fee > borrow_ban:
            reason = "FEE_BAN"
        elif (not isinstance(terms.locate, str) or not terms.locate.strip()
              or terms.available is None or terms.expires is None
              or utc(terms.expires) <= utc(order_at)):
            reason = "NO_LOCATE"
        else:
            add = terms.available
            if min(old, 0.) - bounded > add:
                reason = "PARTIAL_LOCATE"
        bounded = max(bounded, min(old, 0.) - add)
    requested = bounded - old
    qty = copysign(min(abs(requested), max_order), requested)
    if qty != requested:
        reason = reason or "PARTICIPATION_CAP"
    if qty and terms.spread is None:
        reason, qty = "MISSING_SPREAD", 0.
    dollars = abs(qty) * px
    impact = dollars * impact_y * terms.sigma * sqrt(dollars / terms.adv) if dollars else 0.
    spread = dollars * terms.spread / 2 if dollars else 0.
    commission = abs(qty) * terms.commission_per_share
    cost = fsum((spread, impact, commission))
    _check(cost)
    end = old + qty
    return Fill(old, target, qty, end, abs(target - end), cost, reason,
                window, terms, utc(order_at), nav, spread, impact, commission)


def borrow_charge(notional: float, annual_fee: float, days: int) -> float:
    """One constant-rate, constant-notional interval. Sum intervals on changes."""
    _check(notional, annual_fee, lower=0)
    if type(days) is not int or days < 0:
        raise ValueError("actual calendar days required")
    return notional * annual_fee * days / 360


@dataclass(frozen=True)
class Label:
    entry: Window
    gross: float | None
    control: float | None
    known_at: datetime | None
    ratio: float
    horizon_end: datetime
    sensitivity: tuple[float, ...] = ()

    def before(self, boundary: datetime) -> float | None:
        return self.gross if self.known_at and self.known_at < utc(boundary) else None


def label(entry: Window, exit: Window | None, *, action_at: datetime | None,
          cash: float | None = 0., ratio=1., includes_cash=False,
          delisted=False, consideration: float | None = None,
          horizon_end: datetime | None = None) -> Label:
    """Cash and final disposal are USD per INITIAL share. One rights bridge.

    For a confirmed cash delisting there is no exit security. Unknown proceeds
    are reported only as sensitivity cases. Total-return series must already be
    certified compatible with the chosen VWAP windows; no second dividend.
    """
    _check(ratio)
    if ratio <= 0 or entry.source != "vwap":
        raise ValueError("invalid adjustment or entry basis")
    if cash is not None:
        _check(cash, lower=0)
    if delisted:
        if exit is not None or includes_cash or horizon_end is None:
            raise ValueError("cash disposal replaces exit stock value")
        last = utc(horizon_end)
        if last <= entry.end:
            raise ValueError("invalid disposal horizon")
        if consideration is None:
            return Label(entry, None, None, None, 0., last, (-1., -.3, 0.))
        _check(consideration, lower=0)
        final, ratio = consideration, 0.
    else:
        if consideration is not None or exit is None or exit.source != entry.source:
            raise ValueError("missing exit window or incompatible series")
        if exit.end <= entry.end or (horizon_end is not None and exit.end != utc(horizon_end)):
            raise ValueError("wrong execution horizon")
        final, last = ratio * exit.price, utc(exit.known_at)
    horizon = last if delisted else exit.end
    control = None if includes_cash or delisted else final / entry.price - 1
    if action_at is None or (cash is None and not includes_cash):
        return Label(entry, None, control, None, ratio, horizon)
    total = final if includes_cash else final + cash
    return Label(entry, total / entry.price - 1, control,
                 max(last, utc(entry.known_at), utc(action_at)), ratio, horizon)


@dataclass(frozen=True)
class Week:
    gross_pnl: float | None
    costs: float | None
    net_return: float | None
    end_nav: float | None
    known_at: datetime | None
    target_turnover: float
    turnover: float
    reasons: tuple[str, ...]
    trading: float
    borrow: float | None
    financing: float | None
    next_positions: dict[str, float] | None

    @property
    def cost_share(self):
        if self.gross_pnl is None or self.gross_pnl <= 0 or self.costs is None:
            return None
        return self.costs / self.gross_pnl


def settle(fills: Mapping[str, Fill], labels: Mapping[str, Label], *,
           nav: float, financing: float | None, financing_at: datetime | None,
           borrow: Mapping[str, float], borrow_at: datetime | None,
           boundary: datetime | None = None, cash_flow=0.,
           previous: Mapping[str, float] | None = None,
           overlap: int = 0, allocated: bool = False) -> Week:
    """One funded sleeve, one netting window, then mark-to-next-window.

    For simultaneous batches, supply the aggregate fills after netting. The
    explicit overlap flag requires external capital approval. End-period external
    flows are excluded from returns. Financing is a signed USD cost net of cash
    credits. No liquidation is assumed: close via a final explicit window.
    """
    _check(nav, cash_flow)
    if not fills or nav <= 0 or any(f.nav != nav for f in fills.values()):
        raise ValueError("missing or mixed NAV")
    if type(overlap) is not int or overlap < 0 or (overlap and allocated is not True):
        raise ValueError("unallocated overlap")
    if previous is not None:
        for sid in set(previous) | set(fills):
            held = previous.get(sid, 0.)
            if held != (fills[sid].old if sid in fills else 0.):
                raise ValueError("unreconciled inventory")
    if len({f.window.end for f in fills.values()}) != 1:
        raise ValueError("cannot net across windows")
    horizons = {labels[sid].horizon_end for sid, f in fills.items()
                if f.end and labels.get(sid) is not None}
    if len(horizons) > 1:
        raise ValueError("mixed marking horizons")
    cutoff = utc(boundary) if boundary is not None else None
    if cutoff is not None and any(utc(f.window.known_at) >= cutoff for f in fills.values()):
        raise ValueError("window outside sample")
    reasons = []
    pnl, times, next_positions = [], [], {}
    for sid, f in fills.items():
        if f.reason:
            reasons.append(f"{sid}:{f.reason}")
        times.append(utc(f.window.known_at))
        if not f.end:
            continue
        outcome = labels.get(sid)
        if outcome is None or outcome.gross is None or outcome.known_at is None:
            reasons.append(f"{sid}:GROSS_PENDING")
            continue
        if outcome.entry != f.window:
            raise ValueError("entry basis mismatch")
        if cutoff is not None and utc(outcome.known_at) >= cutoff:
            reasons.append(f"{sid}:GROSS_BOUNDARY")
            continue
        times.append(utc(outcome.known_at))
        pnl.append(f.end * f.window.price * outcome.gross)
        next_positions[sid] = f.end * outcome.ratio
    complete = len(pnl) == sum(f.end != 0 for f in fills.values())
    gross = fsum(pnl) if complete else None
    targets = .5 * fsum(abs(f.target_weight - f.drift_weight) for f in fills.values())
    turnover = fsum(abs(f.filled) * f.window.price for f in fills.values()) / (2 * nav)
    trading = fsum(f.cost for f in fills.values())

    shorts = {sid for sid, f in fills.items() if f.end < 0}
    if not borrow.keys() <= shorts:
        raise ValueError("borrow for nonexistent short")
    for amount in borrow.values():
        _check(amount, lower=0)
    borrow_cost = 0.
    if shorts:
        if borrow_at is None or borrow.keys() != shorts:
            reasons.append("BORROW_PENDING")
            borrow_cost = None
        else:
            times.append(utc(borrow_at))
            borrow_cost = fsum(borrow.values())
    if financing is None or financing_at is None:
        reasons.append("FINANCING_PENDING")
        financing = None
    else:
        _check(financing)
        times.append(utc(financing_at))
    costs = net = end_nav = known = None
    if complete and borrow_cost is not None and financing is not None:
        known = max(times)
        if cutoff is not None and known >= cutoff:
            reasons.append("NET_BOUNDARY")
        else:
            costs = trading + borrow_cost + financing
            net = (gross - costs) / nav
            end_nav = nav + gross - costs + cash_flow
    if cutoff is not None:
        if borrow_at is not None and utc(borrow_at) >= cutoff:
            borrow_cost = None
        if financing_at is not None and utc(financing_at) >= cutoff:
            financing = None
    return Week(gross, costs, net, end_nav, known, targets, turnover,
                tuple(reasons), trading, borrow_cost, financing,
                next_positions if complete else None)


def allocation(ranks: Mapping[str, float], caps: Mapping[str, float], *,
               long_budget: float, short_budget: float) -> dict[str, float]:
    """Tradable-pool percentiles after the eligibility filter. Unused caps stay cash."""
    _check(long_budget, short_budget)
    if set(caps) != set(ranks) or min(long_budget, short_budget) <= 0:
        raise ValueError("positive leg budgets and per-name caps required")
    _check(*ranks.values(), *caps.values(), lower=0)
    if any(p > 1 for p in ranks.values()):
        raise ValueError("rank percentile required")
    weights = dict.fromkeys(ranks, 0.)
    for sign, budget in ((1., long_budget), (-1., short_budget)):
        active = {sid: abs(p - .5) for sid, p in ranks.items()
                  if caps[sid] > 0 and (p >= .8 if sign > 0 else p < .2)}
        if not active:
            raise ValueError("empty leg")
        while active and budget > 0:
            total = fsum(active.values())
            bound = [s for s, r in active.items() if budget * r / total >= caps[s]]
            if not bound:
                for sid, r in active.items():
                    weights[sid] = sign * budget * r / total
                break
            budget -= fsum(caps[s] for s in bound)
            for sid in bound:
                weights[sid] = sign * caps[sid]
                del active[sid]
    return weights


@dataclass(frozen=True)
class Batch:
    decision: datetime
    entry: int
    exit: int
    overlap: int


def batches(calendar: Calendar, *, horizon=5, allocations: Sequence[float] | None = None):
    """Use actual session indices. Entry at i, exit at i+horizon (exclusive)."""
    if type(horizon) is not int or horizon <= 0:
        raise ValueError("positive trading-day horizon required")
    result = []
    for cutoff in calendar.decisions:
        i = calendar.weekly(Read(cutoff, cutoff, Mode.HISTORY)) + 1
        if i + horizon >= len(calendar.sessions):
            raise ValueError("insufficient horizon")
        if utc(calendar.sessions[i].start) <= utc(cutoff):
            raise ValueError("window already started")
        overlap = max(0, result[-1].exit - i) if result else 0
        result.append(Batch(cutoff, i, i + horizon, overlap))
    if allocations is not None:
        _check(*allocations, lower=0)
        if len(allocations) != len(result):
            raise ValueError("incomplete batch capital")
        for row in result:
            used = fsum(w for b, w in zip(result, allocations)
                        if b.entry <= row.entry < b.exit)
            if used > 1:
                raise ValueError("double allocated capital")
    return tuple(result)


def net_orders(orders: Mapping[str, float], fill: Fill) -> dict[str, tuple[float, float]]:
    """Reconcile same-SID, same-window batch deltas against one external fill.

    Internal matched quantity gets the same price, no external costs. Allocate
    residual fills and costs pro rata to the dominant side only.
    """
    _check(*orders.values())
    wanted = fsum(orders.values())
    if (not orders or abs(wanted - (fill.target - fill.old)) > 1e-9
            or abs(fill.filled) > abs(wanted) + 1e-9 or fill.filled * wanted < 0):
        raise ValueError("order imbalance")
    dominant = fsum(abs(q) for q in orders.values() if q * wanted > 0)
    matched = dominant - abs(wanted)
    out = {}
    for batch, q in orders.items():
        if q * wanted > 0:
            weight = abs(q) / dominant
            out[batch] = (copysign((matched + abs(fill.filled)) * weight, q), fill.cost * weight)
        else:
            out[batch] = (q, 0.)
    return out


def sharpes(weeks: Sequence[Week], risk_free: Sequence[float]):
    """Both weekly and annualized diagnostics. No missing-week compression."""
    if len(weeks) != len(risk_free):
        raise ValueError("cash benchmark must cover every week")
    _check(*risk_free)
    if len(weeks) < 2 or any(w.net_return is None for w in weeks):
        return None, None
    excess = [w.net_return - rf for w, rf in zip(weeks, risk_free)]
    vol = stdev(excess)
    if not vol:
        return None, None
    weekly = mean(excess) / vol
    return weekly, weekly * sqrt(52)


@dataclass(frozen=True)
class Accrual:
    """One broker-confirmed charge day. Cash excludes segregated collateral.

    cash_rate is the applicable annual debit or credit rate, according to the
    signed balance. Negative cash incurs a positive expense at a positive rate.
    The schedule must explicitly include non-trading days in the charged period.
    """
    day: date
    cash_balance: float
    cash_rate: float
    short_values: Mapping[str, float]
    fee_rates: Mapping[str, float]
    confirmed_at: datetime


def funding(start: date, end: date, rows: Sequence[Accrual], *, cash_basis: int) -> dict:
    """Audit complete [start, end) broker interval; return settle keyword args."""
    if type(cash_basis) is not int or cash_basis <= 0 or start >= end:
        raise ValueError("cash basis and charge period required")
    ordered = sorted(rows, key=lambda row: row.day)
    if (len(ordered) != (end - start).days
            or any(row.day != start + timedelta(days=i) for i, row in enumerate(ordered))):
        raise ValueError("incomplete or duplicated charge day")
    charges = {}
    cash = []
    for row in ordered:
        _check(row.cash_balance, row.cash_rate)
        cash.append(-row.cash_balance * row.cash_rate / cash_basis)
        if row.short_values.keys() != row.fee_rates.keys():
            raise ValueError("short market value or confirmed fee missing")
        for sid, notional in row.short_values.items():
            amount = borrow_charge(notional, row.fee_rates[sid], 1)
            charges.setdefault(sid, []).append(amount)
    known = max(utc(row.confirmed_at) for row in ordered)
    return dict(financing=fsum(cash), financing_at=known,
                borrow={sid: fsum(fees) for sid, fees in charges.items()},
                borrow_at=known if charges else None)


def cost_ratio(weeks: Sequence[Week]) -> float | None:
    """Aggregate actual dollars. Never average weekly ratios or drop loss weeks."""
    if not weeks or any(w.gross_pnl is None or w.costs is None for w in weeks):
        return None
    gross = fsum(w.gross_pnl for w in weeks)
    return fsum(w.costs for w in weeks) / gross if gross > 0 else None
