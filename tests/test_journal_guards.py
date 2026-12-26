"""P02: fail closed before execution, while replaying and after a leak."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace

import pytest

from mining.dsl import GRAMMAR, REGISTRY, compile_expression
from mining.fixtures import V06, hypothesis
from mining.journal import Journal, Ticket, Version
from mining.ledger import Rejected, Trial


PLAN = compile_expression(V06)
ROOT = Trial("first", "main", "train", 1, PLAN.identity)
VERSION = Version("season", "release", "manifest", GRAMMAR, REGISTRY, "evaluation",
                  "cost", "split", "universe", "book", "family", "gate", "bin", "budget")


def journal(path):
    return Journal(path, VERSION, {"fixture": 100})


def admit(db, trial=ROOT, plan=PLAN):
    return db.admit(trial, plan, hypothesis(trial.arm), account="fixture", micros=1)


def test_incident_halts_both_arms_even_after_restart(tmp_path):
    path = tmp_path / "season.sqlite"
    db = journal(path)
    for i in range(20):
        admit(db, replace(ROOT, request=f"candidate-{i}"))
    with ThreadPoolExecutor(max_workers=2) as workers:
        list(workers.map(lambda _: db.report_leak(ROOT, 40), range(2)))
    db = journal(path)
    audit = db.audit()
    assert audit["charged"] == 60 and audit["stopped"]
    assert audit["events"].count("stop") == 1
    assert all(x["event"] != "stop" for x in db.proposer_view("main"))
    for arm in ("main", "control"):
        with pytest.raises(Rejected, match="halted"):
            admit(db, replace(ROOT, arm=arm, generation=2), compile_expression(V06, arm))
    with pytest.raises(Rejected, match="halted"):
        db.prescreen(ROOT, "illegal")
    with pytest.raises(Rejected, match="retry"):
        db.report_leak(ROOT, 41)
    db.report_leak(replace(ROOT, request="additional"), 1)
    assert db.audit()["charged"] == 61


def test_incident_with_no_reserved_candidate(tmp_path):
    db = journal(tmp_path/"a")
    for wrong in (0, -1, True, 1.5):
        with pytest.raises(Rejected):
            db.report_leak(ROOT, wrong)
    db.report_leak(ROOT, 60)
    assert db.audit()["charged"] == 60
    with pytest.raises(Rejected, match="halted"):
        admit(db)


def test_trial_replay_and_corrections_require_the_entire_original_key(tmp_path):
    db = journal(tmp_path/"a")
    with pytest.raises(Rejected):
        db.replay(ROOT)
    ticket = admit(db)
    assert db.replay(ROOT) == {"state": "IN_FLIGHT"}
    db.finish(ROOT, ticket, {"state": "TRAIN", "detail": 123})
    for change in (dict(arm="control"), dict(stage="validation"), dict(identity="wrong"),
                   dict(direction=-1), dict(generation=2), dict(request="unknown")):
        changed = replace(ROOT, **change)
        with pytest.raises(Rejected):
            db.replay(changed)
        with pytest.raises(Rejected):
            db.correct(changed, "retarget")
    assert db.replay(ROOT)["detail"] == 123
    db.correct(ROOT, "clarification")
    assert db.records()[-1]["event_type"] == "correction"
    assert db.audit()["charged"] == 1


def test_finish_ticket_is_specific_to_the_admission_even_under_identical_policy(tmp_path):
    a, b = journal(tmp_path/"a"), journal(tmp_path/"b")
    original, foreign = admit(a), admit(b)
    retry = admit(a)
    assert retry.trial == original.trial == foreign.trial and not retry.fresh
    for bad in (foreign, Ticket(1, True), retry, replace(retry, fresh=True)):
        with pytest.raises(Rejected):
            a.finish(ROOT, bad, {"state": "BAD"})
    reopened = journal(tmp_path/"a")
    reopened.finish(ROOT, original, {"state": "DONE"})
    with pytest.raises(Rejected):
        a.finish(ROOT, original, {"state": "DOUBLE"})
    assert b.replay(ROOT)["state"] == "IN_FLIGHT"


def test_modified_plan_never_consumes_a_trial(tmp_path):
    db = journal(tmp_path/"a")
    for plan in (replace(PLAN, history=100), replace(PLAN, fields=("assets",)),
                 replace(PLAN, original="rank(forward_return)"),
                 replace(PLAN, tree=compile_expression("ocf").tree)):
        with pytest.raises(Rejected):
            admit(db, plan=plan)
    assert db.audit()["charged"] == 0
    assert not db.records()
