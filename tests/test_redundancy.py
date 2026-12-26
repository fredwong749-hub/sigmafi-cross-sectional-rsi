"""Astra 10 fixtures. RD16–18 are handled by the isolation and ledger tests."""
from datetime import datetime, timedelta, timezone
import unittest

import numpy as np

from mining import redundancy as rd
from mining import redundancy_stress as stress


class RedundancyTest(unittest.TestCase):
    def test_RD01_expression_identity(self):
        first = rd.Expression("rank(add(profit,ocf))", "1", "a")
        second = rd.Expression(" rank( add(ocf, profit)) ", "1", "a")
        self.assertEqual(first, second)
        self.assertNotEqual(first.original, second.original)
        self.assertNotEqual(first, rd.Expression(first.original, "1", "b"))
        self.assertNotEqual(rd.canonical_expression("rank(sub(profit,ocf))"),
                            rd.canonical_expression("rank(sub(ocf,profit))"))
        self.assertEqual(rd.canonical_expression("mul(rank(ret),rank(dvol))"),
                         "mul(rank(dvol),rank(ret))")
        for expr in ("ret;", "profit()", "lag(ret,05)", "lag(ret,-5)", "rank(future)",
                     "rank(ret) + rank(ret)", "industry", "mean(ret,5,)", "ret,ret",
                     "neg(" * 15 + "ret" + ")" * 15):
            with self.subTest(expr=expr), self.assertRaises(ValueError):
                rd.canonical_expression(expr)

    def test_RD02_apply_registered_sign_once(self):
        a, b = [1, 2, 3], [-1, -2, -3]
        self.assertEqual(rd.compare_scores(a, b, signs=(1, -1)).rho, 1)
        self.assertEqual(rd.compare_scores(a, b, signs=(1, 1)).rho, -1)
        self.assertIsNone(rd.compare_scores(a, [1, 1, 1], signs=(1, 1)).rho)
        self.assertAlmostEqual(rd.compare_scores(a, [1, 1, 3], signs=(1, 1)).rho, np.sqrt(.75))
        with self.assertRaises(ValueError):
            rd.compare_scores(a, b, signs=(1, 0))

    def test_RD03_sparse_support_does_not_certify_independence(self):
        a, b = np.arange(100, dtype=float), np.arange(100, dtype=float)
        a[51:], b[:49] = np.nan, np.nan
        pair = rd.compare_scores(a, b, signs=(1, 1))
        self.assertEqual(pair.rho, 1)
        self.assertEqual(pair.union, 100)
        self.assertEqual(pair.coverage, (.51, .51, .02))
        self.assertEqual(pair.fraction_of_smaller, 2 / 51)
        self.assertEqual(pair.status, "INCOMPLETE")
        self.assertIsNone(rd.weekly_similarity([pair], min_weeks=1)["supported_abs_mean"])

    def test_RD04_vendor_aliases_share_a_filing(self):
        chain, denominator = frozenset(["filing"]), frozenset(["assets"])
        x = rd.Lineage(chain, frozenset(["profit", "assets"]), denominator)
        y = rd.Lineage(chain, frozenset(["ocf", "assets"]), denominator)
        result = rd.compare_lineage(x, y)
        self.assertEqual(result["unique_chains"], 1)
        self.assertEqual(result["shared_denominators"], denominator)
        self.assertEqual(result["concept_jaccard"], 1 / 3)

    def test_RD05_joint_span_and_deficient_design_are_different(self):
        y = [1, 2, 3, 4, 5]
        x, z = [1, 3, 5, 2, 4], [3, 2, 1, 5, 4]
        for v in (x, z):
            self.assertEqual(rd.compare_scores(v, y, signs=(1, 1)).rho, .5)
        proj = rd.conditional_ic(y, np.column_stack((x, z)), y, residual_tol=1e-15)
        self.assertEqual((proj.status, proj.rank, proj.residual_ic), ("SPANNED", 3, None))
        deficient = rd.conditional_ic(y, np.column_stack((x, x)), y, residual_tol=1e-15)
        self.assertEqual((deficient.status, deficient.rank), ("RANK_DEFICIENT", 2))
        partial = rd.conditional_ic(y, np.column_stack((x,)), y, residual_tol=1e-15)
        self.assertAlmostEqual(partial.residual_fraction, .75)
        self.assertIsNotNone(partial.residual_ic)

    def test_RD06_tail_trades_and_sign_cancellation(self):
        x = np.arange(1, 11)
        y = np.array([1, 9, 8, 7, 6, 5, 4, 3, 2, 10])
        self.assertAlmostEqual(rd.compare_scores(x, y, signs=(1, 1)).rho, -1 / 55)
        for end in (np.argmax, np.argmin):
            self.assertEqual(rd.leg_overlap({end(x): 1}, {end(y): 1}), 1)
        weeks = [rd.compare_scores(x, v, signs=(1, 1), min_common=10) for v in (x, -x)]
        s = rd.weekly_similarity(weeks, min_weeks=2)
        self.assertEqual((s["abs_mean"], s["mean_abs"], s["supported_abs_mean"]), (0, 1, 0))

    def test_RD07_native_legs(self):
        x, y = {"a": 6, "b": 4}, {"b": .4, "c": .6}
        self.assertEqual(rd.leg_overlap(x, y), .4)
        self.assertIsNone(rd.leg_overlap(x, None))
        self.assertIsNone(rd.leg_overlap(x, {}))
        with self.assertRaises(ValueError):
            rd.leg_overlap(x, {"b": float("nan")})

    def test_RD08_no_cross_window_netting(self):
        x, y = {("t", "a"): 60, ("t", "b"): -40}, {("t", "a"): 30, ("t", "b"): 70}
        self.assertEqual(rd.order_overlap(x, y), rd.OrderOverlap(200, .30, .40, 1, 0))
        next_window = {("u", sid): amount for (_, sid), amount in y.items()}
        self.assertEqual(rd.order_overlap(x, next_window), rd.OrderOverlap(200, 0, 0, 2, 2))
        self.assertIsNone(rd.order_overlap({}, {}).same)

    def test_RD09_archive_and_promotion_are_separate(self):
        inputs = [.3, .7, .700001, -.85, .850001]
        cases = [rd.correlation_checks(r) for r in inputs]
        self.assertEqual([c["archive"] for c in cases], ["MID", "MID", "HIGH", "HIGH", None])
        self.assertEqual([c["promotion_correlation_pass"] for c in cases],
                         [True, True, False, False, False])
        self.assertEqual(cases[1]["status"], "UNRESOLVED")
        self.assertFalse(cases[1]["library_pass"])
        with self.assertRaises(ValueError):
            rd.correlation_checks(float("nan"))

    def test_RD10_complete_linkage_and_missing_edges(self):
        evidence = {("A", "B"): .9, ("B", "C"): .8}
        observed = rd.trade_clusters(["A", "B", "C"], {**evidence, ("A", "C"): None})
        unknown = rd.trade_clusters(["C", "B", "A"], evidence)
        self.assertEqual(observed.groups, (("A", "B"), ("C",)))
        self.assertEqual(unknown.groups, observed.groups)
        self.assertEqual(unknown.unknown, {("A", "C")})
        self.assertEqual(unknown.bridges, {("B", "C")})
        self.assertFalse(observed.unknown)
        tied = rd.trade_clusters(["C", "B", "A"], {("C", "B"): .8, ("A", "B"): .8})
        self.assertEqual(tied.groups, observed.groups)

    def test_RD11_complete_spectral_participation(self):
        a, b = [1, -1, 1, -1], [1, 1, -1, -1]
        for second, expected in [(a, 1), (b, 2)]:
            self.assertAlmostEqual(rd.spectral_participation(np.column_stack((a, second)),
                                                             min_weeks=4), expected)
        bad = np.column_stack((a, b, [1, 1, np.nan, -1]))
        self.assertIsNone(rd.spectral_participation(bad, min_weeks=4))

    def test_RD12_late_settlement_and_future_perturbation(self):
        t = datetime(2026, 4, 6, 8, tzinfo=timezone.utc)
        week, minute = timedelta(weeks=1), timedelta(minutes=1)
        x = np.array([[1.], [2.], [3.]])
        rows = [rd.Observation(t - 2*week, t - week, t - minute, x, np.array([1, 2, 3])),
                rd.Observation(t - week, t - minute, t + minute, x, np.ones(3))]
        def fit(y):
            holdout = rd.Observation(t, t + week, t + week, x, y)
            return rd.fit_prefix(rows + [holdout], t, penalty=.1, min_weeks=1)
        prefix = fit(np.ones(3))
        self.assertEqual(prefix.used_weeks, (t - 2*week,))
        self.assertEqual(prefix, fit(np.full(3, np.nan)))
        with self.assertRaises(ValueError):
            rd.fit_prefix(rows, t, penalty=.1, min_weeks=2)

    def test_RD13_four_path_marginal_returns(self):
        differences = rd.marginal_returns([10], [14], [13], [15])
        self.assertEqual({k: v.item() for k, v in differences.items()},
                         {"y_given_x": 1, "x_given_y": 2, "replace_x": -1, "interaction": -2})
        with self.assertRaises(ValueError):
            rd.marginal_returns([10], [14], [13], [15, 16])

    def test_RD14_clone_budget_before_rounding(self):
        def settle(targets):
            qty = int(rd.combine_targets({"X": targets}, {"X": 1}))
            filled = min(qty, 4)
            cost = filled * .02
            borrow = filled * .03
            return qty, filled, cost, borrow, 100 - filled - cost - borrow
        self.assertEqual(sum(int(5 / 8) for _ in range(8)), 0)
        self.assertEqual(settle([5] * 8), settle([5]))
        self.assertEqual(settle([5])[0:2], (5, 4))
        with self.assertRaises(ValueError):
            rd.combine_targets({"X": [1, 1]}, {"X": 2})

    def test_RD15_upper_bound_and_protective_evidence(self):
        for hi, small in [(2, False), (1, False), (.8, True)]:
            for evidence in (None, False, True):
                res = rd.redundancy_evidence((-2 if hi == 2 else -1, hi), 1,
                                             shared_origin=True, same_side=True,
                                             protection_excluded=evidence)
                self.assertEqual(res["below_bound"], small)
                self.assertEqual(res["redundancy_supported"], small and evidence is True)

    def test_RD19_reproducible_regime_shock(self):
        result = stress.run_stress()
        tables = {
            "mean_ic": [[.01965, .02354, .02150, .02244, .00966],
                        [.01088, -.00668, .01215, -.00992, .02338]],
            "mean_icir": [[.30166, .36046, .33132, .34324, .14810],
                          [.16528, -.10148, .18732, -.15141, .36495]],
            "paired_delta": [-.02914, .28880], "paired_se": [.00786, .00875],
        }
        for name, table in tables.items():
            np.testing.assert_allclose(result[name], table, atol=5e-6, rtol=0)
        np.testing.assert_array_equal(result["wins"], [23, 64])
        pairs = result["pairs"]
        np.testing.assert_allclose([pairs.min(), pairs.max(), pairs.mean()],
                                   [.57343, .58234, .57820], atol=5e-6, rtol=0)

        factors, other, labels = stress.synthetic_market(np.random.default_rng(100926))
        scores = stress.frozen_scores(factors, other)
        doubled = np.repeat(factors[:, :, ::-1], 2, axis=2)
        after = stress.frozen_scores(doubled, other)
        np.testing.assert_allclose(scores[:, :, 2], after[:, :, 2], atol=1e-14, rtol=0)
        np.testing.assert_array_equal(scores[:, :, 2].argsort(axis=1), after[:, :, 2].argsort(axis=1))
        self.assertEqual(doubled.shape[2] / (doubled.shape[2] + 1), 18 / 19)
        before = stress.weekly_ic(scores, labels)
        labels[130:] *= -1
        new_scores = stress.frozen_scores(factors, other)
        np.testing.assert_array_equal(scores[:130], new_scores[:130])
        np.testing.assert_array_equal(stress.weekly_ic(new_scores, labels)[:130], before[:130])


if __name__ == "__main__":
    unittest.main()
