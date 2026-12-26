from copy import deepcopy
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from mining.preflight import CASES, QUEUE, RECEIPTS, ROOT, evidence, fingerprint, queue


class PreflightTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.file = Path(tmp.name) / "bundle.json"
        self.build = fingerprint(ROOT)
        self.bundle = {"release": "fixture", "build": self.build}
        for stage, keys in RECEIPTS.items():
            records = {}
            for key in keys:
                name = stage + "-" + key
                path = self.file.parent / name
                path.write_bytes(name.encode())
                records[key] = {"file": name, "sha256": hashlib.sha256(name.encode()).hexdigest()}
            self.bundle[stage] = dict(status="PASS", reviewer="fixture-only",
                                      release="fixture", proofs=records)
        self.bundle["P10a"].update(min_foundation=1, min_filing_status=.95)
        self.bundle["P11a"].update(worlds=1000, claims=1, risk_limit=.01,
                                   min_power=.8, delta=.05)
        self.bundle["P11b"].update(random=dict(evaluated=1000, hits=9),
                                   osap=dict(evaluated=114, hits=1), full_policy=True,
                                   independent=True, worlds=1000, false_seasons=4,
                                   unresolved=0, power_lower=.8)

    def verify(self, bundle, build=None):
        raw = json.dumps(bundle).encode()
        self.file.write_bytes(raw)
        return evidence(self.file, hashlib.sha256(raw).hexdigest(), build or self.build)

    def test_queue_is_topological_and_complete(self):
        rows = queue(ROOT / QUEUE)
        ids = [x for group in rows for x in group["cases"].split()]
        self.assertEqual((len(ids), set(ids)), (59, CASES))
        path = self.file.parent / "damaged.csv"
        text = (ROOT / QUEUE).read_text(encoding="utf8")
        for old, new in [("MP01", "MP02"), ("RD19", ""), ("A01,P0,-", "A01,P0,A02")]:
            path.write_text(text.replace(old, new), encoding="utf8")
            with self.assertRaises(ValueError):
                queue(path)

    def test_missing_or_stale_proof(self):
        self.assertEqual(len(evidence(None, None, self.build)), len(RECEIPTS))
        self.assertEqual(self.verify(self.bundle), [])
        self.assertTrue(evidence(self.file, "wrong", self.build))
        self.assertTrue(self.verify(self.bundle, "stale-build"))
        (self.file.parent / "P10a-prefix").write_bytes(b"bad data")
        self.assertIn("P10a/prefix", self.verify(self.bundle))

    def test_valid_hash_does_not_rescue_failed_measurements(self):
        for stage, field, value in [
            ("P10a", "min_foundation", .999), ("P10a", "min_filing_status", .94),
            ("P10a", "min_foundation", True), ("P10a", "min_filing_status", float("nan")),
            ("P11b", "full_policy", False), ("P11b", "independent", False),
            ("P11b", "false_seasons", 5), ("P11b", "unresolved", 1),
            ("P11b", "power_lower", .799), ("P11b", "worlds", 999),
            ("P11b", "osap", dict(evaluated=113, hits=0)),
            ("P11b", "random", dict(evaluated=1000, hits=10)),
            ("P12", "release", "old"), ("P06b", "status", "PENDING"),
        ]:
            with self.subTest(field=field):
                bundle = deepcopy(self.bundle)
                bundle[stage][field] = value
                self.assertTrue(self.verify(bundle))

    def test_queue_doc_tracks_manifest(self):
        doc = (ROOT / "docs/opus-task-queue.md").read_text(encoding="utf8")
        rows = queue(ROOT / QUEUE)
        self.assertEqual([line for line in doc.splitlines() if line.startswith("| A0")],
                         ["| " + " | ".join(row.values()) + " |" for row in rows])
