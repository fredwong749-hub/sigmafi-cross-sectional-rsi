"""Synthetic P07. No live labels or operational market interfaces."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from threading import Event

import pytest

from mining.dsl import compile_expression
from mining.fixtures import V06, Fixture, hypothesis
from mining.ledger import Rejected, Trial
from mining.lifecycle import Lifecycle
from mining.journal import Journal
from mining.single import version


def make(path, limit=1000):
    return Journal(path, version(Fixture("panel")), {"fixture": limit})


def train(db, request="a", *, generation=1, arm="main", expression=V06, state="DIAGNOSTIC"):
    plan = compile_expression(expression, arm=arm)
    trial = Trial(request, arm, "train", generation, plan.identity)
    h = dict(hypothesis(arm), expression=expression)
    ticket = db.admit(trial, plan, h, account="fixture", micros=1)
    if state and ticket.fresh:
        db.finish(trial, ticket, {"state": state})
    return trial


def accept(life, t, score=.5):
    return life.record(t, state="ELIGIBLE", entered=t.arm == "main", fitness=score,
                       evidence={"train": "fixture"})


def settle(life, t, outcome="PASS", corr=True, supplement=None):
    return life.settle(t, training=outcome, correlation_ok=corr,
                       evidence={"batch": "season"}, supplement=supplement)


def test_EV16_no_substitute_when_prescheduled_candidate_loses(tmp_path):
    db = make(tmp_path/"j")
    life = Lifecycle(db, "main", (1,))
    a, b = train(db), train(db, "b")
    accept(life, b, 1.)
    accept(life, a, 2.)
    rank = life.rank(1)
    assert rank["ordered"] == ["a","b"] and rank["selected"] == "a"
    with pytest.raises(Rejected):
        life.validate(a, lambda: pytest.fail("before seal"))
    life.seal()
    assert life.validate(a, lambda: True)
    failed = life.settle(a, training="REJECT", correlation_ok=True, evidence={"dsr": .94})
    assert failed["promoted"] is False and failed["validation_label"] is True
    unsent = settle(life, b)
    assert unsent["state"] == "UNSENT" and unsent["validation_label"] is None
    assert (life.summary()["S"], life.summary()["H"]) == (1, 0)
    assert life.rank(1) == rank and db.audit()["charged"] == 3
    with pytest.raises(Rejected):
        life.validate(b, lambda: pytest.fail("replacement"))
    with pytest.raises(Rejected):
        settle(life, a, supplement="overwrite")
    db.correct(a, "annotation only")
    assert life.status(a) == failed
    assert db.proposer_view("main") == ({"request":"a", "event":"admit"},
                                        {"request":"b", "event":"admit"})


def test_all_paid_roots_required_and_round_lock_persists(tmp_path):
    path = tmp_path/"j"
    db = make(path)
    life = Lifecycle(db,"main",(1,))
    a, b = train(db), train(db,"b")
    accept(life, a)
    with pytest.raises(Rejected, match="missing candidate"):
        life.rank(1)
    with pytest.raises(Rejected):
        life.seal()
    assert db.audit()["charged"] == 2
    accept(life, b)
    # Equal scores and hashes resolve by admission, never result order.
    with ThreadPoolExecutor(max_workers=2) as pool:
        ranked = list(pool.map(lambda _: Lifecycle(make(path), "main", (1,)).rank(1), range(2)))
    assert ranked[0] == ranked[1] and ranked[0]["selected"] == "a"
    assert db.audit()["charged"] == 3
    for action in (lambda: train(db, "late"),
                   lambda: accept(life, b, 2.),
                   lambda: Lifecycle(make(path), "main", (2,)),
                   lambda: Lifecycle(make(path), "main", (1,), validation_micros=5)):
        with pytest.raises(Rejected):
            action()
    life.seal()
    with pytest.raises(Rejected):
        train(db, "later", generation=2)
    assert train(db) == a  # exact training retry
    assert life.rank(1) == ranked[0]


def test_no_eligibility_without_complete_paid_receipt(tmp_path):
    db = make(tmp_path/"j")
    life = Lifecycle(db,"main",())
    a = train(db,state=None)
    assert life.status(a)["state"] == "IN_FLIGHT"
    for t in (a, replace(a, arm="control"), replace(a, request="fake"),
              replace(a, identity="fake"), replace(a, stage="validation")):
        with pytest.raises(Rejected):
            accept(life, t)
    for n, s in enumerate(("PENDING","ENGINE_ERROR","FILL_GAP","BLOCKED")):
        with pytest.raises(Rejected):
            accept(life, train(db,str(n),state=s))


def test_ev16_single_view_across_concurrent_requests_and_resumption(tmp_path):
    path = tmp_path/"j"
    db = make(path)
    life = Lifecycle(db,"main",(1,))
    a = train(db)
    accept(life,a)
    life.rank(1)
    life.seal()
    entered, release = Event(), Event()
    def reader():
        entered.set()
        assert release.wait(10)
        return False
    with ThreadPoolExecutor(max_workers=1) as pool:
        future = pool.submit(life.validate,a,reader)
        assert entered.wait(10)
        try:
            with pytest.raises(Rejected, match="exposure"):
                Lifecycle(make(path),"main",(1,)).validate(a,lambda:pytest.fail("double read"))
        finally:
            release.set()
        assert future.result() is False
    recovered = Lifecycle(make(path),"main",(1,))
    assert recovered.validate(a, lambda: pytest.fail("read on retry")) is False
    assert settle(recovered,a)["state"] == "VALIDATION_FAILED"
    assert db.audit()["charged"] == 2


@pytest.mark.parametrize("failure", ["error","non_boolean"])
def test_interrupted_access_never_reopens(tmp_path,failure):
    db = make(tmp_path/"j")
    life = Lifecycle(db,"main",(1,))
    a = train(db)
    accept(life,a)
    life.rank(1)
    life.seal()
    def reader():
        if failure == "error":
            raise RuntimeError("reader failed")
        return 0
    with pytest.raises((Rejected,RuntimeError)):
        life.validate(a,reader)
    with pytest.raises(Rejected):
        life.validate(a,lambda:pytest.fail("duplicate read"))
    with pytest.raises(Rejected):
        settle(life,a)
    assert db.audit()["charged"] == 2 and life.summary()["H"] is None


def test_missing_pbo_allows_append_only_supplement_without_reselection(tmp_path):
    db = make(tmp_path/"j")
    life = Lifecycle(db,"main",(1,))
    a = train(db)
    accept(life,a)
    assert life.rank(1)["selected"] == "a"
    life.seal()
    life.validate(a,lambda:True)
    assert settle(life,a,"INCOMPLETE")["promoted"] is None
    assert life.summary()["S"] is life.summary()["H"] is None
    with pytest.raises(Rejected):
        settle(life,a)
    final = settle(life,a,supplement="PBO1")
    assert final["promoted"] and life.summary()["S"] == life.summary()["H"] == 1
    assert settle(life,a,supplement="PBO1") == final
    assert [r["data"]["training"] for r in db.records()
            if r["event_type"] in ("lc_settle","lc_supplement")] == ["INCOMPLETE", "PASS"]
    assert db.audit()["charged"] == 2
    with pytest.raises(Rejected):
        settle(life,a,supplement="PBO2")


def test_round_omission_hard_failure_and_deterministic_ties(tmp_path):
    db = make(tmp_path/"j")
    life = Lifecycle(db,"main",())
    a = train(db)
    b = train(db,"b",expression="rank(ocf)")
    accept(life,b)
    accept(life,a)
    for s in ("REJECT","EARLY_STOP","UNTRADEABLE","INCOMPLETE","ENGINE_ERROR","UNRESOLVED"):
        t = train(db,s)
        life.record(t,state=s,evidence={"reason":s})
    rank = life.rank(1)
    assert rank["ordered"] == [x.request for x in sorted([a,b],key=lambda t:t.identity)]
    assert rank["validation_trial_id"] is rank["selected"] is None
    life.seal()
    assert settle(life,a)["state"] == "UNSENT"
    for s in ("REJECT","EARLY_STOP","UNTRADEABLE","INCOMPLETE","ENGINE_ERROR","UNRESOLVED"):
        with pytest.raises(Rejected):
            settle(life,replace(a,request=s))
    assert life.summary()["S"] is None
    assert db.audit()["charged"] == 8


def test_account_shared_between_validation_and_future_admissions(tmp_path):
    db = make(tmp_path/"j",limit=10)
    life = Lifecycle(db,"main",(1,),validation_micros=8)
    a = train(db)
    accept(life,a)
    life.rank(1)
    b = train(db,"b",arm="control")
    assert b.arm == "control" and db.audit()["stopped"]
    with pytest.raises(Rejected):
        life.seal()
    with pytest.raises(Rejected):
        life.status(b)
    assert db.audit()["charged"] == 3
    alerts = [r["data"]["percent"] for r in db.records() if "percent" in r["data"]]
    assert alerts == [50,80,100]


def test_atomic_refusal_and_generation_order(tmp_path):
    db = make(tmp_path/"j",limit=10)
    life = Lifecycle(db,"main",(1,2),validation_micros=9)
    a, b = train(db), train(db,"b",generation=2)
    accept(life,a)
    accept(life,b)
    with pytest.raises(Rejected,match="earlier"):
        life.rank(2)
    with pytest.raises(Rejected,match="dollar"):
        life.rank(1)
    assert db.audit()["charged"] == 2 and not db.audit()["stopped"]
    assert life.status(a)["sent"] is None


def test_changed_version_and_late_stop(tmp_path):
    db = make(tmp_path/"j")
    life = Lifecycle(db,"main",(1,))
    a = train(db)
    accept(life,a)
    life.rank(1)
    life.seal()
    with pytest.raises(Rejected):
        Journal(tmp_path/"j",version(Fixture("v06")),{"fixture":1000})
    db.report_leak(a,2)
    with pytest.raises(Rejected):
        life.validate(a, lambda:pytest.fail("halted"))
    assert db.audit()["charged"] == 4


def test_ordered_settlement_and_unknown_label(tmp_path):
    db = make(tmp_path/"j")
    life = Lifecycle(db,"main",(1,2))
    a, b = train(db), train(db,"b",generation=2)
    for t in (a,b):
        accept(life,t)
        life.rank(t.generation)
    life.seal()
    assert life.validate(a,lambda:True)
    assert life.validate(b,lambda:None) is None
    with pytest.raises(Rejected,match="earlier"):
        settle(life,b)
    assert settle(life,a,corr=False)["state"] == "CORRELATION_FAILED"
    assert settle(life,b)["state"] == "INCOMPLETE"
    assert life.summary()["H"] is None


def test_forbid_invalid_schedules_and_missing_tickets(tmp_path):
    db = make(tmp_path/"j")
    for schedule in (tuple(range(1,29)), (1,1), (0,), (32,), (2,1), (True,)):
        with pytest.raises(Rejected):
            Lifecycle(db,"control",schedule)
    with pytest.raises(Rejected):
        Lifecycle(db,"other",())
    lc = Lifecycle(db,"control",(1,))
    a = train(db,arm="control")
    with pytest.raises(Rejected):
        lc.record(a,state="EARLY_STOP",evidence={"feature":"cost"})
    with pytest.raises(Rejected):
        accept(lc,a, float("inf"))
    accept(lc,a)
    lc.rank(1)
    lc.seal()
    with pytest.raises(Rejected):
        settle(lc,a)

def test_arm_trace_has_no_cross_arm_or_validation_dependency(tmp_path):
    def trace(name, foreign, label):
        db = make(tmp_path/name)
        life = Lifecycle(db, "main", (1,))
        if foreign:
            train(db, "other", arm="control")
        a = train(db)
        accept(life, a)
        life.rank(1)
        frozen = life.seal()
        life.validate(a, lambda: label)
        settle(life, a)
        assert life.seal() == frozen
        return frozen, life.summary()
    baseline, status = trace("a", False, True)
    extra, reversed_status = trace("b", True, False)
    assert baseline == extra
    assert (status["H"], reversed_status["H"]) == (1, 0)


def test_late_discovered_exposure_blocks_aggregates(tmp_path):
    db = make(tmp_path/"j")
    life = Lifecycle(db, "main", (1,))
    a = train(db)
    accept(life, a)
    life.rank(1)
    life.seal()
    life.validate(a, lambda: True)
    settle(life, a)
    assert life.summary()["H"] == 1
    db.report_leak(replace(a, request="unexpected"), 4)
    assert life.summary()["S"] is life.summary()["H"] is None
    assert life.status(a)["state"] == "PROMOTED"  # preserve the old audit trail

def test_cannot_allocate_validation_after_observing_training(tmp_path):
    db = make(tmp_path/"j")
    train(db)
    with pytest.raises(Rejected, match="before first training charge"):
        Lifecycle(db, "main", (1,))
    # Independent control arm has not started.
    assert not Lifecycle(db, "control", (1,)).summary()["sealed"]
