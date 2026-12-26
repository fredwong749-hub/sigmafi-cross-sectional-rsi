"""Guard the synthetic calendar optimization without timing-dependent tests."""
import pytest

from mining.dsl import compile_expression
from mining.fixtures import Fixture, example_hypothesis
from mining.journal import encoded
from mining.single import _run


@pytest.mark.parametrize("name", ["V06", "E04"])
def test_same_evaluation_receipt_as_rescanning_calendar(name, monkeypatch):
    plan = compile_expression(example_hypothesis("main", name)["expression"])
    actual = _run(Fixture("planted"), plan, 1, cascade=True)

    def rescan(self):
        return next(k for k, d in enumerate(self.schedule.sessions)
                    if d.start > self.schedule.decisions[0])

    monkeypatch.setattr(Fixture, "_first_entry", property(rescan))
    original = _run(Fixture("planted"), plan, 1, cascade=True)
    assert encoded(actual) == encoded(original)


def test_offset_computed_once_per_instance(monkeypatch):
    schedule = Fixture.schedule.fget
    calls = []

    def observe(self):
        calls.append(id(self))
        return schedule(self)

    monkeypatch.setattr(Fixture, "schedule", property(observe))
    fixtures = [Fixture("planted"), Fixture("validation"), Fixture("planted")]
    for data in fixtures:
        cal = schedule(data)
        first = next(k for k, d in enumerate(cal.sessions) if d.start > cal.decisions[0])
        assert data._price(0, first) != data._price(0, first + 1)
        assert data._first_entry == first
    assert calls == list(map(id, fixtures))
