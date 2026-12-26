"""P03. Each acceptance case also runs on reversed source order."""
from dataclasses import FrozenInstanceError, replace
from datetime import UTC, date, datetime, timedelta
from hashlib import sha256

import pytest

from mining import dsl
from mining.market import (Calendar, Clock, Listing, MarketError, Mode, Read,
                           Revision, Session, resolve_symbol)
from mining.market_prices import Bar, trailing_return
from mining.snapshots import (ALLOWED, Datum, Event, FileStamp, ShortReport,
                              Snapshot, coverage, duplicate_report, event_bucket,
                              reconcile_files, short_balance, single_quarter)

T = datetime(2026, 12, 18, 21, tzinfo=UTC)
DAY = timedelta(days=1)
SEC = timedelta(seconds=1)
NOW = Read(T, T, Mode.HISTORY)


def clock(t, delay=timedelta()):
    return Clock(t, t, t, t, t, t, t, t, t + delay)


@pytest.fixture(params=[tuple, reversed], ids=["original", "reverse"])
def pack(request):
    return lambda x: tuple(request.param(tuple(x)))


def test_DC01_forbidden_handles_do_not_reveal_results(pack):
    rows = pack([Datum(sid, "gross", 0, .83, clock(T), "private") for sid in "AB"])
    fields = {"gross"}
    s = Snapshot("r", ("A", "B"), rows, T, Mode.HISTORY, fields,
                 purpose="outcome", locked_at=T-SEC)
    fields.add("profit")
    assert s.read("gross", 0, T)["A"].value == .83
    for call in [lambda: s.read("gross", 0), lambda: s.reader("gross", 0, T),
                 lambda: s.read("gross", 0, T, arm="control"),
                 lambda: s.read("gross", 0, T, role="proposer"),
                 lambda: s.read("gross", 0, T-2*SEC), lambda: s.read("gross", 0, T+SEC),
                 lambda: s.read("profit", 0, T)]:
        with pytest.raises(MarketError) as refused:
            call()
        assert ".83" not in str(refused.value)
    assert len(s.denials) == 7 and "private" not in repr((s, s.denials))
    assert ALLOWED["feature"] == frozenset(dsl.FIELDS)
    with pytest.raises(FrozenInstanceError):
        s.purpose = "feature"
    with pytest.raises(MarketError):
        Snapshot("r", ("A", "B"), rows, T, Mode.HISTORY, fields)
    with pytest.raises(MarketError):
        Snapshot("r", ("A", "B"), (), T, Mode.HISTORY, {"vwap"}, purpose="execution")
    ex = Snapshot("r", ("A", "B"), pack([Datum("A", "vwap", 0, 99, clock(T), "v")]),
                  T, Mode.HISTORY, {"vwap"}, purpose="execution", locked_at=T-SEC)
    assert ex.read("vwap", 0, T-SEC) == {}
    with pytest.raises(MarketError):
        ex.read("gross", 0, T)


def test_DC02_one_second_late_forward_vs_history(pack):
    old = Datum("A", "ocf", 0, 16, clock(T), "a", "2026Q3")
    new = replace(old, sequence=1, value=4, source_id="b", clock=clock(T+SEC, SEC))
    for mode in Mode:
        s = Snapshot("r", ("A", "B"), pack((new, old)), T+DAY, mode, {"ocf"})
        assert s.reader("ocf", 0, T+DAY)["A"].value == 4
        assert s.reader("ocf", 0, T)["A"].value == 16
        assert s.reader("ocf", 0, T)["B"].value is None
        assert s.reader("ocf", 0, T+SEC)["A"].value == (4 if mode == Mode.HISTORY else 16)
    s = Snapshot("r", ("A",), pack((old, replace(new, value=None))), T+DAY, Mode.HISTORY, {"ocf"})
    assert s.read("ocf", 0, T+SEC) == {}
    assert s.reader("ocf", 0, T+SEC)["A"].reason == "WITHDRAWN"
    limited = Snapshot("r", ("A",), pack((old, replace(new, expires_at=T+DAY))),
                       T+DAY, Mode.HISTORY, {"ocf"})
    assert limited.reader("ocf", 0, T+DAY)["A"].reason == "EXPIRED"
    assert not limited.read("ocf", 0, T+DAY)
    blocked = Snapshot("r", ("A",), pack((old, new, replace(new, value=7))), T+DAY,
                       Mode.HISTORY, {"ocf"})
    assert blocked.read("ocf", 0, T)["A"].value == 16
    with pytest.raises(MarketError, match="CONFLICT"):
        blocked.read("ocf", 0, T+SEC)


def test_DC03_symbol_reassignment(pack):
    today = T.date()
    a = Revision(("A",), 0, "a", clock(T), Listing("Y", "A", today-DAY, today+DAY))
    b = Revision(("B",), 0, "b", clock(T), Listing("Y", "B", today+DAY, None))
    assert resolve_symbol(pack((a, b)), "Y", today, NOW) == "A"
    assert resolve_symbol(pack((a, b)), "Y", today+DAY, NOW) == "B"
    with pytest.raises(MarketError, match="AMBIGUOUS"):
        resolve_symbol(pack((a, replace(b, value=replace(b.value, start=today)))), "Y", today, NOW)


def test_DC04_bucket_offset_and_earliest_endpoint(pack):
    # Fictional calendar with 149 consecutive sessions t-148 through t.
    closes = tuple(T-i*DAY for i in range(148, -1, -1))
    calendar = Calendar("cal", tuple(Session(c.date(), c-SEC, c) for c in closes), (T,))
    index = {}
    for i, c in enumerate(closes):
        k = "A", c.date()
        price = 100+i
        bar = Bar(*k, price, price, price, price, 1., price, "TR")
        v = Revision(k, 0, str(i), clock(c), bar)
        index[k] = pack((v,) if i != 126 else
                        (v, replace(v, sequence=1, source_id="late", clock=clock(closes[128]),
                                    value=replace(bar, adjusted=1))))
    def window():
        return trailing_return(index, "A", calendar, NOW, width=126, lag=21, offset=1)
    result = window()
    assert result.lineage[0] == (closes[2], "0", "1")
    assert result.lineage[-1] == (closes[127], "125", "126")
    assert len(result.lineage) == 126 and result.compounded == pytest.approx(1.26)
    del index["A", closes[0].date()]
    with pytest.raises(MarketError, match="MISSING_ENDPOINT"):
        window()
    limits = {("ret", i): closes[i+1] for i in range(1, 127)}
    returns = pack([Datum("A", "ret", i, 1/(99+i), clock(closes[i]), str(i))
                    for i in range(1, 127)] +
                   [Datum("A", "ret", 126, -.9, clock(closes[128]), "late", sequence=1)])
    snap = Snapshot("r", ("A",), returns, T, Mode.HISTORY, {"ret"}, bucket_limits=limits)
    expr = dsl.compile_expression("rank(lag(cumret(ret,126),21))", offset=1)
    scores = dsl.evaluate(expr, sids=snap.members, decision_at=T, ceiling=T,
                          pool_at=T, sessions=closes, reader=snap.reader)
    assert scores.raw["A"] == pytest.approx(result.compounded)
    # Without the first price, the first return has no earlier endpoint.
    shifted = [replace(r, observation=r.observation-1) for r in returns if r.observation > 1]
    short = Snapshot("r", ("A",), shifted, T, Mode.HISTORY, {"ret"})
    masked = dsl.evaluate(expr, sids=short.members, decision_at=T, ceiling=T, pool_at=T,
                          sessions=closes[1:], reader=short.reader)
    assert masked.rows["A"].reason == "WARMUP" and masked.raw["A"] is None
    with pytest.raises(MarketError, match="BUCKET_DENIED"):
        snap.read("ret", 126, closes[128])


def test_DC05_form4_distinct_line_and_chain_keys(pack):
    a = Event("A", "P", "filing", "1", clock(T), 10)
    b = replace(a, line="2", amount=15)
    events = pack([a, b, a, replace(a, clock=clock(T+DAY), amount=99, sequence=1)])
    first = event_bucket(events, "A", T-DAY, T, Mode.HISTORY, complete=True)
    assert first["ins_buy"] == 25 and first["n_buy"] == 1
    assert event_bucket(events, "A", T, T+DAY, Mode.HISTORY, complete=True)["ins_buy"] == 0
    assert event_bucket(events, "A", T, T+DAY, Mode.HISTORY, complete=False)["ins_buy"] is None
    assert event_bucket((replace(a, amount=None),), "A", T-DAY, T,
                        Mode.HISTORY, complete=True)["ins_buy"] is None
    with pytest.raises(MarketError, match="CONFLICT"):
        event_bucket(pack((a, replace(a, amount=80))), "A", T-DAY, T, Mode.HISTORY, complete=True)


def test_DC06_form8k_count_once_per_chain(pack):
    a = Event("A", "8K", "f", "1", clock(T))
    events = pack([a, replace(a, line="2"), replace(a, line="3"),
                   replace(a, sequence=1, clock=clock(T+DAY))])
    for end, count in ((T, 1), (T+DAY, 0)):
        assert event_bucket(events, "A", end-DAY, end, Mode.HISTORY, complete=True)["n8k"] == count


def test_DC07_first_positive_manager_after_all_clocks(pack):
    a = Event("A", "13F", "chain", "1", clock(T), 0, "Fund", date(2026, 9, 30))
    b = replace(a, amount=11, clock=clock(T+DAY, SEC), sequence=1)
    rows = pack((a, b, replace(b, line="2"), replace(b, sequence=2, clock=clock(T+2*DAY))))
    def counts(mode):
        return [event_bucket(rows, "A", end-DAY, end, mode, complete=True)["n13f"]
                for end in (T, T+DAY, T+2*DAY)]
    assert counts(Mode.HISTORY) == [0, 1, 0]
    assert counts(Mode.FORWARD) == [0, 0, 1]
    early = replace(b, clock=clock(T-65*DAY))
    assert event_bucket((early,), "A", T-70*DAY, T-60*DAY, Mode.HISTORY, complete=True)["n13f"] == 0


def test_DC08_late_channel_and_failed_delivery(pack):
    # Synthetic weekday sessions, the 7th after 12/09 is 12/18. EST 18:00 is 23 UTC.
    sessions = tuple(d for i in range(32) if (d := date(2026, 11, 30)+i*DAY).weekday() < 5)
    old = ShortReport("A", sessions[0], "one", 200, shares=14, clock=clock(T-DAY),
                      expires_at=T+DAY)
    new = replace(old, settlement=date(2026, 12, 9), shares=9, source_id="two",
                  expires_at=T+2*DAY, clock=replace(clock(T), channel=T+DAY))
    failed = ShortReport("A", new.settlement, "failure", 403, checked_at=T)
    def balance(at, *items):
        return short_balance(pack(items), "A", sessions, Read(at, at, Mode.HISTORY))
    assert balance(T, old, new, failed) == (14, ("failure",))
    assert balance(T+DAY, old, failed) == (None, ("failure",))
    assert balance(T+DAY, old, new)[0] == 9
    early = replace(new, clock=clock(T))
    assert balance(T, old, early)[0] == 14
    assert balance(T+timedelta(hours=2), old, early)[0] == 9


def test_DC09_fiscal_ytd_uses_visible_matching_prior(pack):
    k = ("A", "ocf", 2026, 1, "group", "USD")
    q1 = Revision(k, 0, "a", clock(T-DAY), 30)
    half = Revision((*k[:3], 2, *k[4:]), 0, "b", clock(T), 55)
    def value(*items):
        return single_quarter(pack((half, *items)), *half.key, NOW)
    assert value(q1) == 25
    assert value(replace(q1, clock=clock(T+SEC))) is None
    assert value(replace(q1, key=(*k[:2], 2025, *k[3:]))) is None
    assert value(replace(q1, key=(*k[:4], "segment", "USD"))) is None
    assert value(q1, replace(q1, sequence=1, value=None)) is None


def test_DC10_duplicate_keys_cross_partition(pack):
    key = ("CIK", "doc", "tag", "end", 1, "USD", T)
    rows = pack([(2025, key), (2026, key)])
    result = duplicate_report(rows)
    assert (result.annual_excess, result.total_excess) == (0, 1)
    assert (result.repeated_groups, result.implicated_rows) == (1, 2)
    with pytest.raises(MarketError, match="CROSS_YEAR"):
        duplicate_report(rows, same_year_required=True)


def test_DC19_equal_remote_file_counts_still_differ(pack):
    items = pack(FileStamp(str(i), "new", 1, sha256(bytes([i])).hexdigest()) for i in range(100))
    assert reconcile_files(items, items, reversed(items)) == {}
    old = replace(items[0], version="old", sha256="1"*64)
    receiver = items[1:] + (old,)
    assert reconcile_files(items, items, receiver) == {
        "received": {"missing": (items[0],), "extra": (old,)}}


def test_DC20_every_member_remains_in_denominator(pack):
    ids = pack(str(i) for i in range(100))
    result = coverage(ids, prices=ids, listed=ids[1:], actions=ids, filings=ids[5:])
    assert (result.total, result.filings, result.listed) == (100, 95, 99)
    assert not result.passed
    assert coverage(ids, prices=ids, listed=ids, actions=ids, filings=ids[5:]).passed
    assert not coverage(ids, prices=ids, listed=ids, actions=ids, filings=ids[6:]).passed
    with pytest.raises(MarketError, match="COVERAGE_KEY"):
        coverage(ids, prices=ids+ids[:1], listed=ids, actions=ids, filings=ids)
