"""T1 §7 acceptance fixtures. No external sources, labels or portfolio masks."""
from dataclasses import replace
from datetime import UTC, date, datetime, timedelta
import json
from math import sqrt
from zoneinfo import ZoneInfo

import pytest

from mining.dsl import Cell, DslError, FIELDS, compile_expression, evaluate
from mining.market import Clock, MarketError, Mode, Read, Revision
from mining.market_prices import Bar, price_change
from mining.snapshots import Datum, Event, Snapshot, event_bucket


AT = datetime(2026, 6, 12, 20, tzinfo=UTC)
DAY = timedelta(days=1)
SEC = timedelta(seconds=1)


def schedule(n):
    # Synthetic sequence of regular sessions with explicit closes.
    return tuple(AT - DAY * i for i in reversed(range(n)))


def clock(at):
    return Clock(at, at, at, at)


def run(expr, data=None, *, sessions=(AT,), sids=None, at=None, reader=None, **kwargs):
    if isinstance(expr, str):
        expr = compile_expression(expr)
    if sids is None:
        sids = tuple("ABCDE"[:len(next(iter(data.values())))])
    if reader is None:
        def reader(field, i, as_of):
            def cell(x):
                val = x[i] if isinstance(x, list) else x
                return val if isinstance(val, Cell) else Cell(val, as_of, field, "same-quarter")
            return {sid: cell(v) for sid, v in zip(sids, data[field], strict=True)}
    at = sessions[-1] if at is None else at
    return evaluate(expr, reader=reader, sids=sids, sessions=sessions, decision_at=at,
                    pool_at=kwargs.pop("pool_at", sessions[0] - DAY),
                    ceiling=kwargs.pop("ceiling", at), **kwargs)


def vector(expr, **data):
    return list(run(expr, data).scores.values())


def series(expr, field, observations):
    return run(expr, {field: [observations]}, sessions=schedule(len(observations)))


def test_DSL_T01_average_normalized_rank():
    out = run("rank(dvol)", {"dvol": [10, 20, 20, None]})
    assert list(out.scores.values()) == [1/6, 2/3, 2/3, None]
    assert out.denominators == {"rank(dvol)": 3}


def test_DSL_T02_sample_zscore():
    assert vector("zscore(dvol)", dvol=(1, 2, 3)) == [-1, 0, 1]


def test_DSL_T03_no_variation():
    for op, value in [("rank", .5), ("zscore", None)]:
        out = run(f"{op}(dvol)", {"dvol": [7, 7]})
        assert all(row.score == value and row.reason == "NO_VARIATION"
                   for row in out.rows.values())


def test_DSL_T04_neutral():
    out = run("neutral(dvol,industry)", dict(dvol=(2, 4, 8, 9), industry=("X", "X", "Y", None)))
    assert list(out.scores.values()) == [-1, 1, None, None]
    assert out.rows["C"].reason == "SMALL_GROUP"
    assert out.rows["D"].reason == "UNKNOWN_GROUP"


def test_DSL_T05_window():
    for op, value in zip(("lag", "delta", "sum", "mean", "std"), (1, 5, 20, 4, sqrt(2.5))):
        assert series(f"{op}(dvol,5)", "dvol", [1, 2, 3, 4, 5, 6]).scores["A"] == value


def test_DSL_T06_missing_not_compressed():
    for op, value in zip(("lag", "delta", "sum", "mean", "std"), (1, 5, None, None, None)):
        assert series(f"{op}(dvol,5)", "dvol", [1, 2, 3, None, 5, 6]).scores["A"] == value


def test_DSL_T07_cumret_and_warmup():
    out = series("cumret(ret,5)", "ret", [.1, -.1, 0, 0, 0])
    assert out.scores["A"] == pytest.approx(-.01, abs=1e-12)
    assert series("cumret(ret,5)", "ret", [-1, 0, 0, 0, 0]).scores["A"] == -1
    assert series("cumret(ret,5)", "ret", [-1.1, 0, 0, 0, 0]).rows["A"].reason == "DOMAIN"
    assert series(EXAMPLES["M03"], "ret", [0]*146).rows["A"].reason == "WARMUP"
    assert series(EXAMPLES["M03"], "ret", [0]*147).raw["A"] == 0


def test_DSL_T08_divisor():
    out = run("div(profit,assets)", dict(profit=(3, -2, 1, 1), assets=(6, 4, 0, -2)))
    assert list(out.scores.values()) == [.5, -.5, None, None]
    assert out.rows["C"].reason == out.rows["D"].reason == "DOMAIN"


def test_DSL_T09_independent_masks():
    out = run("sub(rank(sales),rank(assets))", dict(sales=(1, 2, None), assets=(None, 3, 6)))
    assert list(out.scores.values()) == [None, .5, None]
    assert out.denominators == {"rank(sales)": 2, "rank(assets)": 2}


def snap(rows, ceiling=AT + DAY):
    return Snapshot("r1", ("A",), rows, ceiling, Mode.HISTORY, {row.field for row in rows})


def test_DSL_T10_business_offset():
    reader = snap([Datum("A", "ret", 1, .1, clock(AT + timedelta(hours=15, minutes=45)), "new"),
                   Datum("A", "ret", 0, .02, clock(AT), "prior")]).reader
    for offset, expected in [(0, None), (1, .02)]:
        out = run(compile_expression("ret", offset=offset), sessions=schedule(2),
                  sids=("A",), reader=reader)
        assert out.scores["A"] == expected


FIRST = Datum("A", "sales", 0, 8, clock(AT), "orig", "Q1")
LATER = replace(FIRST, value=5, clock=clock(AT + SEC), source_id="restated", sequence=1)


def test_DSL_T11_revisions():
    read = snap([LATER, FIRST]).reader
    assert run("sales", sids=("A",), reader=read).scores == {"A": 8}
    assert run("sales", sids=("A",), reader=read, at=AT+SEC).scores == {"A": 5}


def test_DSL_T12_zero_or_unknown():
    assert series(EXAMPLES["E04"], "n_buy", [0, 1, 0, 0, 0]).raw["A"] == 1
    assert series(EXAMPLES["E04"], "n_buy", [None, 1, 0, 0, 0]).raw["A"] is None


def test_DSL_T13_block_conflicts():
    with pytest.raises(MarketError, match="CONFLICT"):
        run("sales", sids=("A",), reader=snap([FIRST, replace(FIRST, value=4)]).reader)


# Frozen T1 §6 examples, deliberately distinct from the P01b seed register.
EXAMPLES = {
    'V01': 'rank(div(book_eq,market_cap))',
    'V02': 'rank(div(profit,market_cap))',
    'V03': 'rank(div(ocf,assets))',
    'V04': 'rank(div(profit,assets))',
    'V05': 'neg(rank(div(debt,assets)))',
    'V06': 'rank(div(sub(ocf,profit),assets))',
    'V07': 'neutral(rank(div(profit,sales)),industry)',
    'V08': 'rank(div(sales,assets))',
    'M01': 'neg(rank(cumret(ret,5)))',
    'M02': 'rank(cumret(ret,63))',
    'M03': 'rank(lag(cumret(ret,126),21))',
    'M04': 'neutral(rank(cumret(ret,252)),industry)',
    'M05': 'neg(rank(si_ratio))',
    'M06': 'sub(rank(mean(dvol,5)),rank(mean(dvol,63)))',
    'M07': 'sub(zscore(cumret(ret,63)),zscore(std(ret,21)))',
    'M08': 'mul(zscore(cumret(ret,21)),rank(mean(dvol,21)))',
    'E01': 'rank(sum(ins_buy,21))',
    'E02': 'neg(rank(sum(ins_sell,21)))',
    'E03': 'rank(sub(sum(ins_buy,21),sum(ins_sell,21)))',
    'E04': 'rank(sum(n_buy,5))',
    'E05': 'neg(rank(sum(n_sell,63)))',
    'E06': 'neg(rank(sum(n8k,21)))',
    'E07': 'rank(sum(n13f,63))',
    'E08': 'neutral(sub(rank(sum(n_buy,21)),rank(sum(n_sell,21))),industry)',
}


def test_DSL_T14_examples_and_registry():
    assert len(EXAMPLES) == 24
    assert len(FIELDS) == 17
    data = {key: [1, 2, 3, 4] for key in FIELDS}
    data["industry"] = ["x", "x", "y", "y"]
    data["ret"] = [[(i % 5) * .001 * weight for i in range(252)] for weight in range(1, 5)]
    seen = set()
    for name, expr in EXAMPLES.items():
        plan = compile_expression(expr)
        assert plan.identity == compile_expression(expr, arm="control").identity
        out = run(plan, data, sessions=schedule(252))
        control = run(compile_expression(expr, arm="control"), data, sessions=schedule(252))
        assert out.scores == control.scores and out.rows == control.rows
        assert all(v is not None for v in out.scores.values()), name
        seen.update(plan.fields)
        report = out.receipt()
        json.dumps(report, allow_nan=False)
        if name in ("M08", "E08"):
            actual = tuple(report[k] for k in ("nodes", "field_count", "parameters", "interactions"))
            assert actual == ((9, 2, 2, 1) if name == "M08" else (11, 3, 2, 0))
    assert seen == set(FIELDS)


def reject(expr, code, **kwargs):
    with pytest.raises(DslError, match=code):
        compile_expression(expr, **kwargs)


def test_DSL_T15_node_limit():
    s = "neg(" * 14 + "ret" + ")" * 14
    assert compile_expression(s).receipt()["nodes"] == 15
    reject(f"neg({s})", "COMPLEXITY")


def test_DSL_T16_parameters():
    reject("add(sum(n_buy,5),add(sum(n_buy,5),sum(n_buy,5)))", "COMPLEXITY")


def test_DSL_T17_fields():
    with pytest.raises(DslError) as exc:
        compile_expression("add(add(profit,sales),add(ocf,debt))")
    assert exc.value.codes == ("COMPLEXITY", "TYPE")


def test_DSL_T18_interactions():
    reject("mul(rank(div(profit,assets)),rank(sales))", "COMPLEXITY")


def test_DSL_T19_frequency_units_windows():
    for expr, code in [("mean(rank(ret),5)", "TYPE"), ("add(assets,ret)", "TYPE"),
                       ("lag(ret,1)", "WINDOW"), ("lag(ret,-5)", "LEX"),
                       ("lag(ret,05)", "WINDOW"), ("cumret(neg(ret),5)", "TYPE"),
                       ("cumret(cumret(ret,5),5)", "TYPE"), ("industry", "TYPE"),
                       ("sub(sum(ins_buy,5),sum(ins_sell,21))", "TYPE")]:
        reject(expr, code)


def test_DSL_T20_grammar():
    for expr in ("resid(ret,book)", "rank(forward_return)", "sentiment", "AAPL", "2027-01-01",
                 "rank()", "rank", "rank(ret,)", "ra nk(ret)", "ret.x", "ret[5]", "ret#",
                 "rank((ret))", "rank(ret)ret", "5", "ret + ret", "ret(5)", "neg(1)",
                 "eval('ret')", "rank(\u200bret)", "lag(ret,as_of)", "latest", "RET"):
        with pytest.raises(DslError):
            run(expr, reader=lambda *_: pytest.fail("unauthorized read"), sids=("A",))


def test_DSL_T21_identity():
    for op in ("add", "sub"):
        x = compile_expression(f"{op}(profit,ocf)")
        y = compile_expression(f"{op}( ocf , profit )")
        assert (x.identity == y.identity) == (op == "add")
    assert compile_expression("ret", offset=1).identity != compile_expression("ret").identity
    assert compile_expression("neg(neg(ret))").identity != compile_expression("ret").identity


def test_DSL_T22_island_and_lineage():
    expr = "add(rank(assets),rank(ret))"
    reject(expr, "ISLAND")
    compile_expression(expr, arm="control")
    p, q = "add(rank(assets),rank(ocf))", "rank(ret)"
    cross = dict(parents=(compile_expression(p), compile_expression(q)),
                 operation="crossover", positions=((1,), ()))
    assert compile_expression(expr, **cross).island == "value"
    reject(expr, "ISLAND", **cross, arm="control")
    reject(expr, "ISLAND", operation="crossover")
    reject(expr, "ISLAND", priority=(), operation="crossover", positions=cross["positions"],
           parents=(compile_expression(p, priority=()), compile_expression(q, priority=())))
    single = dict(arm="control", operation="mutation",
                  parents=(compile_expression(p, arm="control"),))
    compile_expression(expr, **single)
    reject("add(rank(sales),rank(ret))", "ISLAND", **single)


def test_DSL_T23_static_allowlist_and_clocks():
    reject("ret", "FIELD_DENIED", allowed={"dvol"})
    for kwargs in (dict(mode="forward"), dict(data_version="swapped")):
        with pytest.raises(DslError, match="FIELD_DENIED"):
            run("sales", sids=("A",), reader=snap([FIRST]).reader, **kwargs)
    with pytest.raises(DslError, match="FIELD_DENIED"):
        run(compile_expression("sales", arm="control"), sids=("A",),
            reader=snap([FIRST]).reader)
    with pytest.raises(DslError, match="POOL_MISMATCH"):
        run("sales", sids=("B",), reader=snap([FIRST]).reader)
    with pytest.raises(DslError, match="INPUT_BLOCK"):
        run(replace(compile_expression("sales"), fields=("ret",)), sids=("A",),
            reader=lambda *_: pytest.fail("mutated plan"))
    for days in ((AT, AT+SEC), (AT+DAY,), (AT, AT-DAY)):
        with pytest.raises(DslError, match="TIME_DENIED"):
            run("sales", {"sales": [2]}, sessions=days, at=AT)
    for bad in (float("nan"), float("inf"), float("-inf")):
        out = run("rank(sales)", {"sales": [1, bad]})
        assert out.rows["B"].reason == "NONFINITE" and out.scores["A"] == .5
    reject("ret", "FIELD_DENIED", arm="")
    reject("ret", "FIELD_DENIED", offset=-1)
    with pytest.raises(DslError, match="TIME_DENIED"):
        run("ret", {"ret": [1]}, ceiling=AT-SEC)
    with pytest.raises(DslError, match="TIME_DENIED"):
        run("ret", {"ret": [Cell(.2, AT+SEC, "late")]})
    with pytest.raises(DslError, match="PERIOD_MISMATCH"):
        run("div(profit,assets)", dict(profit=[Cell(4, AT, "p", "q2")],
                                        assets=[Cell(2, AT, "a", "q1")]))
    with pytest.raises(MarketError, match="ADJUSTMENT"):
        price_change(price(1, 40), replace(price(2, 38), basis="unknown"))


def test_DSL_T24_guard_disabled():
    reject("guard(rank(n_buy),n8k,event_present(5))", "OP_DISABLED")
    # Hypothetical probe arithmetic only. This is never a dispatch route.
    assert [None if n is None else .75 * (n > 0) for n in [1, 0, None]] == [.75, 0, None]


def test_DSL_T25_future_values_ignored():
    data = dict(sales=[8, None], label=[1, 0], residual=[1, 0], holdings=[1, 0])
    altered = {k: v if k == "sales" else [8, -9] for k, v in data.items()}
    a, b = [run("rank(sales)", d) for d in (data, altered)]
    assert a.receipt() == b.receipt()
    assert [r["field"] for r in a.reads] == ["sales"]
    assert a.rows["B"].reason == "MISSING"


def test_DSL_T26_13f():
    first = Event("A", "13F", "c", "1", clock(AT), 0, "m", date(2025, 12, 31))
    more = replace(first, clock=clock(AT+SEC), sequence=1, amount=3)
    for initial, expected in [(2, [1, 0]), (0, [0, 1])]:
        items = [more, replace(first, amount=initial)]
        assert [event_bucket(items, "A", t-SEC, t, Mode.HISTORY, complete=True)["n13f"]
                for t in [AT, AT+SEC]] == expected


def test_DSL_T27_read_trace():
    plan = compile_expression(EXAMPLES["M03"], offset=1)
    times = schedule(149)
    out = run(plan, {"ret": [[.001]*149]}, sessions=times)
    assert plan.history == 148
    assert [r["observation"] for r in out.reads] == list(range(1, 127))
    assert [r["as_of"] for r in out.reads] == [t.isoformat() for t in times[2:128]]


def test_DSL_T28_cache_prefix():
    reader = snap([FIRST, LATER]).reader
    assert run("sales", reader=reader, sids=("A",), at=AT+SEC).scores["A"] == 5
    initial = run("sales", reader=reader, sids=("A",))
    assert initial.receipt() == run("sales", reader=snap([FIRST]).reader, sids=("A",)).receipt()
    assert initial.scores["A"] == 8


def test_DSL_T29_cross_section_proof():
    first = replace(FIRST, clock=clock(AT - timedelta(hours=2)), value=1)
    second = replace(FIRST, sid="B", source_id="new", value=3)
    for diff in (-60, 1):
        t = AT + SEC * diff
        pair = [first, replace(second, clock=clock(t))]
        reader = Snapshot("r", ("B", "A"), pair, AT, Mode.HISTORY, {"sales"}).reader
        out = run("rank(sales)", reader=reader, sids=("A", "B"), pool_at=AT-timedelta(hours=3))
        if diff < 0:
            assert out.scores == {"A": .25, "B": .75}
            assert out.rows["A"].visible_at == t
        else:
            assert out.scores == {"A": .5, "B": None}
            assert out.rows["A"].reason == "NO_VARIATION"


def test_DSL_T30_exact_clock():
    for done, expected in [(AT + SEC*180, [0, 1]), (AT, [1, 0])]:
        published = AT - SEC*60 if done > AT else AT
        c = Clock(*([published]*8), done)
        rows = [Event("A", "8K", "chain", "item", c)]
        assert [event_bucket(rows, "A", t-DAY, t, Mode.FORWARD, complete=True)["n8k"]
                for t in (AT, AT+DAY)] == expected


def test_DSL_T31_dst():
    ny = ZoneInfo("America/New_York")
    for month, hour in ((1, 21), (6, 20)):
        at = datetime(2026, month, 12, 16, tzinfo=ny)
        out = run("ret", {"ret": [1]}, sessions=(at,))
        assert datetime.fromisoformat(out.reads[0]["as_of"]).hour == hour


def test_DSL_T32_denied_source():
    # A frozen grant is checked before any source can be contacted.
    expiry = datetime(2026, 4, 1, tzinfo=UTC)
    earlier, later = expiry-SEC, expiry+DAY
    limits = {"ret": expiry}
    out = run("ret", {"ret": [.1]}, sessions=(earlier,), field_expiry=limits)
    assert out.scores == {"A": .1}
    with pytest.raises(DslError, match="FIELD_DENIED"):
        run("ret", sids=("A",), sessions=(later,), field_expiry=limits,
            reader=lambda *_: pytest.fail("expired grant"))
    with pytest.raises(DslError, match="FIELD_DENIED"):
        run("sales", sids=("A",), reader=snap([FIRST]).reader, data_version="other")


def test_DSL_T33_membership():
    with pytest.raises(DslError, match="INPUT_BLOCK"):
        run("ret", reader=lambda *_: pytest.fail("not unique"), sids=("A", "A"))
    with pytest.raises(DslError, match="INPUT_BLOCK"):
        run("ret", reader=lambda *_: {}, sids=("A",))


def price(d, p):
    return Bar("A", date(2026, 4, d), p, p, p, p, 100, p, "tr")


def test_DSL_T34_adjustment_basis():
    prior = price(1, 2)
    current = price(2, 38)
    for prev in (replace(prior, adjusted=prior.close*20), price(1, 40)):
        assert price_change(prev, current) == pytest.approx(-.05, abs=1e-12)
    with pytest.raises(MarketError, match="ADJUSTMENT"):
        price_change(replace(prior, basis=None), current)


def test_DSL_T35_missing():
    first = run("rank(ret)", dict(ret=(None, None)))
    assert first.denominators["rank(ret)"] == 0
    assert list(first.scores.values()) == [None, None]
    other = run("rank(ret)", dict(ret=(.1, None)))
    assert other.denominators["rank(ret)"] == 1
    assert other.rows["A"].score == .5 and other.rows["A"].reason == "NO_VARIATION"


def test_DSL_T36_8k():
    e = Event("A", "8K", "c", "1", clock(AT))
    all_events = [e, replace(e, line="2"), replace(e, clock=clock(AT+SEC), sequence=1)]
    for t, ok, expected in [(AT, True, 1), (AT+SEC, True, 0), (AT+SEC, False, None)]:
        assert event_bucket(all_events, "A", t-SEC, t, Mode.HISTORY, complete=ok)["n8k"] == expected


def test_DSL_T37_no_text_and_scoring_delay():
    reject("rank(text_score)", "FIELD_DENIED")
    # A separate synthetic visibility probe cannot grant access to the DSL.
    t = AT + timedelta(minutes=10)
    r = Revision(("A",), 1, "probe", Clock(*([AT]*8), t), .25)
    assert Read(AT, t, Mode.FORWARD).select([r]) == {}
    assert Read(t, t, Mode.FORWARD).select([r])[("A",)] == r


def test_DSL_T38_signed_product():
    for expected in (-.8, -.2):
        # 3 valid trends and 5 valid volumes imply rank grid .1, .3, ... with
        # .8 or .2 from a two-way tie at the top or bottom.
        vols = [3, 3, 2, 1, 0] if expected == -.8 else [0, 0, 1, 2, 3]
        trends = [[r] + [0]*20 for r in [-.5, 0, .5, None, None]]
        out = run(EXAMPLES["M08"], dict(ret=trends, dvol=vols), sessions=schedule(21))
        assert out.scores["A"] == pytest.approx(expected, abs=1e-12)
