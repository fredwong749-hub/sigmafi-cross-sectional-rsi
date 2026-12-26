"""P00–P05 single-candidate synthetic acceptance run, evaluator-side only.

The CLI has no real-data or network mode. In particular, an evaluator receipt
is never a proposer response, a recommendation, or permission to mine.
"""
from __future__ import annotations

import argparse
from dataclasses import asdict, replace
from datetime import datetime, timedelta
import json
from pathlib import Path
from statistics import mean
from tempfile import TemporaryDirectory

from .dsl import GRAMMAR, REGISTRY, DslError, compile_expression, evaluate
from .execution import (Accrual, Terms, Window, allocation, batches, cost_ratio,
                        execute, funding, label, settle, sharpes)
from .fixtures import Fixture, NY, example_hypothesis, examples, hypothesis
from .inventory import ROOT, config
from .journal import Journal, Version, digest, validate
from .ledger import Rejected, Trial
from .market import MarketError, Mode, Read, read_universe
from .preflight import fingerprint
from .scoring import HORIZONS, cross_section, freeze, summarize

CAPITAL = 10_000_000.


def version(data, protocol=None):
    base = Version("synthetic-01", data.release, data.release + ":frozen", GRAMMAR, REGISTRY,
                   fingerprint(ROOT), "synthetic-vwap-broker-v1", "fixture-train-only",
                   data.release, "no-reference-book", "one-candidate", "diagnostic-only",
                   "no-feedback", "synthetic-fixed-price-1")
    if protocol is None:
        return base
    return replace(base, season_id="hc6-fixture-1", book_version="permuted-fixture-book-1",
                   family_id=digest(protocol), split_version="synthetic-2025-07/2026-07",
                   gate_version="P06a-fixture-1")


def _public_time(row):
    return row.clock.visible_at(Mode.HISTORY)


def _partition(snap, data, arm, purpose):
    if (snap.arm != arm or snap.release != data.release or snap.purpose != purpose
            or snap.members != data.members or snap.mode is not Mode.HISTORY):
        raise MarketError("SNAPSHOT_MISMATCH")
    return snap


def _conditions(data, batch, arm, closing=False):
    idx = (batch.exit if closing else batch.entry) - 1
    at = data.schedule.sessions[idx].end
    snap = _partition(data.conditions(batch, arm, closing=closing), data, arm, "execution")
    fields = {field: snap.read(field, idx, at) for field in snap.fields}
    terms, marks = {}, {}
    for sid in snap.members:
        if any(sid not in fields[k] for k in ("price", "adv", "sigma")):
            raise MarketError("MISSING_TERMS")
        marks[sid] = fields["price"][sid].value
        if marks[sid] <= 0:
            raise MarketError("INVALID_MARK")
        locate = fields.get("locate", {}).get(sid)
        fee = fields.get("fee", {}).get(sid)
        spread = fields.get("spread", {}).get(sid)
        recall = fields.get("recall", {}).get(sid)
        terms[sid] = Terms(fields["adv"][sid].value, fields["sigma"][sid].value,
                           spread.value if spread else None, at, fee=fee.value if fee else None,
                           available=locate.value if locate else None,
                           locate=locate.source_id if locate else None,
                           expires=locate.expires_at if locate else None,
                           recall=bool(recall and recall.value))
    return terms, marks


def _prepare(data, plan, batch, sign):
    """No outcome handle is passed to the DSL. Size at the prior frozen mark."""
    t, arm = batch.decision, plan.arm
    cal = data.schedule
    pool = read_universe(data.universe, t.date(), Read(t, t, Mode.HISTORY))
    if pool.version != data.release or pool.members != data.members:
        raise MarketError("POOL_MISMATCH")
    features = _partition(data.features(batch, arm, plan), data, arm, "feature")
    out = evaluate(plan, sids=pool.members, decision_at=t, ceiling=t,
                   sessions=tuple(s.end for s in cal.sessions[:batch.entry]),
                   reader=features.reader, pool_at=pool.clock.visible_at(Mode.HISTORY),
                   data_version=data.release, calendar_version=cal.version,
                   pool_version=pool.version, mode="history")
    terms, marks = _conditions(data, batch, arm)
    excluded = {s: "LOW_LIQUIDITY" for s, v in terms.items() if v.adv < 1_000_000}
    scores = freeze(t.date(), out.scores, sign=sign, core=pool.members,
                    excluded=excluded, expanded=None)
    # Fixture policy only. Current receipts have T1 and non-tradable T4 names.
    if any(1_000_000 <= v.adv < 20_000_000 for v in terms.values()):
        raise MarketError("TIER_SCALING_NOT_FROZEN")
    per_leg = .001 if data.small else .25
    ranks = scores.trade_percentile
    if not any(p >= .8 for p in ranks.values()) or not any(p < .2 for p in ranks.values()):
        raise MarketError("EMPTY_LEG")
    weights = allocation(ranks, dict.fromkeys(ranks, .10), long_budget=per_leg,
                         short_budget=per_leg)
    target = {s: CAPITAL * weights.get(s, 0.) / marks[s] for s in pool.members}
    lock = dict(decision=t.isoformat(), universe=pool.version, direction=sign, factor=out.receipt(),
                oriented=dict(scores.oriented), excluded=excluded, marks=marks,
                trade_percentile=dict(ranks), target=target)
    return lock, scores, terms


def _prices(snapshot, data, index):
    end = data.schedule.sessions[index].end
    rows = snapshot.read("vwap", index, min(end, data.boundary))
    if set(rows) != set(data.members) or end >= data.boundary:
        raise MarketError("WINDOW_UNAVAILABLE")
    return {s: Window(r.value, _public_time(r), end_at=end) for s, r in rows.items()}


def _orders(data, batch, book, target, terms, entry, nav, cfg):
    # The request is independent of the VWAP. Window limits apply at fill.
    return {sid: execute(None if book is None else book.get(sid, 0.), target[sid],
                         entry[sid], terms[sid], order_at=batch.start, nav=nav,
                         first=book is None, impact_y=cfg["costs.impact_y"],
                         borrow_ban=cfg["costs.borrow_fee_annual_ban"], max_weight=.10)
            for sid in data.members}


def _fee_schedule(batch, cal, fills):
    # Fixed broker collateral values in this fixture, including Saturday/Sunday.
    start, end = cal.sessions[batch.entry].day, cal.sessions[batch.exit].day
    shorts = {k: -f.end*f.window.price for k, f in fills.items() if f.end < 0}
    rates = {k: fills[k].terms.fee for k in shorts}
    charged = [Accrual(start+timedelta(days=i), -1000., .036, shorts, rates,
                       cal.sessions[batch.exit].end) for i in range((end-start).days)]
    return funding(start, end, charged, cash_basis=360)


def _labels(data, batch, arm, windows, entry):
    cash = _partition(data.distributions(batch, arm), data, arm, "outcome")
    labels, eligible, exits = {}, {}, {}
    for h in HORIZONS:
        k = batch.entry + h
        end = data.schedule.sessions[k].end
        if end >= data.boundary:
            continue
        exits[h] = _prices(windows, data, k)
        dividends = cash.read("dividend", k, data.boundary - timedelta(microseconds=1))
        labels[h] = {}
        for s in data.members:
            row = dividends.get(s)
            labels[h][s] = label(entry[s], exits[h][s], horizon_end=end,
                                 action_at=_public_time(row) if row else None,
                                 cash=row.value if row else None)
        eligible[h] = {s: x.before(data.boundary) for s, x in labels[h].items()}
    return labels, eligible, exits


def _serialize(value):
    # Stable wire format, also used by replay.
    def default(obj):
        if isinstance(obj, datetime):
            return obj.isoformat()
        raise TypeError(type(obj).__name__)
    return json.loads(json.dumps(value, default=default, allow_nan=False))


def _run(data, plan, sign, *, cascade=False):
    cfg = config()
    cal, h, arm = data.schedule, cfg["horizon_days"], plan.arm
    schedule = batches(cal, horizon=h)
    if not schedule or any(a.exit != b.entry for a, b in zip(schedule, schedule[1:])):
        raise MarketError("NONCONTIGUOUS_CAPITAL")
    if any(b.decision.astimezone(NY).weekday() != 4 or
           b.decision.astimezone(NY).strftime("%H:%M:%S") != "16:00:00"
           for b in schedule):
        raise MarketError("NON_WEEKLY_CUTOFF")
    # Freeze ALL target shares before any outcome or post-decision tape read.
    prepared = [_prepare(data, plan, b, sign) for b in schedule]
    locks = [digest(_serialize(x[0])) for x in prepared]
    # Freeze the synthetic comparator before reading any labels. The control
    # arm always runs the full evaluation, including when training IC is poor.
    screen = None
    if cascade and arm == "main":
        from .reference import reference
        screen = reference([lock for lock, _, _ in prepared])
        if screen["status"] == "REJECT":
            return dict(state="EARLY_STOP", reason="BOOK_CORRELATION", reference=screen,
                        training_scores=[x[0]["oriented"] for x in prepared],
                        lock_hashes=locks, weeks=[], validation_label=None)

    prior_mark = None
    tables, inputs = {}, []
    for batch, (_, scores, _) in zip(schedule, prepared):
        tape = _partition(data.windows(batch, arm), data, arm, "execution")
        entry = _prices(tape, data, batch.entry)
        if prior_mark is not None and prior_mark != entry:
            raise MarketError("PRICE_CHAIN_BREAK")
        labels, eligible, exits = _labels(data, batch, arm, tape, entry)
        if h not in labels:
            raise MarketError("PRIMARY_HORIZON_PENDING")
        prior_mark = exits[h]
        tables[scores.day] = cross_section(scores, eligible, min_names=2 if data.small else 20)
        inputs.append((entry, labels[h], eligible[h]))
    if cascade and arm == "main" and not data.small:
        diag = summarize(tables, cfg)["research"][h]
        if diag["n"] == len(schedule) and False in diag["diagnostic"].values():
            return _serialize(dict(state="EARLY_STOP", reason="IC_SCREEN", reference=screen,
                                   training_scores=[x[0]["oriented"] for x in prepared],
                                   lock_hashes=locks, weeks=[], screen=diag, validation_label=None))

    nav, book = CAPITAL, None
    weeks, panels = [], []
    pending, gaps = False, False
    close = None
    for i, (batch, (lock, scores, terms)) in enumerate(zip(schedule, prepared)):
        entry, primary, eligible = inputs[i]
        fills = _orders(data, cal.sessions[batch.entry], book, lock["target"], terms, entry, nav, cfg)
        w = settle(fills, primary, nav=nav, previous=book, boundary=data.boundary,
                   **_fee_schedule(batch, cal, fills))
        gaps |= any(f.gap > 1e-8 for f in fills.values())
        pending |= any(x is None for x in eligible.values())
        panels.append(dict(lock=lock, lock_hash=locks[i], sample=tables[scores.day],
                           fills={s: asdict(f) for s, f in fills.items()},
                           labels={s: asdict(y) for s, y in primary.items()},
                           entry=batch.entry, exit=batch.exit, settlement=asdict(w)))
        weeks.append(w)
        if w.end_nav is None:
            pending = True
            break  # do not restart from flat after a failed mark
        nav, book = w.end_nav, w.next_positions
    if weeks[-1].end_nav is not None:
        close_terms, _ = _conditions(data, schedule[-1], arm, closing=True)
        orders = _orders(data, cal.sessions[schedule[-1].exit], book, dict.fromkeys(data.members, 0.),
                         close_terms, prior_mark, nav, cfg)
        if any(f.end for f in orders.values()):
            raise MarketError("UNLIQUIDATED")
        # Closing costs belong to the last week, not an extra flat week.
        final = settle(orders, {}, nav=nav, financing=0., financing_at=cal.sessions[schedule[-1].exit].end,
                       borrow={}, borrow_at=None, previous=book, boundary=data.boundary)
        close = dict(fills={s: asdict(f) for s, f in orders.items()}, settlement=asdict(final))
        last = weeks[-1]
        initial = next(iter(fills.values())).nav
        weeks[-1] = replace(last, end_nav=final.end_nav, costs=last.costs+final.costs,
                            trading=last.trading+final.trading,
                            net_return=final.end_nav/initial-1,
                            turnover=last.turnover+final.turnover,
                            target_turnover=last.target_turnover+final.target_turnover,
                            next_positions=final.next_positions)
    sw, sa = sharpes(weeks, [0.]*len(weeks))
    share = cost_ratio(weeks)
    cap = cfg["portfolio.cost_share_of_gross_max"]
    limit = cfg["portfolio.weekly_one_way_turnover_max"]
    state = "PENDING" if pending else "FILL_GAP" if gaps else "DIAGNOSTIC"
    return _serialize(dict(state=state, release=data.release, min_names=2 if data.small else 20,
                     panels=panels, liquidation=close, weeks=[asdict(w) for w in weeks],
                     diagnostics=summarize(tables, cfg), cost_share=share,
                     cost_pass=share is not None and share < cap,
                     cost_reason="COST_EATEN" if share is not None and share > cap else None,
                     turnover_checks={k: mean(getattr(w, k) for w in weeks) < limit
                                      for k in ("turnover", "target_turnover")},
                     weekly_sharpe=sw, annual_sharpe=sa, end_nav=weeks[-1].end_nav,
                     promotion="INSUFFICIENT_EVIDENCE", validation_label=None))


def run_candidate(path, data, *, arm, request, proposal, generation=1, protocol=None):
    """Private evaluator API. Restricted to a versioned synthetic panel.

    Rejections never call the outcome reader. NEW charged attempts that fail
    still leave an immutable receipt. Exact retries cannot evaluate again.
    """
    if type(data) is not Fixture or data.name == "validation":
        raise Rejected("synthetic fixtures only")
    frozen = version(data, protocol)
    book = Journal(path, frozen, {"fixture": 1_000_000})
    try:
        validate(proposal)
        if (proposal["failure_refs"] != hypothesis(arm)["failure_refs"]
                and not any(x["expression"] == proposal["expression"] and
                            proposal["failure_refs"] == example_hypothesis(arm, k)["failure_refs"]
                            for k, x in examples().items())):
            raise Rejected("unregistered failure reference")
        plan = compile_expression(proposal["expression"], arm=arm,
                                  allowed=data.allowed)
    except (DslError, Rejected) as exc:
        reason = exc.code if isinstance(exc, DslError) else "REGISTRATION"
        book.prescreen(Trial(request, arm, "train", generation, digest(proposal)), reason)
        return dict(state="PRESCREEN", reason=reason, authorizes_mining=False)
    trial = Trial(request, arm, "train", generation, plan.identity, proposal["expected_sign"])
    ticket = book.admit(trial, plan, proposal, account="fixture", micros=100)
    if ticket.fresh:
        try:
            report = _run(data, plan, trial.direction, cascade=protocol is not None)
            if version(data, protocol) != frozen:
                raise MarketError("BUILD_CHANGED")
        except MarketError as exc:
            report = dict(state="BLOCKED", reason=str(exc))
        except Exception:
            book.finish(trial, ticket, {"state": "ENGINE_ERROR"})
            raise
        book.finish(trial, ticket, report)
    return dict(book.replay(trial), trial_id=ticket.trial, version_id=book.version,
                authorizes_mining=False)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--fixture", choices=("v06", "settled", "panel", "expensive"), default="panel")
    p.add_argument("--example", choices=sorted(examples()), default="V06")
    p.add_argument("--arm", choices=("main", "control"), default="main")
    p.add_argument("--journal", type=Path, help="new SQLite file per frozen version, outside git")
    p.add_argument("--request", default="demo-1")
    p.add_argument("--full", action="store_true", help="private diagnostic JSON, never model input")
    args = p.parse_args(argv)
    with TemporaryDirectory() as tmp:
        data = Fixture(args.fixture)
        result = run_candidate(args.journal or Path(tmp)/"fixture.db", data, arm=args.arm,
                               request=args.request, proposal=example_hypothesis(args.arm, args.example))
        if not args.full:
            keys = ("trial_id", "state", "reason", "release", "promotion", "end_nav",
                    "cost_share", "cost_pass", "cost_reason", "authorizes_mining")
            brief = {k: result[k] for k in keys if k in result}
            if "diagnostics" in result:
                brief["weeks"] = len(result["weeks"])
                brief["research_ic"] = {k: result["diagnostics"]["research"]["5"][k]
                                        for k in ("sequence", "mean", "icir", "t_nw")}
            result = brief
        result["example"] = args.example
        print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))
        return 0 if result["state"] == "DIAGNOSTIC" else 2


if __name__ == "__main__":
    raise SystemExit(main())
