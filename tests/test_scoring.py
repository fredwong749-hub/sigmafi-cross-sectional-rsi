from datetime import date, timedelta
import pytest

from mining.scoring import freeze, cross_section, weekly, summarize, monotonicity
from mining.redundancy import correlation_checks

D = date(2026, 3, 6)


def _one(x, y, *, sign=1, minimum=20, excluded=None):
    scores = dict(enumerate(x))
    frozen = freeze(D, scores, sign=sign, excluded=excluded or {}, core=tuple(scores))
    return cross_section(frozen, {5: dict(enumerate(y))}, min_names=minimum)


def test_EA01_activation_and_boundaries():
    for n in (19, 20):
        row = _one(range(n), range(n))["research"]["horizons"][5]
        assert row["pairs"] == n and (row["ic"] is None) == (n == 19)
    corr = correlation_checks(.7)
    assert not corr["library_pass"] and corr["promotion_correlation_pass"]
    group = [2, 1, 4, 3, 5]
    assert monotonicity(group) == .8
    table = _one(range(5), group, minimum=2)
    assert summarize({D: table})["core"][5]["audit_mono_ge_08"] is True


def test_EV04_average_rank_constant_and_once_only():
    for sign in (1, -1):
        table = _one([1, 1, 3, 4], range(4), minimum=2, sign=sign)
        row = table["research"]["horizons"][5]
        assert row["ic"] == pytest.approx(sign*.9486832980505138)
        assert max(row["group_n"]) == 2
    for a, b in (([1]*5, range(5)), (range(5), [2]*5)):
        item = _one(a, b, minimum=2)["core"]["horizons"][5]
        assert item["ic"] is None and item["reason"] == "NO_VARIATION"


def test_DC15_research_vector_survives_exclusions_and_late_outcome():
    scores = dict(a=.1, b=.4, c=.9)
    frozen = freeze(D, scores, sign=1, excluded={"b": "halt"}, core=("a", "c"))
    assert frozen.trade_percentile == {"a": .25, "c": .75}
    assert frozen.oriented == scores
    table = cross_section(frozen, {5: {"a": 1., "b": 2., "c": None}}, min_names=2)
    assert table["expanded"] is None
    assert [table[k]["members"] for k in ("core", "tradable", "research")] == [2, 2, 3]
    row = table["research"]["horizons"][5]
    assert row["pairs"] == row["mature"] == 2
    assert row["group_n"] == [1, 0, 1, 0, 0]
    assert table["tradable"]["horizons"][5]["pairs"] == 1
    with pytest.raises(TypeError):
        frozen.oriented["a"] = 0


def test_EV05_unannualized_and_calendar_holes():
    x = [.01, .02, .03, .02, .01, .03, .02, .02]
    stats = weekly(x)
    assert stats["icir"] == pytest.approx(2.64575131)
    assert stats["t_nw"] == pytest.approx(14.605935)
    assert stats["long_variance"] == pytest.approx(.000015)
    assert stats["pairs"] == [8, 7, 6, 5, 4]
    row = _one(range(5), range(5), minimum=2)
    out = summarize({D: row, D+timedelta(weeks=2): row})["core"][5]
    assert out["sequence"] == pytest.approx([1, None, 1])
    assert out["pairs"][:3] == [2, 0, 1]
    assert out["icir"] is out["t_nw"] is None


def test_unregistered_slice_or_bad_mask_is_never_silent():
    for args in (dict(core=["a", "a"]), dict(core={"b"}), dict(core={"a"}, expanded=["b"])):
        with pytest.raises(ValueError):
            freeze(D, {"a": 1}, sign=1, excluded={}, **args)
    frozen = freeze(D, {"a": 1}, sign=-1, excluded={}, core=("a",))
    for ys in ({True: {}}, {2: {}}, {5: {"b": 1}}, {5: {"a": float("inf")}}):
        with pytest.raises(ValueError):
            cross_section(frozen, ys)
