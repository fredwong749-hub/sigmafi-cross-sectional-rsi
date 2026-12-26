"""Astra 11, deterministic arithmetic and policy checks, no production runs."""
from dataclasses import replace
from itertools import product
import math
import unittest

import numpy as np
from scipy.stats import norm

from mining import calibration as stats
from mining import calibration_rules as rules
from mining import calibration_sim as sim


class NullCalibrationTests(unittest.TestCase):
    def test_HC03_rank_zero_is_stronger_than_equal_means(self):
        a = sim.binary_paths((.10, .10))
        b = sim.binary_paths((.01, .01))
        self.assertAlmostEqual(a.mean(), 0)
        self.assertAlmostEqual(b.mean(), 0)
        self.assertEqual(sim.paired_rank_ic(a[:, None], b[None, :]), -.25)
        # Integrate over both permutations of each independent continuous pair.
        pair = np.random.default_rng(18).uniform(-.1, .1, (1000, 2))
        self.assertEqual(sim.paired_rank_ic(pair, pair[:, ::-1]), 0)
        with self.assertRaises(ValueError):
            sim.paired_rank_ic(a, a)

    def test_HC05_non_poolable_placebo_panels(self):
        for group, n, allowed in (("random", 1000, 9), ("designated", 114, 1)):
            ids = tuple(map(str, range(n)))
            outcomes = {key: i < allowed for i, key in enumerate(ids)}
            self.assertTrue(stats.placebo_check(group, ids, outcomes))
            outcomes[ids[allowed]] = True
            self.assertFalse(stats.placebo_check(group, ids, outcomes))
            outcomes[ids[-1]] = None
            with self.assertRaises(stats.IncompleteEvidence):
                stats.placebo_check(group, ids, outcomes)
            outcomes.pop(ids[-1])
            with self.assertRaises(stats.IncompleteEvidence):
                stats.placebo_check(group, ids, outcomes)
            outcomes["substitute"] = False
            with self.assertRaises(stats.IncompleteEvidence):
                stats.placebo_check(group, ids, outcomes)

    def test_HC08_archive_and_quota_are_independent_of_promotion(self):
        rules.check_quota((8, 8, 4))
        for invalid in ((8, 9, 3), (7, 7, 5)):
            with self.assertRaises(ValueError):
                rules.check_quota(invalid)
        cells = {k: [f"{k}-{i}" for i in range(3)] for k in product(range(3), repeat=3)}
        self.assertEqual(rules.archive_size(cells), 81)
        cells[0, 0, 0].append("extra")
        with self.assertRaises(ValueError):
            rules.archive_size(cells)
        cells[0, 0, 0] = [cells[1, 0, 0][0]]
        with self.assertRaises(ValueError):
            rules.archive_size(cells)
        for value, expected in ((.51, False), (.5, False), (.499, True)):
            self.assertEqual(rules.promotable(value, train_pass=True, validation_pass=True,
                                              correlation_pass=True), expected)

    def test_HC09_promotion_bit_changes_legacy_reward_only(self):
        def reward(bit, protocol):
            return rules.island_reward([rules.Improvement("A", .05, 0, bit)],
                                       quota=6, scale=.1, protocol=protocol)

        self.assertEqual(reward(False, "legacy"), 1 / 12)
        self.assertEqual(reward(True, "legacy"), 1 / 3)
        for bit in (False, True, None):
            self.assertEqual(reward(bit, "HC6"), 1 / 12)
        with self.assertRaises(stats.IncompleteEvidence):
            reward(None, "legacy")
        full = [rules.Improvement(str(k), .05, 0, True) for k in range(6)]
        val = rules.island_reward(full, quota=6, scale=.1, protocol="legacy")
        self.assertEqual(val, 2)
        with self.assertRaises(ValueError):
            rules.bernoulli_observation(val)

    def test_HC12_restart_does_not_reset_ledger(self):
        for generations, rho, seed in ((28, .85, None), (30, 0, "X"), (1, .850001, "X")):
            self.assertEqual(rules.control_restart(generations, rho, ["X", "Y"], charged=360),
                             (seed, 360))
        with self.assertRaises(stats.IncompleteEvidence):
            rules.control_restart(30, 0, [], charged=360)

    def test_HC13_statistical_gates_reject_incomplete_evidence(self):
        ids = ("A", "B", "C")
        matrix = dict(A=[1, 3] * 4, B=[-2, 0, -1, 1, 2, 4, 3, 5], C=[-1, 1] * 4)
        def pbo(weekly):
            return stats.pbo(ids, weekly, n_weeks=8, blocks=4, overlaps=np.eye(8, dtype=bool))

        point, splits = pbo(matrix)
        self.assertEqual(point, 2 / 6)
        self.assertEqual([s.relative_rank for s in splits], [.5, .75, .75, .75, .75, .25])
        self.assertEqual([s.winner for s in splits], ["A"] * 5 + ["B"])
        with self.assertRaises(stats.IncompleteEvidence):
            pbo(dict(matrix, C=[0] * 4 + [-1, 1] * 2))
        scores = stats.dsr(ids, matrix, n_weeks=8, n_effective=3)
        self.assertGreater(scores["A"], scores["C"])
        for bad in (dict(A=matrix["A"], C=matrix["C"]),
                    dict(matrix, C=[np.nan] * 8), dict(matrix, C=[None] * 8),
                    dict(matrix, C=[1, 2])):
            with self.assertRaises(stats.IncompleteEvidence):
                stats.dsr(ids, bad, n_weeks=8, n_effective=3)
            with self.assertRaises(stats.IncompleteEvidence):
                pbo(bad)
        with self.assertRaises(stats.IncompleteEvidence):
            stats.dsr(ids, matrix, n_weeks=8, n_effective=np.nan)
        p = dict(A=.03, B=.06, C=.2)
        self.assertEqual(stats.bh(ids, p, approved=True), ("A", "B"))
        with self.assertRaises(stats.IncompleteEvidence):
            stats.bh(ids, p, approved=False)
        for bad in (dict(A=.03), dict(p, B=None), dict(p, C=math.nan)):
            with self.assertRaises(stats.IncompleteEvidence):
                stats.bh(ids, bad, approved=True)

    def test_HC14_tail_keeps_ties_and_uses_add_one(self):
        maxima = list(range(19, 0, -1))
        self.assertEqual(stats.critical_value(maxima, .05), 19)
        with self.assertRaises(stats.IncompleteEvidence):
            stats.critical_value(maxima[:-1], .05)
        self.assertEqual(stats.right_tail(maxima, 20, exchangeable=True), 1 / 20)
        self.assertEqual(stats.right_tail(maxima, 19, exchangeable=True), 2 / 20)
        with self.assertRaises(stats.IncompleteEvidence):
            stats.right_tail(maxima, 22, exchangeable=False)

    def test_HC15_changed_penalty_changes_parent_identity(self):
        options = ((.3, .10), (.22, .02))
        def winner(k):
            values = [stats.lcb(ir, se, k) for ir, se in options]
            return [round(v, 8) for v in values], int(np.argmax(values))

        self.assertEqual(winner(.5), ([.25, .21], 0))
        self.assertEqual(winner(2), ([.10, .18], 1))
        with self.assertRaises(stats.IncompleteEvidence):
            stats.lcb(.2, 0, 2)

    def test_HC16_bad_protocol_is_not_a_tie(self):
        main, control = rules.Arm(560, 20, 4), rules.Arm(372, 10, 0)
        self.assertAlmostEqual(main.s, 3.5714, places=4)
        self.assertAlmostEqual(control.s, 2.6882, places=4)
        self.assertEqual(rules.organization(main, control, 1, protocol_valid=True), "G2-A")
        self.assertEqual(rules.organization(main, control, 0, protocol_valid=True),
                         "INCONCLUSIVE_DEFAULT_G1-D")
        self.assertEqual(rules.organization(main, rules.Arm(372, 20, 5),
                                            0, protocol_valid=True), "G1-D")
        for a, valid in ((None, True), (np.nan, True), (1, False), (5, True)):
            with self.assertRaises(stats.IncompleteEvidence):
                rules.organization(main, control, a, protocol_valid=valid)
        for count in (np.nan, None, 0, -1, 9):
            with self.assertRaises(ValueError):
                rules.Arm(count, 10, 1)

    def test_HC17_equal_budget_prefix_does_not_look_ahead(self):
        records = [rules.Outcome(True, 20 * (j // 20 + 1)) for j in range(380)]
        snap = rules.main_prefix(records)
        self.assertEqual((snap.complete_rounds, snap.open_slots), (18, 12))
        self.assertEqual(len(snap.first), len(snap.second))
        self.assertEqual(snap.second, (True,) * 174 + (None,) * 12)
        self.assertIsNone(snap.slope)
        flipped = records[:360] + [replace(v, screened=False) for v in records[360:]]
        self.assertEqual(snap, rules.main_prefix(flipped))
        self.assertAlmostEqual(rules.main_prefix(flipped, cutoff=380).slope, -2000 / 190)
        with self.assertRaises(stats.IncompleteEvidence):
            rules.Outcome(True, 371, submitted=False, validation=False)

    def test_HC18_shadow_gate_support_is_not_a_five_gate_certificate(self):
        self.assertEqual(rules.shadow_support(932, 885, 7, 23), (False, False))
        self.assertEqual(rules.shadow_support(932, 886, 8, 22), (True, True))
        self.assertEqual(rules.shadow_support(932, 886, 8, 21), (True, False))
        for invalid in (None, np.nan, 933, 0, -1):
            with self.assertRaises(ValueError):
                rules.shadow_support(932, invalid, 8, 22)

    def test_HC19_clopper_pearson_worst_case_and_joint_bounds(self):
        observed = stats.season_risk(1000, 4, 0, delta=.05)
        worst = stats.season_risk(1000, 4, 1, delta=.05)
        self.assertLess(observed.upper, .01)
        self.assertAlmostEqual(worst.upper, .01048407691141565)
        self.assertEqual((worst.observed_fraction, worst.worst_fraction), (.004, .005))
        for n, claims in ((299, 1), (477, 6)):
            self.assertGreater(stats.season_risk(n-1, 0, 0, delta=.05, claims=claims).upper, .01)
            self.assertLess(stats.season_risk(n, 0, 0, delta=.05, claims=claims).upper, .01)
        self.assertEqual(stats.season_risk(12, 12, 0, delta=.05).upper, 1)

    def test_HC20_reproduce_assembly_using_an_independent_score_channel(self):
        expected = [
            (0., 3.8540, 3.8765, (491, 461, 541, 500)),
            (.5, 3.8550, 5.3754, (9970, 486, 487, 475)),
            (.8, 3.7286, 7.2973, (10000, 517, 516, 500)),
        ]
        for rho, fixed, adaptive, counts in expected:
            with self.subTest(rho=rho):
                m = sim.compare_search(rho)
                self.assertEqual(round(m.fixed_cutoff, 4), fixed)
                self.assertEqual(round(m.adaptive_cutoff, 4), adaptive)
                self.assertEqual((m.adaptive_using_fixed, m.adaptive_using_own,
                                  m.fixed_using_own, m.independent_winner), counts)
                if rho == 0:
                    self.assertAlmostEqual(norm.cdf(m.adaptive_cutoff) ** 932, .95, delta=.01)

    def test_HC22_oracle_counts_are_per_mechanism_and_regime(self):
        items = [rules.Discovery(str(i), "real", "same trades", True) for i in range(9)]
        items.extend([rules.Discovery("Y", "conditional", "Y trades", True),
                      rules.Discovery("Z", "noise", "Z trades", True)])
        truth = dict(real=True, conditional=True, noise=False)
        good = rules.attribute(items, truth)
        self.assertEqual((good.candidates, good.mechanisms, good.trading_groups,
                          good.excess_claims, good.false_families), (11, 3, 3, 8, 1))
        broken = rules.attribute(items, dict(truth, conditional=False))
        self.assertEqual((broken.true_families, broken.false_families), (1, 2))
        unknown = rules.attribute(items, dict(truth, conditional=None))
        self.assertEqual(unknown.false_share_bounds, (1 / 3, 2 / 3))
        with self.assertRaises(stats.IncompleteEvidence):
            rules.attribute(items, dict(real=True, conditional=True))
