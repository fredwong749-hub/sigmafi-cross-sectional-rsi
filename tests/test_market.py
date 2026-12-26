"""MP01–18 synthetic market gates. No credentials, trading or warehouse reads."""

import unittest
from dataclasses import replace
from datetime import UTC, date, datetime, timedelta
from functools import lru_cache
from hashlib import sha256
from zoneinfo import ZoneInfo

from mining.market import (
    Calendar, Clock, Listing, MarketError, Mode, Read, ReleaseKey, Revision,
    Session, Universe, check_prefix, read_universe, resolve_symbol, verify_release,
)
from mining.market_prices import (
    Action, Bar, Quote, Trade, adv60, daily_vol, liquidity_tier,
    mature_before, price_change, spread_tw, trade_tape, trailing_return,
)

NY = ZoneInfo("America/New_York")
DAY = date(2026, 12, 24)
NEXT = date(2026, 12, 28)


def et(day, hour, minute=0, second=0):
    return datetime(day.year, day.month, day.day, hour, minute, second, tzinfo=NY)


def clock(t):
    return Clock(t, t, t, t)


def read(t, mode=Mode.HISTORY):
    return Read(t, t, mode)


def session(day, close=16):
    return Session(day, et(day, 9, 30), et(day, close))


def bar(day, price):
    return Bar("X", day, price, price, price, price, 500, price, "tr-v1")


def tape_row(key, trade, seq=1, announced=None):
    return Revision((key,), seq, f"{key}-{seq}", clock(announced or trade.at), trade)


class MarketCases(unittest.TestCase):
    def test_MP01_revision_time_before_order(self):
        key = ("X", DAY)
        first = Revision(key, 1, "v1", clock(et(DAY + timedelta(days=1), 7)), 100)
        second = Revision(key, 2, "v2", clock(et(DAY + timedelta(days=2), 10)), 70)
        for rows in ((first, second), (second, first)):
            snap = read(et(DAY + timedelta(days=1), 8)).select(rows)
            self.assertEqual(snap[key].value, 100)
            when = second.clock.public
            self.assertEqual(read(when - timedelta(seconds=1)).select(rows)[key], first)
            self.assertEqual(read(when).select(rows)[key], second)
            self.assertEqual(snap[key], first)
        with self.assertRaisesRegex(MarketError, "CLOCK"):
            read(et(NEXT, 12)).select([replace(second, clock=replace(second.clock, public=None))])

    def test_MP02_dual_clock_and_ceiling(self):
        c = clock(et(DAY, 7, 55))
        live = replace(c, received=et(DAY, 7, 58), persisted=et(DAY, 7, 59),
                       resolved=et(DAY, 8), checked=et(DAY, 8), ready=et(DAY, 8, 2))
        row = Revision(("X", DAY), 1, "v1", live, 100)
        self.assertEqual(read(et(DAY, 8)).select([row])[row.key], row)
        self.assertEqual(read(et(DAY, 8), Mode.FORWARD).select([row]), {})
        forward = read(et(DAY, 8, 2), Mode.FORWARD)
        self.assertEqual(forward.select([row])[row.key], row)
        with self.assertRaisesRegex(MarketError, "CLOCK"):
            forward.select([replace(row, clock=replace(live, ready=None))])
        with self.assertRaisesRegex(MarketError, "CLOCK_ORDER"):
            forward.select([replace(row, clock=replace(live, ready=et(DAY, 7, 59)))])
        with self.assertRaisesRegex(MarketError, "CEILING"):
            Read(et(NEXT, 8), et(DAY, 8), Mode.HISTORY)
        with self.assertRaisesRegex(MarketError, "CLOCK"):
            read(et(DAY, 8).replace(tzinfo=None))

    def test_MP03_order_conflict_tombstone(self):
        key = ("X", DAY)
        new = Revision(key, 2, "v2", clock(et(DAY, 7)), 70)
        old = Revision(key, 1, "v1", clock(et(DAY, 8)), 100)
        withdrawn = Revision(key, 3, "v3", clock(et(DAY, 9)), None)
        rows = (withdrawn, new, old, old)
        self.assertEqual(read(et(DAY, 8)).select(rows)[key], new)
        self.assertIsNone(read(et(DAY, 9)).select(rows)[key].value)
        with self.assertRaisesRegex(MarketError, "REVISION_CONFLICT"):
            read(et(DAY, 9)).select([new, replace(new, value=72)])

    def test_MP04_early_close_and_timezone(self):
        nov = date(2026, 11, 27)
        cal = Calendar("fixture", (session(nov, 13), session(DAY, 13), session(NEXT)), ())
        self.assertEqual(cal.previous(NEXT), session(DAY, 13))
        self.assertEqual(read(et(nov, 16)).bucket(cal.sessions[0].end).select([
            Revision(("X", nov), 1, "post", clock(et(nov, 13, 5)), 50)
        ]), {})
        self.assertEqual([datetime(2026, m, 1, 13, tzinfo=UTC).astimezone(NY).hour
                          for m in (7, 12)], [9, 8])
        with self.assertRaisesRegex(MarketError, "NO_FROZEN_DECISION"):
            cal.weekly(read(et(DAY, 16)))

    def test_MP05_export_day_is_not_observation_day(self):
        request = read(et(NEXT, 8))
        snapshots = {
            DAY: Universe(DAY, "d", ("A", "B"), clock(et(DAY, 7))),
            NEXT: Universe(NEXT, "d1", ("B", "C"), clock(et(NEXT, 7))),
        }
        u = read_universe(lambda d, r: snapshots[d], DAY, request)
        self.assertEqual(u.members, ("A", "B"))
        for invalid in (snapshots[NEXT], replace(u, version=""), replace(u, members=("A", "A"))):
            with self.assertRaises(MarketError):
                read_universe(lambda d, r: invalid, DAY, request)
        with self.assertRaisesRegex(MarketError, "READER_FAILED"):
            read_universe(lambda d, r: {}[d], DAY, request)
        empty = read_universe(lambda d, r: replace(u, members=()), DAY, request)
        self.assertEqual(empty.members, ())

    def test_MP06_recycled_ticker(self):
        a = Revision(("A",), 1, "a", clock(et(DAY, 8)), Listing("T", "A", DAY, NEXT))
        b = Revision(("B",), 1, "b", clock(et(NEXT, 8)), Listing("T", "B", NEXT, None))
        lookup = lambda d: resolve_symbol([a, b], "T", d, read(et(NEXT, 9)))
        self.assertEqual((lookup(DAY), lookup(NEXT)), ("A", "B"))
        with self.assertRaisesRegex(MarketError, "WARMUP"):
            price_change(replace(bar(DAY, 100), sid=lookup(DAY)),
                         replace(bar(NEXT, 10), sid=lookup(NEXT)))
        with self.assertRaisesRegex(MarketError, "AMBIGUOUS_LISTING"):
            resolve_symbol([replace(a, value=replace(a.value, end=None)), b],
                           "T", NEXT, read(et(NEXT, 9)))

    def test_MP07_lagged_return_uses_every_bucket_at_its_own_cutoff(self):
        # Artificial complete session calendar, not an NYSE calendar.
        dates = [DAY + timedelta(days=i) for i in range(149)]
        sessions = tuple(map(session, dates))
        cal = Calendar("toy", sessions, (sessions[-1].end,))
        rows = {}
        for i, s in enumerate(sessions):
            key = ("X", s.day)
            rows[key] = [Revision(key, 1, f"p{i}", clock(s.end), bar(s.day, 100 + i))]

        def m03():
            return trailing_return(rows, "X", cal, read(sessions[-1].end),
                                   width=126, lag=21, offset=1)

        old = m03()
        self.assertAlmostEqual(old.compounded, 226 / 100 - 1)
        self.assertEqual(len(old.lineage), 126)
        self.assertEqual(old.lineage[0][1:], ("p0", "p1"))
        self.assertEqual(old.lineage[-1][1:], ("p125", "p126"))
        rows["X", DAY].append(Revision(("X", DAY), 2, "late", clock(sessions[-1].end),
                                       bar(DAY, 10)))
        self.assertEqual(m03(), old)
        del rows["X", DAY]
        with self.assertRaisesRegex(MarketError, "MISSING_ENDPOINT"):
            m03()

    def test_MP08_mixed_basis_rejected(self):
        before = replace(bar(DAY, 100), adjusted=50)
        for after in (replace(bar(NEXT, 100), adjusted=None), replace(bar(NEXT, 100), basis="v2")):
            with self.assertRaisesRegex(MarketError, "UNVERIFIED_ADJUSTMENT"):
                price_change(before, after)
        self.assertEqual(Action(1, 0).total_return(100, 100, includes_cash=False), 0)

    def test_MP09_units_before_order(self):
        bridge = Action(2, 1)
        self.assertAlmostEqual(bridge.total_return(100, 51, includes_cash=False), 0.04)
        self.assertAlmostEqual(bridge.total_return(100, 52, includes_cash=True), 0.04)
        self.assertEqual(bridge.order(held=1, target=2), 0)

    def test_MP10_quality_before_computing_gap(self):
        clean = bar(DAY, 100)
        for field in ("open", "low"):
            self.assertIn("BAD_PRICE", replace(clean, **{field: 0}).faults())
        self.assertIn("OHLC_ORDER", replace(clean, open=200).faults())
        for v, expected in ((None, "MISSING_VOLUME"), (0, "ZERO_VOLUME"), (-1, "BAD_VOLUME")):
            self.assertEqual(replace(clean, volume=v).faults(), (expected,))
        with self.assertRaisesRegex(MarketError, "BAD_PRICE"):
            price_change(replace(clean, close=-1), bar(NEXT, 100), overnight=True)

    def test_MP11_liquidity_units_and_holes(self):
        sessions = tuple(session(DAY + timedelta(days=i)) for i in range(60))
        values = {s.day: 20 * 1_000_000 for s in sessions}
        usd = adv60(sessions, values)
        self.assertEqual((usd, liquidity_tier(usd)), (20_000_000, "T1"))
        self.assertEqual(liquidity_tier(usd - 1), "T2")
        self.assertAlmostEqual(daily_vol(0.3174901573, 252), 0.02)
        del values[sessions[17].day]
        with self.assertRaisesRegex(MarketError, "INCOMPLETE_ADV"):
            adv60(sessions, values)

    def test_MP12_future_quote_cannot_change_weights(self):
        start, end, stop = et(DAY, 9, 30), et(DAY, 9, 31), et(DAY, 10)
        prefix = [Quote(start, 10, stop), Quote(et(DAY, 9, 30, 50), 30, stop)]
        for extra in ([], [Quote(et(DAY, 9, 31, 30), 25, stop)], [Quote(et(DAY, 9, 31, 1), 5, stop)]):
            avg, sec, gap = spread_tw(prefix + extra, start, end, max_age=timedelta(minutes=1))
            self.assertAlmostEqual(avg, 800 / 60)
            self.assertEqual((sec, gap), (60, 0))
        self.assertEqual(spread_tw(prefix[:1], start, end, max_age=timedelta(seconds=5)),
                         (10, 5, 55))

    def test_MP13_vwap_and_late_reversal(self):
        window = Session(DAY, et(DAY, 9, 30), et(DAY, 9, 31))
        rows = [tape_row("a", Trade(window.start, 10, 90)),
                tape_row("b", Trade(et(DAY, 9, 30, 59), 20, 10)),
                tape_row("c", Trade(window.end, 50, 100)),
                tape_row("b", None, 2, et(DAY, 10))]
        first = trade_tape(rows, read(window.end), window, include_auctions=False)
        revised = trade_tape(rows, read(et(DAY, 10)), window, include_auctions=False)
        self.assertEqual((first.vwap, revised.vwap, first.volume), (11, 10, 100))
        self.assertEqual(first.sources, ("a-1", "b-1"))
        self.assertEqual(revised.sources, ("a-1",))

    def test_MP14_session_bounds_are_not_fixed(self):
        ticks = [(9, 29), (9, 30), (12, 29), (12, 30), (13, 1)]
        trades = [tape_row(i, Trade(et(DAY, h, m), 10, 10)) for i, (h, m) in enumerate(ticks)]
        totals = trade_tape(trades, read(et(DAY, 14)), session(DAY, 13), include_auctions=False)
        self.assertEqual((totals.volume, totals.first30, totals.last30), (30, 10, 10))

    def test_MP15_strict_maturity_boundary(self):
        def maturity(delisting, fee):
            return mature_before(et(NEXT, 12), exit_at=et(DAY, 11),
                                 gross_evidence={"delisting": delisting},
                                 net_evidence={"fee": fee})

        self.assertEqual(maturity(None, et(NEXT, 12)), (False, False))
        self.assertEqual(maturity(et(NEXT, 10), et(NEXT, 12)), (True, False))
        self.assertEqual(maturity(et(NEXT, 10), et(NEXT, 11, 59, 59)), (True, True))

    def test_MP16_verify_cache_identity_and_bytes(self):
        key = ReleaseKey(read(et(DAY, 13)), et(DAY, 13), "daily", "r1", "nyse", "pool",
                         "ca", "history", "raw", "ranking", "price")
        files = {"bar": b"100"}
        manifest = {"bar": sha256(files["bar"]).hexdigest()}

        def verify(actual=key, received=files, sent=True, published=True):
            verify_release(key, actual, {"bar"}, manifest, received,
                           transferred=sent, manifest_published=published)

        verify()
        for other in (replace(key, product="proxy"), replace(key, universe="other"),
                      replace(key, permissions="new"), replace(key, release="r2"),
                      replace(key, request=read(et(NEXT, 13)))):
            with self.assertRaisesRegex(MarketError, "WRONG_QUERY"):
                verify(other)
        for change in (dict(received={"bar": b"070"}), dict(received={}),
                       dict(sent=False), dict(published=False)):
            with self.assertRaises(MarketError):
                verify(**change)

    def replay(self, *, future, bypass=False):
        """Isolated sizing fixture. The unsafe path is confined to MP18."""
        decision = read(et(DAY, 13))
        before, after = clock(et(DAY, 12)), clock(et(NEXT, 12))
        membership = Universe(DAY, "u1", ("A", "B", "C"), before)
        universe = read_universe(lambda d, req: membership, DAY, decision)
        rows = [
            Revision(("price", "A"), 1, "a", before, 100),
            Revision(("price", "B"), 1, "b", before, 90),
            Revision(("alias", "A"), 1, "ticker", before, "X"),
            Revision(("units", "A"), 1, "shares", before, 1),
        ]
        if future:
            rows += [
                Revision(("price", "A"), 2, "a-new", after, 70),
                Revision(("alias", "A"), 2, "new", after, "Y"),
                Revision(("units", "A"), 2, "split", after, 2),
                Revision(("exit", "A"), 1, "exit", after, 50),
            ]

        @lru_cache
        def snapshot(request):
            selected = request.select(rows)
            if bypass and future:
                selected["price", "A"] = rows[4]
            scores = {}
            rejected = {}
            for sid in universe.members:
                price = selected.get(("price", sid))
                if price is None:
                    rejected[sid] = "NO_PRICE"
                else:
                    scores[sid] = price.value
            order = sorted(scores, key=scores.get)
            return {
                "members": universe.members,
                "ids": {k: v.source_id for k, v in selected.items()},
                "scores": scores,
                "rank": order,
                "bins": {k: v >= 95 for k, v in scores.items()},
                "target": {order[-1]: 1, order[0]: -1},
                "rejected": rejected,
            }

        cold = snapshot(decision)
        warm = snapshot(decision)
        check_prefix(cold, warm)
        self.assertEqual(snapshot.cache_info().hits, 1)
        settled = read(et(NEXT, 13)).select(rows)
        return cold, settled.get(("exit", "A"))

    def test_MP17_decision_prefix_is_invariant(self):
        original, unsettled = self.replay(future=False)
        replay, exit_price = self.replay(future=True)
        check_prefix(original, replay)
        self.assertEqual(replay["target"], {"A": 1, "B": -1})
        self.assertEqual(replay["rejected"], {"C": "NO_PRICE"})
        self.assertIsNone(unsettled)
        self.assertEqual(exit_price.value, 50)

    def test_MP18_canary_detects_a_disabled_gate(self):
        original, _ = self.replay(future=False)
        contaminated, _ = self.replay(future=True, bypass=True)
        self.assertNotEqual(original["rank"], contaminated["rank"])
        with self.assertRaisesRegex(MarketError, "PREFIX_CHANGED"):
            check_prefix(original, contaminated)
        check_prefix(original, self.replay(future=True)[0])
