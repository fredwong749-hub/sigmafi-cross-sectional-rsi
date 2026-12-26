"""Price, calendar-window, label and execution primitives for research replay."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timedelta
from math import fsum, isfinite, prod, sqrt
from typing import Iterable, Mapping

from .market import Calendar, MarketError, Read, Revision, Session, utc


@dataclass(frozen=True)
class Bar:
    sid: str
    day: date
    open: float
    high: float
    low: float
    close: float
    volume: float | None
    adjusted: float | None = None
    basis: str | None = None  # proved point-in-time total-return basis

    def faults(self) -> tuple[str, ...]:
        errors = []
        if not self.sid or not all(isfinite(v) and v > 0 for v in (
            self.open, self.high, self.low, self.close
        )):
            errors.append("BAD_PRICE")
        elif not self.low <= min(self.open, self.close) <= max(self.open, self.close) <= self.high:
            errors.append("OHLC_ORDER")
        if self.volume is None:
            errors.append("MISSING_VOLUME")
        elif not isfinite(self.volume) or self.volume < 0:
            errors.append("BAD_VOLUME")
        elif self.volume == 0:
            errors.append("ZERO_VOLUME")
        return tuple(errors)

    def require_price(self):
        for reason in self.faults():
            if reason in ("BAD_PRICE", "OHLC_ORDER"):
                raise MarketError(reason)


def price_change(prev: Bar, current: Bar, *, overnight: bool = False) -> float:
    """One adjacent pair, checked against the calendar by the caller."""
    if not prev.sid or prev.sid != current.sid or current.day <= prev.day:
        raise MarketError("WARMUP")
    prev.require_price()
    current.require_price()
    if overnight:
        return current.open / prev.close - 1
    if (not prev.basis or prev.basis != current.basis or
            any(p is None or not isfinite(p) or p <= 0 for p in (prev.adjusted, current.adjusted))):
        raise MarketError("UNVERIFIED_ADJUSTMENT")
    return current.adjusted / prev.adjusted - 1


@dataclass(frozen=True)
class ReturnWindow:
    compounded: float
    # For each daily return, record its cutoff and the two selected source IDs.
    lineage: tuple[tuple[datetime, str, str], ...]


def trailing_return(index: Mapping[tuple[str, date], Iterable[Revision[Bar]]],
                    sid: str, calendar: Calendar, request: Read, *,
                    width: int, lag: int, offset: int) -> ReturnWindow:
    """Compute lag(cumret(ret,width), lag) with immutable per-bucket cutoffs.

    The index contains reusable sequences, never a last-version-only snapshot.
    A missing endpoint invalidates the entire window. No calendar compression.
    """
    anchor = calendar.weekly(request)
    if width <= 0 or min(lag, offset) < 0:
        raise MarketError("INVALID_WINDOW")
    first = anchor - lag - width + 1
    if first - offset < 1:
        raise MarketError("WARMUP")
    factors, proof = [], []
    for i in range(first, anchor - lag + 1):
        bucket = request.bucket(calendar.sessions[i].end)
        selected = []
        for j in (i - offset - 1, i - offset):
            key = sid, calendar.sessions[j].day
            row = bucket.select(index.get(key, ())).get(key)
            if row is None or row.value is None:
                raise MarketError("MISSING_ENDPOINT")
            if (row.value.sid, row.value.day) != key:
                raise MarketError("WRONG_ENDPOINT")
            selected.append(row)
        before, after = selected
        factors.append(1 + price_change(before.value, after.value))
        proof.append((bucket.decision, before.source_id, after.source_id))
    out = prod(factors) - 1
    if not isfinite(out):
        raise MarketError("NONFINITE_RETURN")
    return ReturnWindow(out, tuple(proof))


@dataclass(frozen=True)
class Action:
    """Per old share. Cash is per new share for this simple split/dividend bridge."""
    ratio: float
    cash_per_new_share: float

    def order(self, held: float, target: float) -> float:
        if not isfinite(self.ratio) or self.ratio <= 0 or not all(map(isfinite, (held, target))):
            raise MarketError("INVALID_POSITION")
        return target - held * self.ratio

    def total_return(self, old: float, new: float, *, includes_cash: bool) -> float:
        if (not all(map(isfinite, (old, new, self.ratio, self.cash_per_new_share)))
                or old <= 0 or new < 0 or self.ratio <= 0):
            raise MarketError("INVALID_ACTION_BRIDGE")
        cash = 0 if includes_cash else self.cash_per_new_share
        return (new + cash) * self.ratio / old - 1


def adv60(sessions: tuple[Session, ...], daily_usd: Mapping[date, float]) -> float:
    """Input is verified daily dollar consideration, not shares or close times volume."""
    if len(sessions) != 60 or any(a.day >= b.day for a, b in zip(sessions, sessions[1:])):
        raise MarketError("INVALID_ADV_CALENDAR")
    values = [daily_usd.get(s.day) for s in sessions]
    if any(v is None or not isfinite(v) or v < 0 for v in values):
        raise MarketError("INCOMPLETE_ADV")
    return fsum(values) / len(values)


def daily_vol(annual: float, sessions_per_year: int) -> float:
    if type(sessions_per_year) is not int or sessions_per_year < 1 or not isfinite(annual) or annual < 0:
        raise MarketError("INVALID_ANNUALIZATION")
    return annual / sqrt(sessions_per_year)


@dataclass(frozen=True)
class Quote:
    at: datetime  # effective instant, after quote reached the authorized feed
    spread_bp: float
    valid_until: datetime


def spread_tw(quotes: Iterable[Quote], start: datetime, end: datetime, *,
              max_age: timedelta) -> tuple[float | None, float, float]:
    """Return spread in bp, valid seconds and uncovered seconds for [start,end)."""
    lo, hi = utc(start), utc(end)
    if lo >= hi or max_age <= timedelta(0):
        raise MarketError("INVALID_QUOTE_WINDOW")
    ordered = sorted((q for q in quotes if utc(q.at) < hi), key=lambda q: utc(q.at))
    seconds = amount = 0.0
    for i, quote in enumerate(ordered):
        if not isfinite(quote.spread_bp) or quote.spread_bp < 0:
            raise MarketError("INVALID_QUOTE")
        at = utc(quote.at)
        nxt = utc(ordered[i + 1].at) if i + 1 < len(ordered) else hi
        if nxt == at:
            raise MarketError("QUOTE_ORDER_UNRESOLVED")
        stop = min(nxt, hi, at + max_age, utc(quote.valid_until))
        weight = max(0.0, (stop - max(lo, at)).total_seconds())
        seconds += weight
        amount += weight * quote.spread_bp
    return amount / seconds if seconds else None, seconds, (hi - lo).total_seconds() - seconds


@dataclass(frozen=True)
class Trade:
    at: datetime
    price: float
    shares: int
    auction: bool = False


@dataclass(frozen=True)
class Tape:
    dollars: float
    volume: int
    first30: int
    last30: int
    sources: tuple[str, ...]

    @property
    def vwap(self) -> float | None:
        return self.dollars / self.volume if self.volume else None


def trade_tape(events: Iterable[Revision[Trade]], request: Read,
               window: Session, *, include_auctions: bool) -> Tape:
    """Single SID. Each key is a durable trade identity including venue.

    Supply a full event ledger including all corrections and reversals.
    Compute first/last-30 counts relative to the requested session/window.
    """
    start, end = utc(window.start), utc(window.end)
    if end > utc(request.decision):
        raise MarketError("INCOMPLETE_WINDOW")
    half_hour = timedelta(minutes=30)
    first = last = shares = 0
    amounts, sources = [], []
    for row in request.select(events).values():
        event = row.value
        if event is None or (event.auction and not include_auctions):
            continue
        at = utc(event.at)
        if at > row.clock.visible_at(request.mode):
            raise MarketError("PRETRADE_PUBLICATION")
        if not start <= at < end:
            continue
        if (type(event.shares) is not int or event.shares <= 0
                or not isfinite(event.price) or event.price <= 0):
            raise MarketError("INVALID_TRADE")
        shares += event.shares
        amounts.append(event.price * event.shares)
        sources.append(row.source_id)
        if at < start + half_hour:
            first += event.shares
        if at >= end - half_hour:
            last += event.shares
    return Tape(fsum(amounts), shares, first, last, tuple(sorted(sources)))


def mature_before(boundary: datetime, *, exit_at: datetime,
                  gross_evidence: Mapping[str, datetime | None],
                  net_evidence: Mapping[str, datetime | None]) -> tuple[bool, bool]:
    """Evaluate strict phase bounds on complete, predeclared evidence sets."""
    stop = utc(boundary)

    def complete(times):
        return bool(times) and all(t is not None and utc(t) < stop for t in times.values())

    gross = utc(exit_at) < stop and complete(gross_evidence)
    return gross, gross and complete(net_evidence)


def liquidity_tier(average_usd: float) -> str:
    """Original ADV60 tiers. This is not an execution permission."""
    if not isfinite(average_usd) or average_usd < 0:
        raise MarketError("INVALID_ADV")
    for floor, tier in ((20_000_000, "T1"), (5_000_000, "T2"), (1_000_000, "T3"),
                        (200_000, "T4")):
        if average_usd >= floor:
            return tier
    return "T5"
