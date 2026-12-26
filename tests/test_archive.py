"""HC08 archive and round-start comparisons for synthetic main-arm search."""
from dataclasses import replace
from itertools import permutations, product
import json
from math import nextafter

import pytest

from mining.archive import Archive
from mining.calibration_rules import archive_size
from mining.search_types import Candidate, ISLANDS


def item(name, **kwargs):
    base = Candidate(name, name, "value", .5, .625, .75, .10, .15, 3, True)
    return replace(base, **kwargs)


def make():
    return Archive(epsilon=.125, empty_floor=0.)


def test_HC08_all_cells_three_seats_max_and_no_clones():
    a = make()
    batch = []
    for i, turn, rho in product(ISLANDS, (.19, .5, .51), (.29, .7, .85)):
        for k in range(4):
            # Higher IR requires a more complex expression, so all trade off.
            batch.append(item(f"{i}-{turn}-{rho}-{k}", island=i, turnover=turn,
                              correlation=rho, complexity=k+1, fitness=k+1., lcb=k+2.,
                              ir=k+3., eligible=turn < .5 and rho <= .7))
    changes = a.update(batch)
    assert len(changes) == 27
    assert all(w.fitness == 4 and prior == 0 for w, prior in changes)
    shot = a.snapshot()
    assert shot == json.loads(json.dumps(shot, allow_nan=False))
    cells = {}
    for label, seats in shot["cells"].items():
        island, t, r = label.split(":")
        cells[ISLANDS.index(island), int(t), int(r)] = [s["identity"] for s in seats]
        assert [s["fitness"] for s in seats] == [4, 3, 2]
    assert archive_size(cells) == shot["active"] == 81
    clones = [replace(c, request="repeat-" + c.request) for c in batch]
    assert not a.update(clones) and a.snapshot() == shot
    shot["cells"].clear()
    assert a.snapshot()["active"] == 81


@pytest.mark.parametrize("turn,rho,key", [
    (nextafter(.2, 0), nextafter(.3, 0), "value:0:0"),
    (.2, .3, "value:1:1"),
    (.5, .7, "value:1:1"),
    (nextafter(.5, 1), nextafter(.7, 1), "value:2:2"),
    (.6, .85, "value:2:2"),
    (.6, nextafter(.85, 1), None),
])
def test_boundary_and_ineligible_parent(turn, rho, key):
    a = make()
    c = item("p", turnover=turn, correlation=rho, eligible=False)
    winners = a.update([c])
    if key is None:
        assert not winners and a.best("value") is None
    else:
        assert winners == [(c, 0.)]
        assert list(a.snapshot()["cells"]) == [key]
        assert a.parents("value", (), 1, seed=0) == ["p"]
        assert not a.best("value").eligible


def test_epsilon_ties_prior_lcb_and_six_arrival_orders():
    old = item("old", ir=1.4, lcb=.8)
    candidates = [item("c", fitness=.75), item("b", fitness=.75),
                  item("a", fitness=.625, ir=2.)]
    shots = []
    for batch in permutations(candidates):
        a = make()
        assert not a.update([item("floor", fitness=.125)])
        a.update([old])
        assert a.update(list(batch)) == [(candidates[1], old.lcb)]
        shots.append(a.snapshot())
    assert all(x == shots[0] for x in shots)
    # Equal fitness broken by identity, identical objective vectors coalesce.
    # The old elite remains nondominated. At exact epsilon no new backup enters.
    assert [c["identity"] for c in shots[0]["cells"]["value:0:0"]] == ["b", "old"]


def test_pareto_all_four_axes_and_no_dominated_backup():
    a = make()
    winner = item("winner", fitness=.6)
    dominated = item("dominated", fitness=.59, turnover=.11, correlation=.16,
                     ir=.74, complexity=4)
    a.update([winner, dominated, item("faster", ir=.80, complexity=4),
              item("cheaper", correlation=.14, turnover=.09, ir=.65)])
    seats = a.snapshot()["cells"]["value:0:0"]
    assert [s["identity"] for s in seats] == ["winner", "cheaper", "faster"]


def test_first_booked_identity_cannot_compete_twice_or_relocate():
    a = make()
    first = item("001", identity="same")
    second = item("002", identity="same", turnover=.4, fitness=.61)
    assert a.update([second, first]) == [(first, 0.)]
    assert not a.update([second])
    assert a.snapshot()["active"] == 1
    with pytest.raises(ValueError):
        a.update([first, first])


def test_inverse_offspring_weight_and_excess_fitness():
    a = make()
    a.update([item("a"), item("b", turnover=.3)])
    # First two uniforms for seed 33 are .5703 and .6322. After choosing b,
    # a's probability increases from 1/2 to 2/3 within the same draw batch.
    assert a.parents("value", (), 2, seed=33) == ["b", "a"]
    assert a.snapshot()["children"] == {"a": 1, "b": 1}
    b = make()
    b.update([item("a"), item("b", turnover=.3, fitness=.25)])
    assert b.parents("value", (), 1, seed=33) == ["a"]


def test_reset_restricts_pool_but_preserves_archive_and_child_counts():
    a = make()
    assert a.parents("momentum", ("seed",), 1, seed=10) == ["seed"]
    a.update([item("other"), item("best", island="momentum"),
              item("loser", island="momentum", fitness=.3, turnover=.3)])
    before = a.snapshot()
    picks = a.parents("momentum", ("seed",), 7, seed=11, reset=True)
    assert set(picks) == {"best", "seed"}
    after = a.snapshot()
    assert before["cells"] == after["cells"]
    assert sum(after["children"].values()) == 8
    assert set(a.parents("momentum", ("seed",), 7, seed=11)) == {"loser", "best"}


def test_HC15_changing_k_changes_parent_on_replay():
    def replay(k):
        a = Archive(epsilon=0, empty_floor=0)
        a.update([item(i, ir=ir, fitness=ir-k*se, lcb=ir-k*se)
                  for i, ir, se in [("a", .30, .10), ("b", .22, .02)]])
        return a.best("value").identity, a.parents("value", (), 1, seed=33)
    assert replay(.5) == ("a", ["a"])
    assert replay(2.) == ("b", ["b"])


def test_no_guessed_floor_or_invented_seed():
    with pytest.raises(ValueError):
        Archive(epsilon=.1, empty_floor=None)
    with pytest.raises(ValueError):
        make().parents("event", (), 1, seed=2)
