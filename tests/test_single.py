from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import timedelta
import sqlite3

import pytest

from mining.dsl import compile_expression, evaluate
from mining.fixtures import Fixture, V06, hypothesis
from mining.inventory import config, seeds, ROOT
from mining.journal import Journal, budget_identity
from mining.ledger import Ledger, Trial, Rejected
from mining.execution import batches
from mining.single import CAPITAL, run_candidate, version
from mining.snapshots import Snapshot


def run(path, case="panel", request="r", arm="main", **changes):
    return run_candidate(path, Fixture(case), request=request, arm=arm,
                         proposal={**hypothesis(arm), **changes})


def journal(path, case="panel"):
    return Journal(path, version(Fixture(case)), {"fixture": 1_000_000})


def test_P00_pins_and_P01b_definition_only(tmp_path):
    assert len(config()) == 18
    catalog = seeds()
    assert len(catalog) == 24
    assert sum(x["status"] == "proxy_only" for x in catalog) == 11
    assert next(x for x in catalog if x["id"] == "Accruals")["sign"] == "-1"
    p = tmp_path/"evaluator.yaml"
    for text in ("", "rebalance: daily\n", "multiple_testing: {}\n"):
        p.write_text((ROOT/"configs/evaluator.yaml").read_text()+text)
        if not text:
            assert config(p) == config()
        else:
            with pytest.raises(ValueError):
                config(p)


def test_V06_unseen_restatement_and_late_dividend(tmp_path):
    pending = run(tmp_path/"a", "v06")
    p = pending["panels"][0]
    names = ("甲", "乙", "丙", "丁")
    assert [p["lock"]["factor"]["raw"][s] for s in names] == [.06, .02, -.01, .03]
    assert [p["lock"]["oriented"][s] for s in names] == [.875, .375, .125, .625]
    assert (p["fills"]["丙"]["reason"], p["fills"]["丙"]["gap"]) == ("NO_LOCATE", 100)
    assert p["labels"]["甲"]["control"] == pytest.approx(.025)
    assert pending["state"] == "PENDING" and pending["end_nav"] is None
    assert p["labels"]["甲"]["gross"] is None
    assert pending["validation_label"] is None and not pending["authorizes_mining"]
    assert journal(tmp_path/"a", "v06").audit()["charged"] == 1
    # Same economic observations, next lawful cutoff. No old signal rewrite.
    f = Fixture("v06")
    b = batches(f.schedule)[0]
    future = b.decision + timedelta(days=7)
    src = f.features(b, "main")
    from mining.fixtures import clock
    from mining.snapshots import Datum
    from mining.market import Mode
    next_index = b.entry+4
    rows = []
    for field in src.fields:
        for sid, row in src.read(field, b.entry-1, b.decision).items():
            rows.append(replace(row, observation=next_index))
    rows.append(Datum("甲", "ocf", next_index, 4, clock(b.decision+timedelta(seconds=1)),
                      "late", "2025Q1", 1))
    new = Snapshot(f.release, names, rows, future, Mode.HISTORY, src.fields)
    out = evaluate(compile_expression(V06), sids=names, reader=new.reader,
                   decision_at=future, ceiling=future, pool_at=b.decision,
                   sessions=tuple(s.end for s in f.schedule.sessions[:next_index+1]))
    assert [out.scores[s] for s in names] == [.125, .625, .375, .875]
    new_report = run(tmp_path/"b", "settled")
    label = new_report["panels"][0]["labels"]["甲"]
    assert label["known_at"] > label["horizon_end"]
    assert label["gross"] == pytest.approx(.045)
    assert new_report["state"] == "FILL_GAP"
    assert run(tmp_path/"a", "v06") == pending


def test_EA03_positive_control_does_not_skip_costs(tmp_path):
    report = run(tmp_path/"t", "expensive")
    assert all(report["diagnostics"]["research"]["5"]["diagnostic"].values())
    assert report["cost_reason"] == "COST_EATEN"
    assert report["cost_share"] > 1 and report["end_nav"] < CAPITAL
    assert not report["cost_pass"] and not report["authorizes_mining"]
    for kwargs in ({"arm": ""}, {"generation": 0}):
        with pytest.raises(Rejected):
            run_candidate(tmp_path/"b", Fixture("panel"), request="x",
                          proposal=hypothesis("main"), **{"arm":"main", **kwargs})
    with pytest.raises(Rejected):
        replace(version(Fixture("panel")), grammar_version="")
    with pytest.raises(Rejected):
        Journal(tmp_path/"b", version(Fixture("panel")), {})


def test_panel_pnl_closes_and_main_control_same(tmp_path):
    path = tmp_path/"j"
    main = run(path)
    control = run(path, arm="control")
    assert main["diagnostics"] == control["diagnostics"]
    assert main["weeks"] == control["weeks"]
    assert main["state"] == "DIAGNOSTIC" and main["promotion"] == "INSUFFICIENT_EVIDENCE"
    assert len(main["weeks"]) == 7
    assert main["diagnostics"]["expanded"] is None
    assert set(main["diagnostics"]["core"]) == {"1", "5", "10", "21", "63"}
    assert main["diagnostics"]["research"]["5"]["n"] == 7
    assert not main["weeks"][-1]["next_positions"]
    assert main["liquidation"]["settlement"]["trading"] > 0
    nav = CAPITAL
    for p, w in zip(main["panels"], main["weeks"]):
        assert p["exit"]-p["entry"] == 5
        assert p["sample"]["tradable"]["members"] == 25
        assert p["sample"]["research"]["members"] == 26
        assert w["borrow"] > 0 and w["financing"] > 0
        assert nav*(1+w["net_return"]) == pytest.approx(w["end_nav"])
        nav += w["gross_pnl"]-w["costs"]
    assert nav == pytest.approx(main["end_nav"])
    for left, right in zip(main["panels"], main["panels"][1:]):
        for s, n in left["settlement"]["next_positions"].items():
            assert right["fills"][s]["old"] == n
    db = journal(path)
    assert db.audit()["charged"] == 2
    assert db.proposer_view("main") == ({"request": "r", "event": "admit"},)


def test_EV15_no_repeat_read_no_refund_no_result_rewrite(tmp_path, monkeypatch):
    path = tmp_path/"j"
    data = Fixture("panel")
    trial = Trial("r", "main", "train", 1, compile_expression(V06).identity)
    original = run(path)
    db = journal(path)
    with monkeypatch.context() as m:
        def fail(*a):
            raise AssertionError("retried request read outcomes")
        m.setattr(Fixture, "windows", fail)
        assert run(path) == original
        with pytest.raises(Rejected, match="changed"):
            run(path, expected_sign=-1)
    db.correct(trial, "more precise explanation")
    assert run(path, request="rerun")["trial_id"] != original["trial_id"]
    assert db.audit()["charged"] == 2
    records = db.records()
    result = next(x for x in records if x["event_type"] == "result")
    assert next(x["correction_of"] for x in records if x["event_type"] == "correction") == result["event_id"]
    assert db.replay(trial)["end_nav"] == original["end_nav"]
    with sqlite3.connect(path) as sql:
        for table in ("events", "trials", "seasons", "policy"):
            with pytest.raises(sqlite3.IntegrityError):
                sql.execute(f"DELETE FROM {table}")
    with pytest.raises(Rejected):
        Journal(path, replace(version(data), book_version="new"), {"fixture": 1_000_000})


def test_EV12_exhaust_autonomous_allocations_no_holdout(tmp_path):
    db = Ledger(tmp_path/"j", "EV12")
    for arm, generations, per, validates in (("main", 28, 20, 28), ("control", 31, 12, 27)):
        for gen in range(1,generations+1):
            group = [Trial(f"t{gen}-{i}", arm, "train", gen, f"x{gen}-{i}") for i in range(per)]
            if gen <= validates:
                group.append(replace(group[0], stage="validation", request=f"v{gen}"))
            db.reserve(group)
    db.reserve([Trial(f"r{i}", "main", "recheck", 1, "a") for i in range(8)])
    assert db.audit()["charged"] == 995 and budget_identity() == 1000
    for stage in ("train", "validation", "recheck", "holdout"):
        with pytest.raises(Rejected):
            db.reserve([Trial("overflow", "main", stage, 1, "x1-0")])
    assert db.audit()["charged"] == 995


def test_concurrent_dollar_cutoff_independent_of_trials(tmp_path):
    db = Journal(tmp_path/"j", version(Fixture("panel")), {"a": 100, "b": 100})
    plan = compile_expression(V06)
    t = Trial("one", "main", "train", 1, plan.identity)
    def admit(r, n):
        return db.admit(replace(t, request=r), plan, hypothesis("main"), account="a", micros=n)
    admit("first", 80)
    with pytest.raises(Rejected):
        admit("too much", 21)
    with ThreadPoolExecutor(2) as pool:
        futures = [pool.submit(admit, rid, 20) for rid in ("left","right")]
    assert sum(f.exception() is None for f in futures) == 1
    assert db.audit()["stopped"] and db.audit()["charged"] == 2
    assert [r["data"]["percent"] for r in db.records() if "percent" in r["data"]] == [50,80,100]
    with pytest.raises(Rejected, match="halted"):
        db.admit(replace(t, arm="control"), compile_expression(V06,"control"),
                 hypothesis("control"), account="b", micros=0)


def test_prescreen_has_no_outcome_access_and_failure_is_charged(tmp_path, monkeypatch):
    path = tmp_path/"j"
    def fail(*args):
        raise RuntimeError("no tape")
    monkeypatch.setattr(Fixture, "windows", fail)
    for fields in ({"expression":"future_return"}, {"mechanism":""}, {"failure_refs":[]},
                   {"expression":"text_score"}, {"failure_refs":hypothesis("control")["failure_refs"]}):
        assert run(path, **fields)["state"] == "PRESCREEN"
    db = journal(path)
    assert db.audit()["charged"] == 0
    with pytest.raises(RuntimeError):
        run(path, request="failure")
    assert run(path, request="failure")["state"] == "ENGINE_ERROR"
    assert db.audit()["charged"] == 1


def test_no_outcomes_until_all_targets_frozen(tmp_path, monkeypatch):
    order = []
    orig = Snapshot.read
    def watch(self, *args, **kw):
        order.append((self.purpose, args[0]))
        return orig(self, *args, **kw)
    monkeypatch.setattr(Snapshot, "read", watch)
    run(tmp_path/"j")
    first_price = order.index(("execution", "vwap"))
    assert order[:first_price].count(("execution","price")) == 7
    assert ("outcome","dividend") not in order[:first_price]
    assert order[first_price:].count(("execution", "price")) == 1  # final flatten


def test_label_flip_keeps_frozen_signal_and_targets(tmp_path, monkeypatch):
    first = run(tmp_path/"j")
    old = Fixture.distributions
    def changed(self, batch, arm):
        source = old(self, batch, arm)
        vals = [replace(row, value=100. if row.sid=="SID00" else 0.)
                for h in (1,5,10,21,63)
                for row in source.read("dividend", batch.entry+h, self.boundary).values()]
        return Snapshot(self.release, self.members, vals, self.boundary, source.mode, source.fields,
                        arm=arm, purpose="outcome", locked_at=batch.decision)
    monkeypatch.setattr(Fixture, "distributions", changed)
    second = run(tmp_path/"k")
    assert [p["lock_hash"] for p in first["panels"]] == [p["lock_hash"] for p in second["panels"]]
    assert first["diagnostics"] != second["diagnostics"]
    assert not first["authorizes_mining"]


@pytest.mark.parametrize("name", [f"{f}{i:02}" for f in "VME" for i in range(1,9)])
def test_24_examples_reach_individual_settlement(tmp_path, name):
    from mining.fixtures import example_hypothesis, examples
    example = examples()[name]
    source = (ROOT/"docs/dsl-spec-final.md").read_text(encoding="utf8")
    assert "| " + name + " | " + chr(96) + example["expression"] + chr(96) in source
    report = run_candidate(tmp_path/"db", Fixture("panel"), arm="main",
                           request=name, proposal=example_hypothesis("main", name))
    assert report["state"] == "DIAGNOSTIC", report.get("reason")
    assert len(report["weeks"]) == 7 and report["liquidation"]["settlement"]["end_nav"] > 0
    assert report["diagnostics"]["research"]["5"]["n"] == 7
    assert not report["authorizes_mining"]
