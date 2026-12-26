"""Synthetic evaluator §2–4 and D22–33. No broker, warehouse or label reader."""
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from math import sqrt
from unittest import TestCase

from mining.execution import (
    Accrual, Terms, Window, allocation, batches, borrow_charge, cost_ratio, execute,
    funding, label, net_orders,
    settle, sharpes,
)
from mining.market import Calendar, Clock, Mode, Read, Revision, Session
from mining.market_prices import Tape

T = datetime(2026, 1, 16, 21, tzinfo=UTC)  # Friday
DAY = timedelta(days=1)
IN = Window(100., T + 4*DAY)
OUT = Window(103., T + 11*DAY)
NAV = 10_000_000.
TERMS = Terms(10_000_000., .02, .0008, T, fee=.05)
BORROW = replace(TERMS, locate="broker/locate-1", available=20_000, expires=T + 5*DAY)


def fill(old, target, terms=TERMS, window=IN, **opts):
    return execute(old, target, window, terms, nav=NAV, order_at=T + 3*DAY, **opts)


def settle_one(f, result, **opts):
    kwargs = dict(nav=NAV, financing=0., financing_at=OUT.known_at,
                  borrow={}, borrow_at=None)
    kwargs.update(opts)
    return settle({"x": f}, {"x": result}, **kwargs)


class ExecutionTests(TestCase):
    def test_EV01_post_cutoff_restatement_cannot_rewrite_target(self):
        def row(key, when, seq, value):
            return Revision((key,), seq, f"{key}/{seq}", Clock(when, when, when, when), value)

        original = [row("members", T, 1, ("x", "y")), row("x", T, 1, .9),
                    row("y", T, 1, .1)]
        revised = [row("x", T + DAY, 2, .1), row("members", T + DAY, 2, ("y",))]
        request = Read(T, T, Mode.HISTORY)

        def freeze(rows):
            chosen = request.select(rows)
            ranks = {k: chosen[(k,)].value for k in chosen[("members",)].value}
            return ranks, allocation(ranks, {"x": .5, "y": .5},
                                     long_budget=.5, short_budget=.5)

        self.assertEqual(freeze(original), freeze(reversed(original + revised)))
        late = label(IN, OUT, action_at=T + 12*DAY, cash=2.)
        self.assertIsNone(late.before(T + 12*DAY))
        self.assertAlmostEqual(late.before(T + 13*DAY), .05)

    def test_EV02_holiday_overlap_and_batch_capital(self):
        sessions = tuple(Session((T + i*DAY).date(), T + i*DAY - timedelta(hours=6),
                                 T + i*DAY) for i in (0, 4, 5, 6, 7, 10, 11, 12, 13, 14, 17))
        cal = Calendar("XNYS-HOLIDAY", sessions, (T, T + 7*DAY))
        first, second = batches(cal)
        self.assertEqual((first.entry, first.exit, second.entry, second.overlap), (1, 6, 5, 1))
        with self.assertRaisesRegex(ValueError, "double allocated"):
            batches(cal, allocations=(1., 1.))
        self.assertEqual(batches(cal, allocations=(.4, .6)), (first, second))
        with self.assertRaisesRegex(ValueError, "unallocated"):
            settle_one(fill(0, 10), label(IN, OUT, action_at=T), overlap=second.overlap)

    def test_EV03_entitlements_unknown_and_included_once(self):
        result = label(IN, OUT, cash=2, action_at=T)
        self.assertAlmostEqual(result.gross, .05)
        self.assertAlmostEqual(result.control, .03)
        adjusted = label(IN, replace(OUT, price=105), cash=2, includes_cash=True, action_at=T)
        self.assertEqual(result.gross, adjusted.gross)
        self.assertIsNone(adjusted.control)
        pending = label(IN, OUT, cash=None, action_at=T)
        self.assertIsNone(pending.gross)
        self.assertIsNone(pending.known_at)
        self.assertEqual(pending.control, result.control)
        self.assertIsNone(settle_one(fill(0, 10), pending).net_return)

    def test_EV06_square_root_impact_and_spread(self):
        x = fill(0, 1000)
        self.assertAlmostEqual(x.impact_cost, 100)
        self.assertAlmostEqual(x.spread_cost, 40)
        self.assertAlmostEqual(x.cost, 140)
        with self.assertRaisesRegex(ValueError, "future terms"):
            fill(0, 1000, replace(TERMS, known_at=T + 4*DAY))

    def test_EV07_position_does_not_override_order_capacity(self):
        x = fill(10_000, -10_000, BORROW)
        self.assertEqual((x.filled, x.end, x.gap), (-10_000, 0, 10_000))
        self.assertEqual(x.reason, "PARTICIPATION_CAP")
        self.assertEqual(fill(x.end, -x.gap).filled, 0)  # locate must be rechecked

    def test_EV08_turnover_and_weekly_drag(self):
        orders = {k: fill(0, 10_000, replace(TERMS, sigma=0., spread=.002))
                  for k in "abcdefghij"}
        flat = {k: label(IN, replace(OUT, price=100.), action_at=T) for k in orders}
        w = settle(orders, flat, nav=NAV, financing=0., financing_at=OUT.known_at,
                   borrow={}, borrow_at=None)
        self.assertEqual(w.turnover, .5)
        self.assertFalse(w.turnover < .50)
        self.assertAlmostEqual(w.net_return, -.001)
        self.assertAlmostEqual(w.net_return * 52, -.052)
        self.assertIsNone(w.cost_share)
        capped = settle_one(fill(0, 20_000), flat["a"])
        self.assertAlmostEqual(capped.target_turnover, .1)
        self.assertAlmostEqual(capped.turnover, .05)

    def test_EV09_actual_days_threshold_and_locate(self):
        self.assertAlmostEqual(borrow_charge(1., .10, 5) * 10000, 13.888888889)
        self.assertAlmostEqual(borrow_charge(1., .10, 7) * 10000, 19.444444444)
        self.assertEqual(fill(0, -100, replace(BORROW, fee=.10)).filled, -100)
        self.assertEqual(fill(0, -100, replace(TERMS, fee=.10)).filled, 0)
        for terms in (replace(BORROW, fee=.1000001), replace(BORROW, fee_source="proxy"),
                      replace(BORROW, expires=T + 3*DAY)):
            self.assertEqual(fill(0, -100, terms).filled, 0)

    def test_EA04_no_inventory_or_liquidity_imputation(self):
        with self.assertRaisesRegex(ValueError, "prior position"):
            fill(None, 100)
        self.assertEqual(fill(None, 100, first=True).end, 100)
        self.assertEqual(fill(0, -100, replace(BORROW, available=None)).filled, 0)
        missing = fill(50, 100, replace(TERMS, spread=None))
        self.assertEqual((missing.end, missing.reason), (50, "MISSING_SPREAD"))
        self.assertEqual(fill(0, 100, replace(TERMS, adv=999_999)).end, 0)

    def test_DC11_split_then_distribution(self):
        exit_window = replace(OUT, price=51.)
        result = label(IN, exit_window, ratio=2, cash=2*1, action_at=T)
        self.assertAlmostEqual(result.gross, .04)
        w = settle_one(fill(0, 10), result)
        self.assertEqual(w.next_positions, {"x": 20})
        self.assertAlmostEqual(w.gross_pnl, 40)
        self.assertAlmostEqual(label(IN, replace(OUT, price=52), ratio=2, cash=2,
                                     includes_cash=True, action_at=T).gross, .04)

    def test_DC12_borrow_charge_exactly_at_boundary(self):
        late = T + 12*DAY
        f = fill(0, -10, BORROW)
        result = label(IN, OUT, action_at=T)
        w = settle_one(f, result, borrow={"x": 5.}, borrow_at=late, boundary=late)
        self.assertAlmostEqual(w.gross_pnl, -30.)
        self.assertIsNone(w.net_return)
        self.assertIsNone(w.borrow)
        self.assertIn("NET_BOUNDARY", w.reasons)
        after = settle_one(f, result, borrow={"x": 5.}, borrow_at=late, boundary=late + DAY)
        self.assertEqual(after.known_at, late)
        self.assertAlmostEqual(after.net_return, (-30 - f.cost - 5.) / NAV)

    def test_DC13_mutually_exclusive_widths(self):
        actual = fill(0, 1000)
        proxy = fill(0, 1000, replace(TERMS, spread_source="proxy", spread=.001))
        self.assertEqual((actual.spread_cost, proxy.spread_cost), (40., 50.))
        self.assertEqual(proxy.cost - actual.cost, 10.)

    def test_DC14_incremental_borrow_and_recall(self):
        a = fill(0, -100)
        b = fill(0, -100, replace(BORROW, available=30))
        self.assertEqual((a.end, a.gap, b.end, b.gap), (0, 100, -30, 70))
        old = fill(-30, -100)
        self.assertEqual((old.end, old.gap), (-30, 70))
        self.assertIsNone(settle_one(old, label(IN, OUT, action_at=T)).net_return)
        recall = fill(-30, -100, replace(BORROW, recall=True))
        self.assertEqual((recall.filled, recall.end, recall.reason), (30, 0, "RECALL"))
        delayed = fill(-20_000, -20_000, replace(BORROW, recall=True))
        self.assertEqual((delayed.end, delayed.gap), (-10_000, 10_000))


    def test_delist_cash_replaces_value_unknown_stays_pending(self):
        cases = dict(action_at=T + 9*DAY, delisted=True, horizon_end=OUT.end)
        known = label(IN, None, consideration=60, cash=2., **cases)
        self.assertAlmostEqual(known.gross, -.38)
        self.assertEqual(known.known_at, OUT.end)
        self.assertEqual(settle_one(fill(0, 100), known).next_positions["x"], 0.)
        with self.assertRaises(ValueError):
            label(IN, OUT, consideration=60, **cases)
        pending = label(IN, None, **cases)
        self.assertIsNone(pending.gross)
        self.assertEqual(pending.sensitivity, (-1., -.3, 0.))

    def test_real_vwap_or_block(self):
        with self.assertRaises(ValueError):
            Window.from_tape(Tape(0., 0, 0, 0, ()), end_at=T, known_at=T)
        tape = Tape(450., 3, 3, 0, ("v1",))
        window = Window.from_tape(tape, end_at=T, known_at=T + DAY)
        self.assertEqual(window.price, 150)
        proxy = replace(IN, source="close_volume_proxy")
        with self.assertRaises(ValueError):
            fill(0, 100, window=proxy)
        with self.assertRaises(ValueError):
            label(proxy, OUT, action_at=T)

    def test_cap_redistribution_and_residual_cash(self):
        ranked = {"a": .95, "b": .85, "c": .05, "d": .2}
        weights = allocation(ranked, {"a": .15, "b": .4, "c": .3, "d": .1},
                             long_budget=.5, short_budget=.5)
        self.assertEqual(weights, {"a": .15, "b": .35, "c": -.3, "d": 0.})
        with self.assertRaises(ValueError):
            allocation({"a": .95}, {"a": .5}, long_budget=.5, short_budget=.5)

    def test_one_cost_for_netted_order_allocated_by_external_flow(self):
        external = fill(0, 15000)
        orders = {"a": -5000, "b": 12000, "c": 8000}
        result = net_orders(orders, external)
        self.assertEqual(sum(q for q, _ in result.values()), 10000)
        self.assertAlmostEqual(sum(c for _, c in result.values()), external.cost)
        self.assertEqual(result["a"], (-5000., 0.))
        self.assertEqual(result["b"][0], 9000.)
        self.assertEqual(result["c"][0], 6000.)
        self.assertEqual(net_orders({"a": 5, "b": -5}, fill(0, 0)),
                         {"a": (5, 0.), "b": (-5, 0.)})
        with self.assertRaises(ValueError):
            net_orders({"a": 2}, external)

    def test_drift_final_liquidation_financing_and_cash_flows(self):
        f = fill(None, 100, first=True)
        result = label(IN, OUT, action_at=T)
        self.assertIsNone(settle_one(f, result, financing=None).net_return)
        week = settle_one(f, result, financing=10., cash_flow=500.)
        self.assertAlmostEqual(week.net_return, (300. - f.cost - 10.) / NAV)
        self.assertAlmostEqual(week.end_nav, (1 + week.net_return) * NAV + 500.)
        closing = execute(100, 0., OUT, TERMS, nav=week.end_nav, order_at=IN.end)
        self.assertAlmostEqual(closing.drift_weight, 10300. / week.end_nav)
        opts = dict(nav=week.end_nav, financing=0., financing_at=OUT.end,
                    borrow={}, borrow_at=None, previous=week.next_positions)
        end = settle({"x": closing}, {}, **opts)
        self.assertAlmostEqual(end.end_nav, week.end_nav - closing.cost)
        self.assertAlmostEqual(end.turnover, .5 * abs(closing.drift_weight))
        with self.assertRaisesRegex(ValueError, "inventory"):
            settle({"y": closing}, {}, **opts)
        weekly, annual = sharpes([week, end], [.0001, .0001])
        self.assertAlmostEqual(annual, weekly * sqrt(52))
        self.assertEqual(sharpes([week, replace(end, net_return=None)], [0, 0]), (None, None))


    def test_broker_calendar_no_skipped_weekends_or_missing_rates(self):
        start = T.date()
        rows = [Accrual(start + i*DAY, -1000., .06, {"x": 1000 + i}, {"x": .10},
                        T + (i+1)*DAY) for i in range(7)]
        fees = funding(start, start + 7*DAY, rows[::-1], cash_basis=365)
        self.assertAlmostEqual(fees["financing"], 1000*.06*7 / 365)
        self.assertAlmostEqual(fees["borrow"]["x"], 1003*.10*7 / 360)
        self.assertEqual(fees["borrow_at"], T + 7*DAY)
        for bad in (rows[:1] + rows[3:], [*rows, rows[2]],
                    [replace(rows[0], fee_rates={}), *rows[1:]]):
            with self.assertRaises(ValueError):
                funding(start, start + 7*DAY, bad, cash_basis=365)

    def test_aggregate_cost_share_keeps_losses(self):
        week = settle_one(fill(0, 100), label(IN, OUT, action_at=T))
        loss = replace(week, gross_pnl=-100.)
        self.assertAlmostEqual(cost_ratio([week, loss]), (week.costs + loss.costs) / 200.)
        self.assertIsNone(cost_ratio([week, replace(week, costs=None)]))
        self.assertIsNone(cost_ratio([loss]))


    def test_reject_mixed_exit_horizons_and_entry_prices(self):
        fills = {"x": fill(0, 10), "y": fill(0, 15)}
        labels = {"x": label(IN, OUT, action_at=T),
                  "y": label(IN, replace(OUT, known_at=OUT.end + DAY), action_at=T)}
        opts = dict(nav=NAV, financing=0., financing_at=OUT.end, borrow={}, borrow_at=None)
        with self.assertRaisesRegex(ValueError, "mixed marking"):
            settle(fills, labels, **opts)
        late = replace(OUT, end_at=OUT.end, known_at=OUT.end + DAY)
        labels["y"] = label(IN, late, action_at=T)
        self.assertEqual(settle(fills, labels, **opts).known_at, OUT.end + DAY)
        labels["y"] = label(replace(IN, price=99), late, action_at=T)
        with self.assertRaisesRegex(ValueError, "entry basis"):
            settle(fills, labels, **opts)
