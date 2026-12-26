"""P06a T2 §§3, 5.2–5.5. Arithmetic only, no access to market results."""
import json
from datetime import date, timedelta

import numpy as np
import pytest

from mining import calibration as cal
from mining.inference import (
    batch_receipt, benchmark_ir, bh_receipt, dsr_point, effective_receipt,
    ir_receipt, nw_receipt, overlap_mask,
)
from mining.journal import digest

IC = [.01, .02, .03, .02, .01, .03, .02, .02]
ACTIVE = [.01, -.02, .03, -.01, .02, .04, -.01, 0.]
EXCESS = dict(A=[.01, .03]*4, B=[-.02, 0., -.01, .01, .02, .04, .03, .05], C=[-.01, .01]*4)
IDS = tuple(EXCESS)
MASK = overlap_mask([(i, i+1) for i in range(8)], embargo=0)


def run(matrix=EXCESS, **params):
    options = dict(n_weeks=8, blocks=4, overlaps=MASK, effective=3, approved=True)
    return batch_receipt(IDS, matrix, **(options | params))


def test_EV05_receipt_reproduces_weekly_bartlett():
    r = nw_receipt(IC)
    assert r["mean"] == pytest.approx(.02)
    assert r["icir"] == pytest.approx(2.645751311)
    assert r["pairs"] == [8, 7, 6, 5, 4]
    assert r["weights"] == pytest.approx([1, .8, .6, .4, .2])
    assert r["long_variance"] == pytest.approx(.000015)
    assert r["se"] == pytest.approx(.00136930639376)
    assert r["t_nw"] == pytest.approx(14.605935)
    gapped = nw_receipt(IC[:3]+[None]+IC[3:])
    assert gapped["pairs"][1] == 6
    assert gapped["t_nw"] != r["t_nw"]
    assert nw_receipt([1]*8)["reason"] == "ZERO_VARIANCE"
    assert nw_receipt([None]*8)["t_nw"] is None
    assert nw_receipt([.1, None, .2, None]*4, 1)["reason"] == "NO_LAG_PAIRS"
    assert nw_receipt([.1, .2, .4, .3, .2])["reason"] == "TOO_FEW_WEEKS"
    json.dumps(r, allow_nan=False)


def test_dsr_reference_is_not_the_effective_count():
    metrics = dict(n=260, sharpe=.23, g3=-.5, g4=4.2, cross_sd=.05, columns=100)
    r = dsr_point(**metrics, effective=100)
    assert r["a"] == pytest.approx(2.530602893, abs=1e-9)
    assert r["s0"] == pytest.approx(.126530145, abs=1e-9)
    assert r["z"] == pytest.approx(1.547878952, abs=1e-9)
    assert r["dsr"] == pytest.approx(.939174278, abs=1e-9)
    assert dsr_point(**metrics, effective=50)["dsr"] == pytest.approx(.958902654, abs=1e-9)
    for bad in (1.1, 1, 101, None, True, float("nan")):
        with pytest.raises(cal.IncompleteEvidence):
            dsr_point(**metrics, effective=bad)
    for bad in (dict(cross_sd=0), dict(n=3), dict(g3=5, g4=1)):
        with pytest.raises(cal.IncompleteEvidence):
            dsr_point(**(metrics | bad), effective=50)


def test_DSR_PBO_complete_ledger_and_units():
    result = run()
    assert result["eligible"] and not result["reasons"]
    assert result["dsr"] == pytest.approx(cal.dsr(IDS, EXCESS, n_weeks=8, n_effective=3))
    percent = run({k: [x*100 for x in v] for k, v in EXCESS.items()})
    assert result["dsr"] == pytest.approx(percent["dsr"])
    assert result["pbo"] == percent["pbo"] == 2/6
    assert result["uniform_baseline"] == 2/3
    rows = result["splits"]
    assert [x["winner"] for x in rows] == ["A"]*5+["B"]
    assert [x["relative_rank"] for x in rows] == [.50, .75, .75, .75, .75, .25]
    assert [i for i, x in enumerate(rows) if x["logit"] <= 0] == [0, 5]
    assert rows[0]["ranks"]["A"] == 2 and rows[0]["train"] == [0, 1, 2, 3]
    assert all(set(x["train_scores"]) == set(x["test_scores"]) == set(IDS) for x in rows)
    assert set(result["dsr_inputs"]) == set(IDS)
    json.dumps(result, allow_nan=False)


def test_EA02_no_salvaging_missing_matrix_winners():
    for matrix in (dict(A=EXCESS["A"], B=EXCESS["B"]),
                   dict(EXCESS, C=[None]+EXCESS["C"][1:]),
                   dict(EXCESS, C=EXCESS["C"][1:]),
                   dict(EXCESS, B=[False]+EXCESS["B"][1:]),
                   dict(EXCESS, A=[np.nan]*8)):
        r = run(matrix)
        assert not r["eligible"] and r["dsr"] is r["pbo"] is None and r["reasons"]
    # A constant training sub-sample invalidates all static CSCV splits.
    assert run(dict(EXCESS, C=[0.]*4+[-.01, .01]*2))["pbo"] is None
    # Missing DSR input may preserve a reference scenario, never a pass.
    r = run(effective=None)
    assert not r["eligible"] and r["dsr"] is None and "reference_m" in r
    assert r["pbo"] == 2/6
    r = run(approved=False)
    assert not r["eligible"] and r["dsr"] and r["reasons"] == ["UNAPPROVED_PROTOCOL"]
    assert run(blocks=3)["pbo"] is None


def test_PBO_purge_uses_endpoint_exclusion_and_keeps_test_side():
    assert MASK == np.eye(8, dtype=bool).tolist()
    durations = [(i*3, (i+1)*3) for i in range(8)]
    durations[3] = (9, 13)
    mask = overlap_mask(durations, embargo=0)
    assert mask[3][4] and not mask[3][5]
    rows = run(overlaps=mask)["splits"]
    assert rows[0]["train"] == [0, 1, 2] and rows[0]["purged"] == [3]
    assert rows[0]["test"] == [4, 5, 6, 7]
    assert sum(len(x["train"])+len(x["purged"])+len(x["test"]) for x in rows) == 48
    assert overlap_mask(durations, embargo=1)[0][1]
    assert run(overlaps=np.ones((8, 8), dtype=bool))["pbo"] is None
    assert run(overlaps=np.zeros((8, 8), dtype=bool))["pbo"] is None
    longer = {k: [0.] + v for k, v in EXCESS.items()}
    trimmed = run(longer, n_weeks=9, overlaps=np.eye(9, dtype=bool))
    assert trimmed["trim"] == [0] and trimmed["pbo"] == 2/6


def test_effective_replay_no_endpoint_substitution():
    two = dict(A=EXCESS["A"], B=EXCESS["B"])
    with pytest.raises(cal.IncompleteEvidence, match="NOT_BRACKETED"):
        effective_receipt(tuple(two), [two], n_weeks=8)
    null = dict(EXCESS, B=[.008, .028]*4)
    null2 = dict(EXCESS, B=[.007, .027]*4)
    r = run(effective=None, null_replays=[null, null2])
    assert r["eligible"] and 2 < r["effective"] < 3
    fit = r["calibration"]
    assert fit["bracket"][1]-fit["bracket"][0] < 1e-8
    assert r["dsr_inputs"]["A"]["a"] == pytest.approx(fit["b"], abs=1e-8)
    assert r["reference_m"]["A"]["effective"] == 3
    assert not run(null_replays=[null])["eligible"]
    for bad in ([], [null, two], [EXCESS]):
        x = run(effective=None, null_replays=bad)
        assert x["dsr"] is None and not x["eligible"]


def test_LCB_arithmetic_and_no_unregistered_k():
    r = ir_receipt(ACTIVE)
    assert r["ir"] == pytest.approx(.353553391, abs=1e-9)
    assert r["mu"] == pytest.approx(.0075)
    assert r["q"] == pytest.approx(.00045)
    assert r["v"] == pytest.approx(.00039375)
    assert r["long_variance"] == pytest.approx(.169312169, abs=1e-9)
    assert r["se"] == pytest.approx(.145478593, abs=1e-9)
    assert r["lcb"] is None and r["reason"] == "K_NOT_FIXED"
    assert ir_receipt(ACTIVE, k=2)["lcb"] == pytest.approx(.062596204, abs=1e-9)
    assert ir_receipt([.02]*8, k=2)["lcb"] is None
    assert ir_receipt([.02, .01], k=2)["se"] is None
    with pytest.raises(ValueError):
        ir_receipt(ACTIVE, k=-1)


def test_LCB_rejects_substituted_or_shifted_benchmark():
    weeks = [(date(2025, 1, 3)+timedelta(weeks=i)).isoformat() for i in range(8)]
    b = dict.fromkeys(weeks, .001)
    net = {w: v+b[w] for w, v in zip(weeks, ACTIVE)}
    opts = dict(benchmark_id="book", expected_digest=digest(["book", weeks, list(b.values())]), k=2)
    assert benchmark_ir(weeks, net, b, **opts)["lcb"] == pytest.approx(.062596204)
    with pytest.raises(cal.IncompleteEvidence, match="CHANGED"):
        benchmark_ir(weeks, net, dict.fromkeys(weeks, 0.), **opts)
    with pytest.raises(cal.IncompleteEvidence, match="MISALIGNED"):
        benchmark_ir(weeks, net, dict(list(b.items())[:-1]), **opts)


def test_BH_preserves_denominator_and_makes_exploration_explicit():
    names = ("A", "B", "C", "D")
    p = dict(A=.01, B=.04, C=.09, D=None)
    r = bh_receipt(names, p, q=.10, approved=True)
    assert r["m"] == 4 and r["k"] == 2 and r["eligible"] == ["A", "B"]
    assert r["missing"] == ["D"] and r["rows"][-1]["threshold"] == pytest.approx(.075)
    unsigned = bh_receipt(names, p)
    assert unsigned["eligible"] == [] and unsigned["selected"] == ["A", "B"]
    assert not bh_receipt(names, dict(list(p.items())[:-1]), approved=True)["eligible"]
    assert bh_receipt(names, dict(A=.05, B=.05, C=.9, D=None))["k"] == 2
    with pytest.raises(ValueError):
        bh_receipt(names, dict(p, A=float("nan")))
