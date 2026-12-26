"""Queue §4 integrated synthetic receipts, including an actual withheld fixture."""
import json

import pytest

from mining import pipeline, single
from mining.fixtures import Fixture, example_hypothesis
from mining.ledger import Rejected


def test_seal_before_validation_no_refund_no_second_read(tmp_path, monkeypatch):
    db = tmp_path/"planted"
    good = pipeline.run(db)
    item = good["candidates"]["V06"]
    assert item["local"]["state"] == "ELIGIBLE"
    assert item["final"]["sent"] and item["final"]["validation_label"] is True
    assert item["final"]["state"] == "INCOMPLETE" and item["final"]["promoted"] is None
    assert good["counters"] == dict(D=1, S=None, H=None, sealed=True, authorizes_mining=False)
    assert good["charged"] == good["bonferroni"]["charged"] == 2
    monkeypatch.setattr(pipeline, "_validation", lambda *_: pytest.fail("validation reread"))
    assert pipeline.run(db) == good
    monkeypatch.setattr(pipeline, "_validation", lambda *_: False)
    bad = pipeline.run(tmp_path/"flipped")
    for k in ("protocol", "rank", "seal", "charged", "batch", "counters"):
        assert good[k] == bad[k]
    assert bad["candidates"]["V06"]["local"] == item["local"]
    assert bad["candidates"]["V06"]["final"]["validation_label"] is False


def test_unsent_never_opens_validation(tmp_path, monkeypatch):
    monkeypatch.setattr(pipeline, "_validation", lambda *_: pytest.fail("unsent read"))
    result = pipeline.run(tmp_path/"unsent", "unsent")
    final = result["candidates"]["V06"]["final"]
    assert result["rank"]["selected"] is None and result["charged"] == 1
    assert final["validation_label"] is None and not final["sent"]


def test_validation_is_not_a_training_fixture(tmp_path):
    with pytest.raises(Rejected):
        single.run_candidate(tmp_path/"misuse", Fixture("validation"), arm="main",
                             request="V06", proposal=example_hypothesis("main", "V06"))


def test_weak_stops_before_orders_only_in_main(tmp_path, monkeypatch):
    calls = []
    orders = single._orders
    def observed(*args, **kw):
        calls.append(1)
        return orders(*args, **kw)
    monkeypatch.setattr(single, "_orders", observed)
    out = pipeline.run(tmp_path/"early", "weak")
    assert out["candidates"]["V06"]["local"]["state"] == "EARLY_STOP"
    assert not calls and out["charged"] == 1 and out["counters"]["S"] is None
    other = pipeline.run(tmp_path/"late", "weak", "control")
    assert calls and other["candidates"]["V06"]["local"]["state"] != "EARLY_STOP"


@pytest.mark.parametrize("scenario,expected", [("no-leg", "UNTRADEABLE"), ("gap", "UNTRADEABLE"),
                                               ("pending", "INCOMPLETE"), ("cost", "REJECT")])
def test_negative_routes(tmp_path, scenario, expected):
    result = pipeline.run(tmp_path/"cases", scenario)
    job, = result["candidates"].values()
    assert job["local"]["state"] == expected
    assert not job["final"]["sent"] and job["final"]["validation_label"] is None
    assert result["counters"]["H"] is None and not result["authorizes_mining"]
    assert result["charged"] == 1


def test_no_deletion_after_early_stop(tmp_path):
    a = pipeline.run(tmp_path/"main", "cohort")
    b = pipeline.run(tmp_path/"control", "cohort", "control")
    for x in (a, b):
        assert x["rank"]["selected"] == "V01" and x["charged"] == 4
        assert x["batch"]["bh"]["m"] == len(x["batch"]["matrix"]["ids"]) == 3
        assert x["batch"]["bh"]["eligible"] == []
        assert not x["batch"]["matrix"]["eligible"]
        assert x["counters"]["H"] is x["counters"]["S"] is None
        assert sum(f["final"]["sent"] for f in x["candidates"].values()) == 1
        assert x["candidates"]["V06"]["final"]["validation_label"] is None
    assert a["batch"]["matrix"]["reasons"] == ["MATRIX:INCOMPLETE_MATRIX"]
    assert a["batch"]["matrix"]["ids"][2] in a["batch"]["bh"]["missing"]
    assert all(p is None or p > 0 for p in a["batch"]["raw_p"].values())
    assert b["batch"]["matrix"]["pbo"] is not None
    assert "DSR:MISSING_EFFECTIVE" in b["batch"]["matrix"]["reasons"]
    assert "UNAPPROVED_PROTOCOL" in b["batch"]["matrix"]["reasons"]
    assert not any(c["local"]["entered"] for c in b["candidates"].values())


def test_cli_only_synthetic(capsys):
    with pytest.raises(SystemExit) as e:
        pipeline.main(["--scenario", "live"])
    assert e.value.code == 2
    assert pipeline.main(["--scenario", "pending"]) == 0
    assert json.loads(capsys.readouterr().out)["authorizes_mining"] is False


def test_locked_validation_direction(monkeypatch):
    calls = []
    def probe(data, plan, direction):
        calls.append((data.name, plan, direction))
        return {"state": "PENDING"}
    monkeypatch.setattr(pipeline, "_run", probe)
    assert pipeline._validation(Fixture("planted"), "test", -1) is None
    assert calls == [("validation", "test", -1)]
