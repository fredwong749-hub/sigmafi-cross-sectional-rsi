"""EA02, E04, EV05/10. Equality and missing evidence are distinct cases."""
from dataclasses import replace
from math import inf, nextafter

import pytest

from mining.gates import Evidence, PENALTIES, archive, bonferroni, book_gate, judge


BASE = Evidence(mean_ic=.018, icir=.20, t_nw=3.5, sharpe=.6, sharpe_unit="weekly",
                turnover=nextafter(.50, 0), turnover_basis="target", gross=1.,
                costs=nextafter(.5, 0), dsr=.95, pbo=nextafter(.35, 0),
                family_verified=True, matrix_verified=True, data_ok=True,
                borrow_ok=True, execution_ok=True, no_hard_failure=True,
                promoted=True, holdout_pass=True, post_cutoff=True,
                cost_review=True, paper_months=3)


@pytest.mark.parametrize("missing", ["dsr", "pbo", "family_verified", "matrix_verified",
                                     "borrow_ok", "execution_ok", "data_ok"])
def test_EA02_absent_is_not_a_pass(missing):
    assert judge(BASE, "train")["status"] == "PASS"
    out = judge(replace(BASE, **{missing: None}), "train")
    assert out["status"] == out["rows"][missing]["status"] == "INCOMPLETE"
    assert not out["authorizes_mining"]


@pytest.mark.parametrize("change", [dict(turnover=.50), dict(costs=.50), dict(gross=0.),
                                    dict(pbo=.35), dict(dsr=nextafter(.95, 0)),
                                    dict(icir=nextafter(.2, 0)), dict(borrow_ok=False),
                                    dict(mean_ic=-.018), dict(sharpe=nextafter(.6, 0)),
                                    dict(t_nw=nextafter(3.5, 0))])
def test_strict_gates(change):
    assert judge(replace(BASE, **change), "train")["status"] == "REJECT"


def test_consensus_and_deferred():
    assert judge(replace(BASE, pbo=.5), "train")["rows"]["batch_veto"]["status"] == "PASS"
    assert judge(replace(BASE, pbo=nextafter(.5, 1)), "train")["rows"]["batch_veto"]["status"] == "REJECT"
    for field in ("sharpe_unit", "turnover_basis"):
        assert judge(replace(BASE, **{field: None}), "train")["status"] == "UNRESOLVED"
    x = replace(BASE, dsr=None, pbo=None, matrix_verified=False, family_verified=False)
    assert judge(x, "round")["status"] == "ELIGIBLE"
    assert judge(x, "train")["status"] == "INCOMPLETE"
    with pytest.raises(ValueError):
        replace(BASE, icir=inf)
    with pytest.raises(ValueError):
        judge(replace(BASE, borrow_ok=1), "train")


@pytest.mark.parametrize("t,d,expected,status", [
    (4.01, .96, (True, False, False), "UNRESOLVED"),
    (3.99, .99, (True, True, False), "UNRESOLVED"),
    (4., .99, (True, True, True), "PASS"),
    (3.99, .98, (False, False, False), "REJECT"),
])
def test_E04_offline_only(t, d, expected, status):
    x = replace(BASE, t_nw=t, dsr=d, pbo=.19)
    out = judge(x, "live")
    assert out["branches"] == dict(zip(("original_or", "mandatory_dsr", "joint"), expected))
    assert out["status"] == status and out["authorizes_trading"] is False
    assert judge(replace(x, pbo=.20), "live")["status"] == "REJECT"
    assert judge(replace(x, t_nw=None), "live")["status"] == "INCOMPLETE"


def test_signed_before_absolute_and_full_book():
    def check(**items):
        return book_gate(("a", "b"), items, min_weeks=2)
    assert check(a=[-1, 1], b=[-.7, -.7])["status"] == "PASS"
    assert check(a=[-1, 1], b=[-.7, -.7])["maximum"] == .70
    assert check(a=[-1, 1], b=[-.8, -.7])["status"] == "REJECT"
    assert check(a=[-1, 1])["status"] == "INCOMPLETE"
    assert check(a=[-1, 1], b=[.1])["status"] == "INCOMPLETE"
    assert check(a=[-1, 1], b=[None, .1])["status"] == "INCOMPLETE"


def test_strict_improvement_no_free_empty_cell():
    args = dict(arm="main", island="value", turnover=.50, correlation=.70,
                lcb=.625, penalties=dict.fromkeys(PENALTIES, .0625), epsilon=.0625,
                incumbent=.25, hard_clear=True)
    def run(**kw):
        return archive(**(args | kw))
    assert run()["cell"] == ["value", 1, 1]
    assert run()["fitness"] == .3125 and not run()["entered"]
    assert run(lcb=nextafter(.625, 1))["entered"]
    assert run(lcb=1., hard_clear=False)["status"] == "REJECT"
    assert run(incumbent=None)["status"] == "INCOMPLETE"
    assert run(incumbent=None, empty_floor=0)["entered"]
    assert run(lcb=None)["status"] == run(penalties=None)["status"] == "INCOMPLETE"
    assert run(correlation=.85, turnover=.501)["cell"] == ["value", 2, 2]
    assert run(correlation=nextafter(.85, 1), lcb=1.)["status"] == "REJECT"
    control = run(arm="control", lcb=1.)
    assert control["beats_control"] and not control["entered"] and control["cell"] is None


def test_bonferroni_disclosure():
    assert bonferroni(1)["z"] == pytest.approx(1.95996398454)
    assert bonferroni(2)["z"] > bonferroni(1)["z"]
    assert bonferroni(1)["disclosure_only"]
    with pytest.raises(ValueError):
        bonferroni(0)
