"""Two deterministic, explicitly fictitious panels. No vendor adapters."""
from __future__ import annotations

import csv
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, UTC
from functools import cached_property, lru_cache
from math import sin
from zoneinfo import ZoneInfo

from data.bt_daily_sync.config import session_bounds
from .dsl import FIELDS
from .inventory import ROOT
from .market import Calendar, Clock, Mode, Session, Universe
from .snapshots import Datum, Snapshot
from .scoring import HORIZONS

NY = ZoneInfo("America/New_York")
NAMES = ("甲", "乙", "丙", "丁")
V06 = "rank(div(sub(ocf,profit),assets))"


def hypothesis(arm):
    return dict(
        mechanism="Cash flow above earnings may reveal accrual risk overlooked by earnings followers",
        expression=V06, expected_sign=1,
        horizon_decay=dict(days=5, prediction="weaker by 21 sessions"),
        expected_correlation=dict(against="negative accruals", lo=0., hi=1.),
        failure_conditions=[
            dict(source="payables", lag="one filing", threshold="payables increase > OCF gap",
                 change="delayed payments erase premium", missing="unresolved"),
            dict(source="asset writeoff", lag="one filing", threshold="writeoff > OCF gap",
                 change="nonrecurring writeoff reduces spread", missing="unresolved")],
        failure_refs=[dict(id=f"fixture:{arm}:working-capital",
                           difference="scale cash gap by assets, not sales")],
        capacity_note="Synthetic only. Rebalance weekly, require locate and ADV capacity.")


def examples():
    with (ROOT/"configs/dsl_examples.csv").open(encoding="utf8", newline="") as f:
        return {r["id"]: r for r in csv.DictReader(f)}


def example_hypothesis(arm, name):
    row = examples()[name]
    h = hypothesis(arm)
    if name == "V06":
        return h
    h.update(mechanism=row["mechanism"], expression=row["expression"],
             expected_correlation=dict(against="synthetic book", lo=-1., hi=1.),
             failure_refs=[dict(id=f"fixture:{arm}:coverage", difference="predeclared " + name)],
             failure_conditions=[
                 dict(source="synthetic stress panel", lag="one rebalance",
                      threshold="indicator = 1", change=row["alternative"], missing="unresolved"),
                 dict(source="fixture liquidity", lag="one session", threshold="ADV < 1M",
                      change="cannot enter", missing="unresolved")])
    return h


def clock(at):
    return Clock(at, at, at, at)


@lru_cache
def calendar(small, *, validation=False):
    # These weeks have five sessions between roll windows. Other schedules
    # must be checked for overlap/gaps before using a continuous book.
    first = date(2026, 7, 10) if validation else date(2025, 7, 11)
    ds = tuple(datetime.combine(first + timedelta(weeks=i), time(16), NY).astimezone(UTC)
               for i in range(1 if small else 7))
    sessions = []
    for i in range(-10 if small else -410, 155):
        day = first + timedelta(days=i)
        bounds = session_bounds(day)
        if bounds:
            sessions.append(Session(day, *(x.to_pydatetime() for x in bounds)))
    return Calendar("XNYS-4.13.4-fixture", tuple(sessions), ds)


@dataclass(frozen=True)
class Fixture:
    name: str

    def __post_init__(self):
        if self.name not in ("v06", "settled", "panel", "expensive", "planted", "validation"):
            raise ValueError("unknown fixture")

    @property
    def small(self):
        return self.name in ("v06", "settled")

    @property
    def release(self):
        return f"synthetic:{self.name}:1"

    @property
    def schedule(self):
        return calendar(self.small, validation=self.name == "validation")

    @property
    def members(self):
        return NAMES if self.small else tuple(f"SID{i:02}" for i in range(26))

    @property
    def boundary(self):
        return self.schedule.sessions[-1].end

    def universe(self, day, request):
        return Universe(day, self.release, self.members, clock(request.decision))

    @property
    def allowed(self):
        if self.name in ("panel", "planted", "validation"):
            return frozenset(FIELDS)
        return frozenset(("ocf", "profit", "assets"))

    def features(self, batch, arm, plan=None):
        index = batch.entry - 1
        now = batch.decision
        rows = []
        fields = set(plan.fields if plan else ("ocf", "profit", "assets"))
        history = plan.history if plan else 0
        if not fields <= self.allowed:
            raise ValueError("unavailable fixture fields")
        for i, sid in enumerate(self.members):
            cash, profit, assets = ((16, 10, 100), (22, 20, 100), (4, 5, 100), (4, 1, 100))[i] \
                if self.small else (10 + ((i*7 + index*3) % 29), 13 + i%4, 80+i)
            if self.name in ("expensive", "planted", "validation"):
                # Positive control: deliberately planted loading, not a discovery.
                cash, profit, assets = 10+i, 10, 100
            current = dict(ocf=cash, profit=profit, assets=assets, sales=30+(11*i)%41,
                           book_eq=30+i, debt=5+(i*3)%31, market_cap=(100+i)*self._price(i,index),
                           industry=f"sector-{i%3}", si_ratio=(i+1)/1000)
            for field in sorted(fields):
                if field in current:
                    period = "2025Q1" if FIELDS[field].kind.basis in ("stock","flow") else None
                    rows.append(Datum(sid, field, index, current[field], clock(now),
                                      f"{sid}/{field}/{index}", period))
                    continue
                # Daily fixtures have complete synthetic watermarks. An absent
                # upstream watermark in a real dataset must never imply zero.
                for j in range(max(1,index-history), index+1):
                    px = self._price(i,j)
                    buys, sells = (i*5+j)%29, (i*3+2*j)%31
                    values = dict(ret=px/self._price(i,j-1)-1,
                                  dvol=60_000_000+10_000_000*sin(i+.27*j),
                                  n_buy=buys, n_sell=sells, ins_buy=px*buys*100,
                                  ins_sell=px*sells*100, n8k=(i+3*j)%23, n13f=(i*7+j)%37)
                    at = self.schedule.sessions[j].end
                    rows.append(Datum(sid, field, j, values[field], clock(at),
                                      f"{sid}/{field}/{j}", age_days=0, coverage=1))
            if i == 0 and "ocf" in fields:
                rows.append(Datum(sid, "ocf", index, 4, clock(now+timedelta(seconds=1)),
                                  f"revision/{index}", "2025Q1", 1))
        return Snapshot(self.release, self.members, tuple(rows), now, Mode.HISTORY,
                        fields, arm=arm)

    @cached_property
    def _first_entry(self):
        # Only the immutable calendar offset is invariant. Keep it local to
        # this fixture, with no cache for prices, features, tapes or outcomes.
        cal = self.schedule
        return next(k for k, d in enumerate(cal.sessions) if d.start > cal.decisions[0])

    def _price(self, i, index):
        if self.small:
            return 100 + max(0, index-8)*(.5-i*.2)
        if self.name in ("expensive", "planted", "validation"):
            return 100 + .022*(index-self._first_entry)*(i-12) + .6*sin(.4*index + i)
        return 100 + 2*sin(.12*index + i) + sin(.44*index + .21*i)

    def conditions(self, batch, arm, *, closing=False):
        # One frozen mark and terms per order. No future entry/exit prices.
        idx = (batch.exit if closing else batch.entry) - 1
        when = self.schedule.sessions[idx].end
        rows = []
        fields = ("adv", "sigma", "spread", "price", "fee", "locate")
        for i, sid in enumerate(self.members):
            values = dict(price=100 if self.small else self._price(i, idx),
                          adv=500_000 if not self.small and i == 25 else 60_000_000,
                          sigma=.02, spread=.15 if self.name == "expensive" else .0008, fee=.05)
            if not self.small or i != 2:
                values["locate"] = 100_000
            for field, val in values.items():
                rows.append(Datum(sid, field, idx, val, clock(when),
                                  f"{sid}/{field}/{idx}", expires_at=when+timedelta(days=5)))
        return Snapshot(self.release, self.members, rows, when, Mode.HISTORY, fields,
                        purpose="execution", locked_at=when, arm=arm)

    def windows(self, batch, arm):
        rows = []
        for h in (0, *HORIZONS):
            k = batch.entry + h
            end = self.schedule.sessions[k].end
            for i, sid in enumerate(self.members):
                rows.append(Datum(sid, "vwap", k, self._price(i, k), clock(end), f"tape/{k}/{sid}"))
        return Snapshot(self.release, self.members, rows, self.boundary, Mode.HISTORY,
                        ("vwap",), purpose="execution", locked_at=batch.decision, arm=arm)

    def distributions(self, batch, arm):
        rows = []
        for h in HORIZONS:
            k = batch.entry + h
            end = self.schedule.sessions[k].end
            for i, sid in enumerate(self.members):
                if self.name == "v06" and not i:
                    continue
                amount = 2 if self.name == "settled" and not i and h >= 5 else 0
                known = end+timedelta(days=2) if amount else end
                rows.append(Datum(sid, "dividend", k, amount, clock(known), f"cash/{k}/{sid}"))
        return Snapshot(self.release, self.members, rows, self.boundary, Mode.HISTORY,
                        ("dividend",), purpose="outcome", locked_at=batch.decision, arm=arm)
