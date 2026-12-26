"""Synthetic P07 runner. No model calls, external data, or live promotion.

One registered round per arm for integration testing only. The ordering and
validation protocol are the HC6 proposal. The production choices remain open.
"""
from __future__ import annotations

import argparse
from dataclasses import asdict, replace
from math import erfc, fsum, sqrt
import json
from pathlib import Path
from statistics import mean
from tempfile import TemporaryDirectory

from .dsl import compile_expression
from .execution import batches
from .fixtures import Fixture, example_hypothesis
from .gates import Evidence, PENALTIES, archive, bonferroni, judge
from .inference import (batch_receipt, benchmark_ir, bh_receipt,
                        nw_receipt, overlap_mask)
from .inventory import config
from .journal import Journal, digest
from .ledger import Rejected, Trial
from .lifecycle import Lifecycle
from .reference import reference
from .single import _run, run_candidate, version

SCENARIOS = {
    "planted": ("planted", ("V06",)),
    "cohort": ("planted", ("V06", "V01", "M05")),
    "weak": ("panel", ("V06",)),
    "no-leg": ("planted", ("V04",)),
    "pending": ("v06", ("V06",)),
    "gap": ("settled", ("V06",)),
    "cost": ("expensive", ("V06",)),
    "unsent": ("planted", ("V06",)),
}


def _protocol(scenario, data, names):
    days = [d.date().isoformat() for d in data.schedule.decisions]
    base = [(-1.)**i * .0001 for i in range(len(days))]
    pin = digest(["synthetic-active-1", days, base])
    return dict(version="HC6-integration-1", names=list(names), calendar=days,
                validation_rounds=[] if scenario == "unsent" else [1],
                validation_rule="reserved synthetic 2026 window, complete weekly training gates except batch",
                blocks=2, embargo=0, registered_effective=None,
                net_benchmark=base, benchmark_digest=pin, k=2., epsilon=.001,
                empty_floor=0., penalties={k: .001 for k in PENALTIES},
                turnover_basis="target", sharpe_unit="weekly")


def _measure(report):
    """Aggregate dollars, not averages of weekly cost ratios."""
    weeks = report["weeks"]
    stats = report["diagnostics"]["research"]["5"]
    short_fills = [f for panel in report["panels"] for f in panel["fills"].values()
                   if f["end"] < min(0., f["old"])]
    located = all(f["terms"]["locate"] and f["terms"]["available"] is not None
                  and f["terms"]["fee"] is not None for f in short_fills)
    ok = report["state"] == "DIAGNOSTIC"
    return Evidence(mean_ic=stats["mean"], icir=stats["icir"], t_nw=stats["t_nw"],
                    sharpe=report["weekly_sharpe"], sharpe_unit="weekly",
                    turnover=mean(w["target_turnover"] for w in weeks), turnover_basis="target",
                    gross=fsum(w["gross_pnl"] for w in weeks),
                    costs=fsum(w["costs"] for w in weeks), no_hard_failure=ok,
                    execution_ok=ok and report["liquidation"] is not None,
                    borrow_ok=located, data_ok=True if stats["n"] == len(weeks) else None)


def _local(protocol, plan, report):
    """Training only. A local eligibility decision never implies a final S."""
    state = report["state"]
    if state != "DIAGNOSTIC":
        if state == "BLOCKED" and report["reason"] in ("EMPTY_LEG", "UNLIQUIDATED"):
            local = "UNTRADEABLE"
        else:
            local = {"FILL_GAP": "UNTRADEABLE", "EARLY_STOP": "EARLY_STOP",
                     "ENGINE_ERROR": "ENGINE_ERROR"}.get(state, "INCOMPLETE")
        return dict(state=local, evidence={"source": state, "reason": report.get("reason")})
    e = _measure(report)
    gates = judge(e, "round")
    series = report["diagnostics"]["research"]["5"]["sequence"]
    nw = nw_receipt(series, config()["ic.newey_west_lags"])
    locks = [p["lock"] for p in report["panels"]]
    book = reference(locks)
    days = [p["decision"][:10] for p in locks]
    if days != protocol["calendar"]:
        raise Rejected("unexpected weekly calendar")
    net = dict(zip(days, [w["net_return"] for w in report["weeks"]], strict=True))
    active = benchmark_ir(days, net, dict(zip(days, protocol["net_benchmark"], strict=True)),
                          benchmark_id="synthetic-active-1", expected_digest=protocol["benchmark_digest"],
                          lags=config()["ic.newey_west_lags"], k=protocol["k"])
    entry = archive(arm=plan.arm, island=plan.island, turnover=e.turnover, correlation=book["maximum"],
                    lcb=active["lcb"], penalties=protocol["penalties"], epsilon=protocol["epsilon"],
                    incumbent=None, empty_floor=protocol["empty_floor"],
                    hard_clear=e.no_hard_failure and report["cost_pass"] and e.borrow_ok)
    state = gates["status"]
    if state == "ELIGIBLE":
        if book["status"] != "PASS":
            state = book["status"]
        elif entry["status"] == "INCOMPLETE":
            state = "INCOMPLETE"
        elif plan.arm == "control" and not entry["beats_control"]:
            state = "REJECT"
    return dict(state=state, fitness=entry["fitness"],
                entered=entry["entered"] and state in ("ELIGIBLE", "REJECT"),
                evidence=dict(measured=asdict(e), annual_sharpe=report["annual_sharpe"],
                              gates=gates, nw=nw, reference=book,
                              active=active, archive=entry))


def _validation(data, plan, direction):
    """A separate, exclusively synthetic validation schedule. No holdout."""
    fresh = Fixture("validation")
    if data.boundary >= fresh.schedule.decisions[0]:
        raise Rejected("overlapping horizons")
    report = _run(fresh, plan, direction)
    if report["state"] != "DIAGNOSTIC":
        return None
    result = judge(_measure(report), "round")["status"]
    return {"ELIGIBLE": True, "REJECT": False}.get(result)


def _batch(data, protocol, jobs):
    """Missing and early-stopped columns remain in the planned denominator."""
    cfg = config()
    ids = [job["plan"].identity for job in jobs.values()]
    schedule = batches(data.schedule)
    weekly, p_values, underflow = {}, {}, []
    for job in jobs.values():
        key = job["plan"].identity
        r = job["report"]
        p_values[key] = None
        if r["state"] == "DIAGNOSTIC":
            weekly[key] = [w["net_return"] for w in r["weeks"]]  # fixture cash benchmark = 0
            t = r["diagnostics"]["research"]["5"]["t_nw"]
            if t is not None:
                # Exploratory normal approximation only. Avoid cancellation in
                # the tail. Float underflow cannot be evidence of an exact zero.
                p_values[key] = erfc(abs(t)/sqrt(2)) or None
                if p_values[key] is None:
                    underflow.append(key)
    overlap = overlap_mask([(b.entry, b.exit) for b in schedule], embargo=protocol["embargo"])
    matrix = batch_receipt(ids, weekly, n_weeks=len(schedule), blocks=protocol["blocks"],
                           overlaps=overlap, effective=protocol["registered_effective"],
                           approved=False)
    bh = bh_receipt(ids, p_values, q=cfg["multiple_testing.fdr_q"], approved=False)
    return dict(matrix=matrix, bh=bh, raw_p=p_values, p_underflow=underflow)


def _finish(job, evidence):
    local = job["local"]
    state = local["state"]
    if state != "ELIGIBLE":
        status = {"REJECT": "REJECT", "EARLY_STOP": "REJECT", "UNRESOLVED": "UNRESOLVED",
                  "UNTRADEABLE": "REJECT"}.get(state, "INCOMPLETE")
        return status, None, {"reason": state}
    matrix, bh = evidence["matrix"], evidence["bh"]
    ast = job["plan"].identity
    d = local["evidence"]
    # The unsigned matrix and exploratory BH cannot qualify a candidate.
    facts = replace(Evidence(**d["measured"]), matrix_verified=matrix["eligible"],
                    family_verified=bh["reason"] is None,
                    dsr=(matrix["dsr"] or {}).get(ast) if matrix["eligible"] else None,
                    pbo=matrix["pbo"] if matrix["eligible"] else None)
    gate = judge(facts, "train")
    return gate["status"], d["reference"]["status"] == "PASS", gate


def run(path, scenario="planted", arm="main"):
    """Replay one pinned synthetic scenario. Use a different DB for another plan."""
    dataset, names = SCENARIOS[scenario]
    data = Fixture(dataset)
    protocol = _protocol(scenario, data, names)
    frozen = version(data, protocol)
    store = Journal(path, frozen, {"fixture": 1_000_000})
    life = Lifecycle(store, arm, tuple(protocol["validation_rounds"]), validation_micros=100)
    jobs = {}
    for name in names:
        prop = example_hypothesis(arm, name)
        plan = compile_expression(prop["expression"], arm=arm, allowed=data.allowed)
        trial = Trial(name, arm, "train", 1, plan.identity, prop["expected_sign"])
        report = run_candidate(path, data, arm=arm, request=name, proposal=prop, protocol=protocol)
        if report.get("version_id") != store.version or report["state"] == "IN_FLIGHT":
            raise Rejected("missing complete training receipt")
        chosen = _local(protocol, plan, report)
        jobs[name] = dict(plan=plan, trial=trial, report=report, local=chosen)

    # Only one elite per occupied cell in this round. No multi-round P08 state.
    occupied = set()
    for job in sorted(jobs.values(), key=lambda j: (
            -(j["local"].get("fitness") or 0.), j["plan"].identity)):
        local = job["local"]
        if local.get("entered"):
            cell = tuple(local["evidence"]["archive"]["cell"])
            local["entered"] = cell not in occupied
            occupied.add(cell)
        life.record(job["trial"], **local)
    rank = life.rank(1)
    seal = life.seal()
    batch = _batch(data, protocol, jobs)
    choices = {}
    for name, job in jobs.items():
        t = job["trial"]
        if rank["selected"] == name:
            life.validate(t, lambda: _validation(data, job["plan"], t.direction))
        training, correlation, evidence = _finish(job, batch)
        final = life.settle(t, training=training, correlation_ok=correlation,
                            evidence=dict(gates=evidence, batch_digest=digest(batch)))
        choices[name] = dict(local=job["local"], final=final)
    if version(data, protocol) != frozen:
        raise Rejected("build changed during replay")
    charged = store.audit()["charged"]
    counters = life.summary()
    if not batch["matrix"]["eligible"] or batch["bh"]["reason"] is not None:
        counters.update(S=None, H=None)
    return dict(scenario=scenario, arm=arm, build=frozen.evaluator_version,
                protocol=protocol, rank=rank, seal=seal, candidates=choices,
                batch=batch, counters=counters, charged=charged,
                bonferroni=bonferroni(charged), authorizes_mining=False)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--scenario", choices=tuple(SCENARIOS), default="planted")
    p.add_argument("--arm", choices=("main", "control"), default="main")
    p.add_argument("--journal", type=Path)
    p.add_argument("--full", action="store_true")
    args = p.parse_args(argv)
    with TemporaryDirectory() as tmp:
        out = run(args.journal or Path(tmp)/"pipeline.sqlite", args.scenario, args.arm)
    if not args.full:
        out = {**{k: out[k] for k in ("scenario", "arm", "charged", "counters", "authorizes_mining")},
               "selected": out["rank"]["selected"], "batch_issues": out["batch"]["matrix"]["reasons"],
               "states": {k: [v["local"]["state"], v["final"]["state"]]
                          for k, v in out["candidates"].items()}}
    print(json.dumps(out, ensure_ascii=False, allow_nan=False, indent=2))
    return 0  # successful fixture replay only, never an approval


if __name__ == "__main__":
    raise SystemExit(main())
