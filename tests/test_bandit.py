"""P08a, HC08/09, E03 and EV12. No market labels or live configuration."""
from dataclasses import replace
import json
from math import inf, sqrt

import pytest

from mining import bandit
from mining.bandit import Bandit
from mining.search_types import Candidate, ISLANDS


A = Candidate("a", "ha", "value", .02, .05, .08, .15, .1, 2, True)


def make(branch="hc6", seed=4):
    return Bandit(branch=branch, seed=seed, scale=.10)


def test_HC09_exact_round_reward_and_one_observation_per_island():
    def run(branch, **kw):
        b = make(branch)
        assert b.allocate(1)["quota"]["value"] == 6
        report = b.update(1, [(A, 0.)], **kw)
        assert report["posterior"]["momentum"] == dict(mean=0., sd=.25/sqrt(2))
        assert report["posterior"]["value"]["mean"] == report["reward"]["value"] / 2
        return report["reward"]["value"], report["details"]["value"], b.allocate(2)

    isolated, _, h = run("hc6")
    original, _, before = run("original", promoted=None)
    r, row, after = run("original", promoted=A)
    assert isolated == original == 1/12
    # Same second-round noise. Only the original promotion changes the allocation.
    assert h["quota"] == before["quota"] == dict(value=7, momentum=7, event=6)
    assert after["quota"] == dict(value=8, momentum=6, event=6)
    assert h["fixed"] == before["fixed"] == after["fixed"]
    assert r == 1/3 and row["promotion_points"] == 2
    assert row["winners"][0]["q"] == .50 and row["winners"][0]["credited_q"] == 0.


def test_original_promotion_can_lose_cell_without_erasing_training_winner():
    b = make("original")
    b.allocate(1)
    other = replace(A, request="other", identity="other")
    report = b.update(1, [(A, 0.)], promoted=other)
    assert report["reward"]["value"] == pytest.approx((2 + .50) / 6)
    assert report["details"]["value"]["promotion"] == "other"


def test_non_bernoulli_reward_is_never_clipped_or_rescaled():
    b = make("original", seed=1)
    assert b.allocate(1)["quota"]["value"] == 5
    rows = [(replace(A, identity=str(j), request=str(j), turnover=t, correlation=r,
                     eligible=t < .50 and r <= .70, lcb=.15), 0.)
            for j, (t, r) in enumerate(((.1, .1), (.2, .1), (.2, .7), (.6, .7), (.6, .8)))]
    receipt = b.update(1, rows, promoted=rows[0][0])
    assert receipt["reward"]["value"] == 6 / 5
    assert receipt["posterior"]["value"]["mean"] == 3 / 5


def test_floor_clipping_no_fill_bonus_and_completion_order():
    rows = [(A, -.08),
            (replace(A, request="b", identity="hb", turnover=.2, lcb=.3), .19),
            (replace(A, request="c", identity="hc", turnover=.6, lcb=-.12, eligible=False), 0.),
            (replace(A, request="d", identity="hd", correlation=.3, lcb=.1), .15)]
    def run(items):
        b = make()
        b.allocate(1)
        return b.update(1, items)
    out = run(rows)
    assert run(rows[::-1]) == out
    assert out["reward"]["value"] == 1.5 / 6
    assert {r["request"]: r["credited_q"] for r in out["details"]["value"]["winners"]} == {
        "a": .5, "b": 1., "c": 0., "d": 0.}


def test_EV12_fixed_shadow_and_28_round_replay():
    a, b = make(), make()
    paid = 0
    fixed = dict.fromkeys(ISLANDS, 0)
    for g in range(1, 29):
        plan = a.allocate(g)
        assert b.allocate(g) == plan
        assert len(plan["draws"]) == 8
        counts = dict.fromkeys(ISLANDS, 4)
        for draw in plan["draws"]:
            assert set(draw["samples"]) == {i for i, k in counts.items() if k < 8}
            counts[draw["selected"]] += 1
        assert counts == plan["quota"] and max(counts.values()) <= 8
        paid += sum(counts.values())
        for i in ISLANDS:
            fixed[i] += plan["fixed"][i]
        if g % 3 == 0:
            assert set(fixed.values()) == {20*g//3}
        assert plan["moved"] == sum(max(0, counts[i]-plan["fixed"][i]) for i in ISLANDS)
        assert plan["divergence"] == plan["moved"]/20
        # Neither caller edits nor the counterfactual allocation flow back.
        plan["fixed"].clear()
        plan["quota"].clear()
        a.snapshot()["total"]["value"] = inf
        assert a.update(g, []) == b.update(g, [])
    assert paid == 560 and a.snapshot() == b.snapshot()
    assert json.loads(json.dumps(a.snapshot(), allow_nan=False)) == a.snapshot()
    with pytest.raises(ValueError):
        a.allocate(29)


def test_tie_order(monkeypatch):
    monkeypatch.setattr(bandit, "_draw", lambda *_: 0.)
    plan = make().allocate(1)
    assert list(plan["quota"].values()) == [8, 8, 4]
    assert list(plan["fixed"].values()) == [7, 7, 6]
    assert plan["moved"] == 2


def test_unsealed_wrong_branch_and_replayed_feedback_are_rejected():
    b = make()
    with pytest.raises(ValueError):
        b.update(1, [])
    first = b.allocate(1)
    assert first == b.allocate(1)
    with pytest.raises(ValueError):
        b.allocate(2)
    for bad in (A, None, False):
        with pytest.raises(ValueError):
            b.update(1, [], promoted=bad)
    b.update(1, [])
    with pytest.raises(ValueError):
        b.update(1, [])
    old = make("original")
    old.allocate(1)
    with pytest.raises(ValueError):
        old.update(1, [])
    for invalid in (False, replace(A, turnover=.50), replace(A, eligible=False),
                    replace(A, correlation=.701), replace(A, fitness=.3)):
        with pytest.raises(ValueError):
            old.update(1, [(A, 0.)], promoted=invalid)
    assert old.snapshot()["rounds"] == 0


def test_inconsistent_winners_do_not_partially_update():
    b = make()
    b.allocate(1)
    old = b.snapshot()
    other = replace(A, request="b", identity="hb")
    for bad in ([(A, 0.), (other, 0.)], [(A, 0.), (replace(A, turnover=.2), 0.)],
                [(A, inf)], [(A, True)], [(replace(A, correlation=.851), 0.)]):
        with pytest.raises(ValueError):
            b.update(1, bad)
        assert old == b.snapshot()


@pytest.mark.parametrize("options", [dict(scale=0), dict(scale=inf), dict(seed=True),
                                     dict(scale=True), dict(branch="mixed")])
def test_invalid_policy(options):
    with pytest.raises(ValueError):
        Bandit(**(dict(branch="hc6", seed=0, scale=.10) | options))
