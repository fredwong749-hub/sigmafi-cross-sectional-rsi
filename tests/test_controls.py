from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from pathlib import Path
from functools import partial
from tempfile import TemporaryDirectory
import unittest

import numpy as np

from mining.controls import (Daily, TrainResult, factor_view, isolated_replay,
                             rank_ic, synthetic_path)
from mining.ledger import Ledger, Rejected, Trial
from mining.market import Clock, Mode, Read, Revision, check_prefix


isolated_replay = partial(isolated_replay, permitted_bins=frozenset(range(3)),
                          validation_rounds=frozenset({1, 2}))


class ControlTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.db = Path(directory.name) / "receipts.db"
        self.ledger = Ledger(self.db, "synthetic:2026:v1")
        self.m = Trial("r1", "main", "train", 1, "locked-x")
        self.c = replace(self.m, arm="control")
        self.now = datetime(2026, 1, 5, 15, tzinfo=timezone.utc)
        self.ask = Read(self.now, self.now, Mode.HISTORY)
        self.a = TrainResult("main", 1, 1, "x", 0.1, (2, 0, 1, 2))
        self.b = replace(self.a, generation=2, identity="y", fitness=0.2)
        self.candidate = replace(self.a, arm="control", identity="secret")

    def test_RD16_first_receipt_not_completion(self):
        self.assertEqual(self.ledger.reserve([self.m, self.c]), [1, 2])
        self.assertEqual(self.ledger.reserve([self.m]), [1])
        audit = Ledger(self.db, "synthetic:2026:v1").audit()
        self.assertEqual(audit["first"], {"locked-x": "main"})
        self.assertEqual(audit["counts"], {("main", "train"): 1, ("control", "train"): 1})
        self.assertEqual(audit["events"], ["retry"])

    def test_RD17_opaque_other_arm(self):
        first = isolated_replay("main", [self.b, self.a, self.candidate], {}, epsilon=0)
        changed = replace(self.candidate, identity="secret2", fitness=100)
        second = isolated_replay("main", [changed, self.a, self.b],
                                 {("control", 1, "secret2"): True}, epsilon=0)
        self.assertEqual(first, second)
        self.assertEqual(first.feedback[0], ((1, 2, 0, 1, 2, ""),))
        with self.assertRaises(Rejected):
            isolated_replay("main", [replace(self.a, failure="shadow=0.1")], {}, epsilon=0)

    def test_RD18_four_paths_are_atomic(self):
        items = [replace(self.m, request=str(i), identity=str(i), stage="recheck")
                 for i in range(9)]
        self.ledger.reserve(items[:5])
        with self.assertRaises(Rejected):
            self.ledger.reserve(items[5:])
        self.assertEqual(self.ledger.audit()["charged"], 5)
        self.assertEqual(self.ledger.audit()["events"], ["reject"])

    def test_HC01_prefix_and_future_inputs(self):
        def rows(hour, price):
            t = self.now + timedelta(hours=hour)
            return Revision(("A",), hour+1, str(hour), Clock(t, t, t, t), price)
        def project(future):
            return factor_view(self.ask, {k: [rows(0, 12), rows(1, future)]
                               for k in ("close", "event", "member", "text")},
                               ("close", "event", "member", "text"),
                               frozenset(("close", "event", "member", "text")))
        check_prefix(project(100), project(-1))
        self.assertEqual(project(100)["close"][("A",)], ("0", 12))

    def test_HC02_negative_and_positive_control(self):
        with self.assertRaisesRegex(Rejected, "TIME_DENIED"):
            factor_view(self.ask, {}, ("future_return",), frozenset({"future_return"}))
        y = np.arange(20)
        self.assertAlmostEqual(rank_ic(y, y), 1)
        self.assertAlmostEqual(rank_ic(-y, y), -1)
        with self.assertRaises(Rejected):
            rank_ic(y, np.ones_like(y))

    def test_HC04_labels_share_price_chain(self):
        bars = [Daily(100, 1000)] * 12
        bars[5] = Daily(110, 1000)
        out = synthetic_path(tuple(bars), half_spread=.001)
        np.testing.assert_allclose(out["labels"], [.1, 0, 0, 0, 0, 100/110-1, 0])
        np.testing.assert_allclose(out["cost"][[0, 5]], [.21, .21])
        self.assertAlmostEqual(out["net"][0], .0979)
        self.assertEqual(out["dvol"][5], 110000)
        bars[5:] = [Daily(55, 2000, 2)] + [Daily(50, 2000)] * 6
        adjusted = synthetic_path(tuple(bars), half_spread=.001)
        for field in ("labels", "ret", "net", "dvol"):
            np.testing.assert_allclose(adjusted[field], out[field])
        self.assertAlmostEqual(adjusted["cost"][5], .105)
        bars[5] = Daily(55, 2000, 1)
        wrong = synthetic_path(tuple(bars))
        self.assertAlmostEqual(wrong["labels"][0], -.45)
        np.testing.assert_equal(wrong["ret"][:4], adjusted["ret"][:4])

    def test_HC06_charge_prescreen_leak_and_stop(self):
        group = [replace(self.m, request=str(i)) for i in range(20)]
        self.ledger.reserve(group)
        self.assertEqual(self.ledger.audit()["charged"], 20)
        leak = Ledger(self.db.with_name("leak.db"), "leak")
        with self.assertRaisesRegex(Rejected, "prescreen"):
            leak.reserve(group, prescreen_leaked=40)
        self.assertEqual(leak.audit()["charged"], 60)
        with self.assertRaisesRegex(Rejected, "stopped"):
            leak.reserve([self.c])

    def test_HC07_retry_and_last_slot(self):
        self.ledger.reserve([self.m, self.c])
        self.ledger.reserve([self.m])
        with self.assertRaises(Rejected):
            self.ledger.reserve([replace(self.m, direction=-1)])
        self.ledger.reserve([replace(self.m, request="flip", direction=-1)])
        self.assertEqual(self.ledger.audit()["charged"], 3)
        def consume(i):
            try:
                self.ledger.reserve([replace(self.m, stage="recheck", request=f"review{i}")])
                return True
            except Rejected:
                return False
        self.assertTrue(all(consume(i) for i in range(7)))
        with ThreadPoolExecutor(2) as pool:
            self.assertEqual(sum(pool.map(consume, (8, 9))), 1)
        self.assertEqual(self.ledger.audit()["charged"], 11)

    def test_HC10_async_does_not_change_local_state(self):
        loser = replace(self.a, identity="a", fitness=1, slot=2, failure="COST_EATEN")
        rows = [self.a, self.b, self.candidate, loser]
        result = isolated_replay("main", rows, {}, epsilon=.2)
        self.assertEqual(result.parents, ("x", "x"))
        self.assertEqual(result, isolated_replay("main", rows[::-1], {}, epsilon=.2))
        with self.assertRaises(Rejected):
            isolated_replay("main", rows + [self.a], {}, epsilon=.2)

    def test_HC11_validation_only_after_seal(self):
        def run(bit):
            return isolated_replay("main", [self.a, self.b],
                                   {("main", 1, "x"): bit}, epsilon=0)
        yes, no = run(True), run(False)
        self.assertEqual(yes.confirmed, ("x",))
        self.assertEqual(no.confirmed, ())
        self.assertEqual(replace(yes, confirmed=()), no)

    def test_HC21_no_reuse_after_policy_change(self):
        self.ledger.reserve([self.m])
        with self.assertRaisesRegex(Rejected, "recalibration"):
            Ledger(self.db, "synthetic:2026:v2")
        with self.assertRaises(Rejected):
            self.ledger.reserve([replace(self.c, stage="holdout")])
        self.assertEqual(self.ledger.audit()["charged"], 1)

    def test_invalid_requests_and_frozen_domains(self):
        with self.assertRaises(Rejected):
            self.ledger.reserve([replace(self.m, stage="validation")])
        with self.assertRaises(Rejected):
            self.ledger.reserve([], prescreen_leaked=60)
        self.assertEqual(self.ledger.audit()["charged"], 60)
        self.assertTrue(self.ledger.audit()["stopped"])
        with self.assertRaises(Rejected):
            isolated_replay("control", [self.candidate], {}, epsilon=0,
                            validation_rounds=frozenset(range(1, 32)))
        with self.assertRaises(Rejected):
            isolated_replay("main", [replace(self.a, bins=(0, 1, 2, 2**64))], {}, epsilon=0)
        withdrawn = Revision(("A",), 1, "s", Clock(*[self.now]*4), None)
        with self.assertRaises(Rejected):
            factor_view(self.ask, {"x": [withdrawn]}, ("x",), frozenset({"x"}))
