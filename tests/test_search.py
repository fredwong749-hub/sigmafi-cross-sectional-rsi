"""P08a synthetic schedule, P07 trial binding, and resume across both arms."""
from collections import Counter
import json
import sqlite3

import pytest

from mining import search
from mining.dsl import compile_expression
from mining.journal import Journal
from mining.ledger import Rejected


def events(path, kind):
    db = sqlite3.connect(path)
    try:
        return [json.loads(s) for s, in db.execute(
            "SELECT payload FROM events WHERE kind=? ORDER BY id", (kind,))]
    finally:
        db.close()


def test_two_paid_rounds_resume_and_no_validation_feedback(tmp_path, monkeypatch):
    path = tmp_path/"season"
    calls = []
    original = search._run

    def observe(*args, **kw):
        calls.append(args[1].arm)
        return original(*args, **kw)

    def validate(*args):
        assert len(events(path, "lc_seal")) == 2
        assert len(events(path, "search_close")) == 4
        assert len(events(path, "lc_attempt")) == 1
        return False

    monkeypatch.setattr(search, "_run", observe)
    monkeypatch.setattr(search, "_validation", validate)
    paused = search.run(path, pause_after=1)
    assert paused == dict(status="PAUSED", charged=20, authorizes_mining=False)
    assert not events(path, "lc_attempt")
    with pytest.raises(Rejected):
        search.run(path, seed=9)
    with pytest.raises(Rejected):
        search.run(path, control_rounds=3)
    result = search.run(path)
    assert Counter(calls) == {"main": 40, "control": 24}
    assert result["charged"] == result["bonferroni"]["charged"] == 65
    assert not result["authorizes_mining"]
    a, b = result["arms"]["main"], result["arms"]["control"]
    assert a["D"] == 40 and b["D"] == 24
    assert a["validation_label"] is False and b["validation_label"] is None
    assert a["H"] is a["S"] is b["H"] is b["S"] is None
    assert b["rounds"][0]["control"]["hurdle"] > 0
    assert all("EARLY_STOP" not in r["decisions"] for r in b["rounds"])
    assert a["largest_rank_group"] > 1 and a["distinct_rank_paths"] < a["measured_unique"]
    for arm in (a, b):
        assert sum(sum(r["decisions"].values()) for r in arm["rounds"]) == arm["D"]
        assert sum(r["measured"] for r in arm["rounds"]) == arm["measured_unique"]

    admitted = events(path, "admit")
    assert len(admitted) == 64 and sum(x["charge_units"] for x in admitted) == 64
    by_id = {x["data"]["trial_id"]: x for x in admitted}
    for event in admitted:
        row = event["data"]
        assert row["schedule_ref"]
        if row["generation"] == 2:
            parent, = row["parent_trial_ids"]
            assert by_id[parent]["arm"] == event["arm"]
            assert by_id[parent]["data"]["generation"] == 1
            assert row["parent_ids"] == [by_id[parent]["data"]["ast_hash"]]
            assert row["mutation_type"] == "mutation"
    for event in events(path, "search_plan"):
        plan = event["data"]
        if event["arm"] == "main":
            assert Counter(x["island"] for x in plan["slots"].values()) == plan["allocation"]["quota"]
        else:
            assert plan["allocation"]["quota"] == {"control": len(plan["slots"])}
    assert len(events(path, "lc_charge")) == 1
    monkeypatch.setattr(search, "_validation", lambda *_: pytest.fail("second validation read"))
    monkeypatch.setattr(search, "_run", lambda *_a, **_kw: pytest.fail("second training read"))
    assert search.run(path) == result
    assert len(events(path, "admit")) == 64 and len(events(path, "search_close")) == 4


def test_crash_after_charge_is_not_a_free_replay(tmp_path, monkeypatch):
    path = tmp_path/"interrupted"

    def crash(*args, **kwargs):
        raise KeyboardInterrupt()

    monkeypatch.setattr(search, "_run", crash)
    with pytest.raises(KeyboardInterrupt):
        search.run(path)
    with pytest.raises(Rejected, match="uncertain training"):
        search.run(path)
    assert len(events(path, "admit")) == 1 and not events(path, "result")
    assert not events(path, "lc_rank")


def test_only_scheduled_slots_may_spend(tmp_path, monkeypatch):
    real = Journal.admit

    def changed(self, trial, plan, hypothesis, **kw):
        return real(self, trial, plan, dict(hypothesis, mechanism="edited after scheduling"), **kw)

    monkeypatch.setattr(Journal, "admit", changed)
    path = tmp_path/"tamper"
    with pytest.raises(Rejected, match="unscheduled"):
        search.run(path)
    assert len(events(path, "search_plan")) == 1 and not events(path, "admit")
    original = search._Path.schedule
    def alter(self, g):
        plan, jobs = original(self, g)
        plan["allocation"]["moved"] += 1
        return plan, jobs
    monkeypatch.setattr(search._Path, "schedule", alter)
    with pytest.raises(Rejected, match="diverged"):
        search.run(path)


@pytest.mark.parametrize("opts", [dict(main_rounds=29), dict(control_rounds=32),
                                  dict(seed=True), dict(main_rounds=0), dict(pause_after=4)])
def test_no_overrides(tmp_path, opts):
    with pytest.raises(Rejected):
        search.run(tmp_path/"x", **opts)
    assert not (tmp_path/"x").exists()


def test_synthetic_mutations_carry_dsl_proof():
    for key in search.SEEDS.values():
        root = compile_expression(search.example_hypothesis("main", key)["expression"])
        for k, p in search._mutations(root).items():
            assert p.operation == "mutation" and p.parents == (root,)
            assert k == p.identity != root.identity and p.island == root.island


def test_exact_rank_diagnostic_includes_ties_and_missingness():
    sig = search._signature
    assert sig([dict(a=0, b=2, c=2)]) == sig([dict(c=4, a=-1, b=4)])
    assert sig([dict(a=0, b=2, c=2)]) != sig([dict(c=4, a=-1, b=3)])
    assert sig([dict(a=0, b=2, c=None)]) != sig([dict(a=0, b=2)])
    with pytest.raises(Rejected):
        search._rho([], [])


@pytest.mark.parametrize("mode", ["drop", "island", "order", "control"])
def test_refuse_incomplete_schedule_before_first_read(mode):
    f = search.Fixture("planted")
    policy = dict(search._protocol("search", f, ()), seed=4, scale=.1)
    arm = "control" if mode == "control" else "main"
    plan, jobs = search._Path(arm, policy).schedule(1)
    search._check_plan(arm, 1, plan, jobs)
    if mode in ("drop", "control"):
        jobs.popitem()
    elif mode == "order":
        jobs = dict(reversed(list(jobs.items())))
    else:
        plan["slots"]["g01-s01"]["island"] = "momentum"
    with pytest.raises(Rejected):
        search._check_plan(arm, 1, plan, jobs)


def test_canonical_order_does_not_change_mutation_menu():
    a = compile_expression("add(rank(assets),rank(profit))")
    b = compile_expression("add(rank(profit),rank(assets))")
    assert a.identity == b.identity
    assert search._mutations(a) == search._mutations(b)
    root = compile_expression("rank(ocf)", arm="control")
    assert {p.island for p in search._mutations(root).values()} == set(search.ISLANDS)
