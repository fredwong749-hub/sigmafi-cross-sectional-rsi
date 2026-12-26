"""Synthetic control branch only. No PBO, validation or promotion credentials."""
from dataclasses import asdict, replace
from itertools import combinations
import json
from math import inf, nan, nextafter

import pytest

from mining.dormant import Dormant
from mining.ledger import Rejected
from mining.search_types import Candidate


def row(name, score=.125, **kw):
    return replace(Candidate(name, name, "value", score, score, score, .2, .2, 2, True,
                             (name,)), **kw)


SEED = row("seed", .5)
BASE = Dormant("hc6", .125, SEED)


def pairs(*rows):
    return {tuple(sorted((a.identity, b.identity))): .1
            for a, b in combinations((SEED, *rows), 2)}


def test_hc6_improvement_and_ties():
    a, b = row("a", nextafter(.625, inf)), row("b", nextafter(.625, inf))
    alias = replace(a, request="z")
    rows = [a, b, alias, row("broken", 2, eligible=False), row("turn", 2, turnover=.5),
            row("corr", 2, correlation=nextafter(.7, inf))]
    data = pairs(*rows)
    state, event = BASE.step(rows, pairwise=data)
    assert event["accepted"] == "a" and not event["rollback"]
    assert state.proposer_view() == state.incumbent.identity == "a"
    assert (state, event) == BASE.step(rows[::-1], pairwise=data)
    assert all(x.identity != "a" for x in state.pool)
    assert json.dumps([event, asdict(state)], allow_nan=False)
    assert BASE.proposer_view() == "seed"
    tie = row("tie", .625)
    assert BASE.step([tie], pairwise=pairs(tie))[1]["accepted"] is None


def test_E03_rollback_only_in_original_and_no_substitution():
    a, b = row("a", 1), row("b", .9)
    inputs = dict(rows=[a, b], pairwise=pairs(a, b))
    original = Dormant("original", .125, SEED)
    rollback, event = original.step(**inputs)
    assert event["rollback"] and event["accepted"] is None
    assert rollback.proposer_view() == "seed" and rollback.stagnant == 1
    assert rollback.pool == (b,)
    kept, ok = original.step(**inputs, promotion="a")
    assert not ok["rollback"] and kept.proposer_view() == "a"
    assert BASE.step(**inputs)[0].proposer_view() == "a"
    for state, request in [(BASE, "a"), (original, "b"), (original, "off-arm")]:
        with pytest.raises(Rejected):
            state.step(**inputs, promotion=request)


def test_hidden_top_twelve_and_duplicate_identity():
    members = [row(f"id{i}", i/100) for i in range(1, 14)]
    data = pairs(*members)
    s1, _ = BASE.step(members[:12], pairwise=data)
    s2, event = s1.step(members[12:], pairwise=data)
    assert s2.pool == tuple(reversed(members[1:]))
    assert event["decisions"]["id1"] == "CAPACITY"
    assert s1.proposer_view() == s2.proposer_view() == "seed"
    assert not event["restart"] and event["trial_delta"] == 0
    s3, _ = s2.step([replace(members[-1], request="new")], pairwise=data)
    assert len({x.identity for x in s3.pool}) == len(s3.pool) == 12


def test_luckier_duplicate_cannot_replace_first_locked_score():
    first = row("a", .2)
    later = replace(first, request="b", fitness=2.)
    state, event = BASE.step([later, first], pairwise=pairs(first))
    assert event["decisions"]["b"] == "DUPLICATE" and not event["accepted"]
    next_state, event = state.step([replace(later, request="c")], pairwise=pairs(first))
    assert next_state.pool == (first,) and event["accepted"] is None


def test_dormancy_joint_thresholds_and_missing_evidence():
    a = row("a", .4, tokens=("seed", "other"))
    b = row("b", .3)
    c = row("c", .2)
    identical = row("d", tokens=("seed",))
    missing = row("e", tokens=())
    zero = row("f", lcb=0)
    rows = [a, b, c, identical, missing, zero]
    data = pairs(*rows)
    data["a", "seed"] = -.5
    data["a", "b"] = nextafter(-.5, -inf)
    del data["a", "c"]
    next_state, event = BASE.step(rows, pairwise=data)
    assert next_state.pool == (a,)
    assert event["decisions"] == dict(a="RETAIN", b="SIMILAR", c="MISSING_EVIDENCE",
                                       d="SIMILAR", e="MISSING_EVIDENCE", f="NONPOSITIVE_LCB")


def test_HC12_stall_then_restart_without_lowering_hurdle():
    a = row("a", .3)
    state, _ = BASE.step([a], pairwise=pairs(a))
    for _ in range(2, 30):
        state, e = state.step([], pairwise=pairs(a))
        assert not e["restart"] and state.proposer_view() == "seed"
    state, e = state.step([], pairwise=pairs(a))
    assert e["causes"] == ["NO_ACCEPTANCE"] and e["no_acceptances"] == 30
    assert state.proposer_view() == "a" and state.incumbent == SEED
    assert not state.pool and e["trial_delta"] == 0 and state.stagnant == 0
    b = row("b", .6)
    state, e = state.step([b], pairwise=pairs(a, b))
    assert e["accepted"] is None and state.generation == 31
    with pytest.raises(Rejected):
        state.step([], pairwise={})


def test_HC12_seed_boundary_magnitude_and_fallback():
    a = row("a", .25)
    state, e = BASE.step([a], pairwise={("a", "seed"): .85})
    assert not e["restart"]
    state, e = state.step([row("b")], pairwise={("b", "seed"): -.850001})
    assert e["causes"] == ["SEED_CORRELATION"] and e["source"] == "FROZEN_SEED"
    assert state.proposer_view() == "seed" and e["trial_delta"] == 0
    _, e = state.step([replace(SEED, request="repeat")], pairwise={})
    assert not e["restart"] and not e["accepted"]


@pytest.mark.parametrize("rho", [None, False, nan, inf, 1.01])
def test_no_silent_missing_or_invalid_seed_correlation(rho):
    with pytest.raises(Rejected):
        BASE.step([row("a")], pairwise={("a", "seed"): rho})


def test_control_refuses_inconsistent_receipts():
    with pytest.raises(Rejected):
        Dormant("legacy", 0, SEED)
    with pytest.raises(Rejected):
        Dormant("original", nan, SEED)
    with pytest.raises(Rejected):
        BASE.step([row("a"), row("a")], pairwise=pairs(row("a")))
    with pytest.raises(Rejected):
        BASE.step([row(str(i)) for i in range(13)], pairwise={})
    with pytest.raises(Rejected):
        BASE.step([{"shadow": 3.}], pairwise={})
