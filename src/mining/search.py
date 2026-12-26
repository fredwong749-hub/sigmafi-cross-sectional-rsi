"""P08a. Synthetic HC6 schedule with paid P07 evaluations and deterministic replay.

Only the evaluator holds the journal, training evidence and scheduler. The
mutation fixture receives a parent expression, island and random key. No
real provider, holdout, model or trading capability is exposed here.
"""
from __future__ import annotations

import argparse
from collections import Counter
from dataclasses import asdict, replace
from itertools import combinations
import json
from pathlib import Path
from statistics import mean
from tempfile import TemporaryDirectory

from .archive import Archive
from .bandit import Bandit
from .calibration_rules import check_quota
from .controls import rank_ic
from .dormant import Dormant
from .dsl import compile_expression, DslError, FIELDS
from .fixtures import Fixture, example_hypothesis
from .gates import bonferroni
from .journal import Journal, digest, encoded
from .ledger import Rejected, Trial
from .lifecycle import Lifecycle
from .market import MarketError
from .pipeline import _local, _protocol, _validation
from .search_types import Candidate, ISLANDS
from .single import _run, version


SEEDS = {"value": "V06", "momentum": "M05", "event": "E04"}


def _mutations(parent):
    """One-edit synthetic grammar. A child is also compiled as a standalone root."""
    expr = parent.canonical
    # Edit the same ordered tree that is hashed and proven in the ledger.
    parent = compile_expression(expr, parent.arm)
    variants = [f"{op}({expr})" for op in ("neg", "rank", "zscore")]
    variants.append(f"neutral({expr},industry)")
    for field, spec in FIELDS.items():
        if not spec.island or (parent.arm == "main" and spec.island != parent.island):
            continue
        for op in ("add", "sub"):
            for transform in ("rank", "zscore"):
                variants.append(f"{op}({expr},{transform}({field}))")
        for old in parent.fields:
            if old != "industry":
                variants.append(expr.replace(old, field))
    # Near the depth limit also allow deleting one wrapper/term.
    variants.extend(arg.render() for arg in parent.tree.args if arg.args)
    choices = {}
    for source in variants:
        try:
            p = compile_expression(source, parent.arm, parents=(parent,), operation="mutation")
        except DslError:
            continue
        if parent.arm == "control" or p.island == parent.island:
            choices[p.identity] = p
    if not choices:
        raise Rejected("one-edit fixture exhausted")
    return choices


def _hypothesis(arm, plan, parent):
    h = example_hypothesis(arm, SEEDS[plan.island])
    if parent is not None:
        h.update(expression=plan.original,
                 mechanism=f"Synthetic sensitivity test of {parent.canonical} under one DSL edit",
                 expected_correlation=dict(against=parent.identity, lo=-1., hi=1.),
                 failure_refs=[dict(id=f"fixture:{arm}:mutation", difference=plan.canonical)])
    return h


def _checkpoint(db, arm, g, kind, data):
    """An interrupted batch may resume only on its exact frozen schedule."""
    scope = Trial(f"search:{g}", arm, "train", g, "plan")
    with db._transaction() as (conn, _):
        if conn.execute("SELECT 1 FROM events WHERE kind IN ('stop','dollar_stop')").fetchone():
            raise Rejected("season halted")
        prior = db._event(conn, scope, kind)
        if prior is None:
            db._log(conn, scope, kind, data)
        elif (prior["version_id"] != db.version or prior["payload_ref"] != digest(data)
              or encoded(prior["data"]) != encoded(data)):
            raise Rejected("search replay diverged")


def _tokens(plan):
    return tuple(n.name for n in plan.tree.walk())


def _receipt(plan, request, local, report):
    """An economic rejection may still be a parent. Never admit missing evidence."""
    if report["state"] != "DIAGNOSTIC" or not report["cost_pass"]:
        return None
    d = local["evidence"]
    m = d["measured"]
    if (not all(m[k] is True for k in ("no_hard_failure", "borrow_ok", "data_ok", "execution_ok"))
            or local["state"] not in ("ELIGIBLE", "REJECT")
            or d["reference"]["maximum"] is None or local["fitness"] is None):
        return None
    return Candidate(request, plan.identity, plan.island, local["fitness"],
                     d["active"]["lcb"], d["active"]["ir"], m["turnover"],
                     d["reference"]["maximum"], len(_tokens(plan)),
                     local["state"] == "ELIGIBLE", _tokens(plan))


def _profile(report):
    if report["state"] == "EARLY_STOP":
        return report["training_scores"]
    return [p["lock"]["oriented"] for p in report.get("panels", [])]


def _rho(left, right):
    """Frozen-book convention: signed rank correlation, then aggregate across weeks."""
    if len(left) != 7 or len(right) != 7:
        raise Rejected("incomplete weekly pair")
    weekly = []
    for a, b in zip(left, right, strict=True):
        if a.keys() != b.keys():
            raise Rejected("inconsistent synthetic membership")
        keys = sorted(s for s in a if a[s] is not None and b[s] is not None)
        weekly.append(rank_ic([a[s] for s in keys], [b[s] for s in keys]))
    return mean(weekly)


def _signature(profile):
    """Diagnostic only: exact weekly weak order including ties and missingness."""
    weeks = []
    for row in profile:
        ordered = sorted({v for v in row.values() if v is not None})
        rank = {v: i for i, v in enumerate(ordered)}
        weeks.append([(s, rank.get(row[s])) for s in sorted(row)])
    return digest(weeks)


class _Path:
    def __init__(self, arm, policy):
        self.arm = arm
        self.policy = policy
        self.seeds = {i: compile_expression(example_hypothesis(arm, name)["expression"], arm)
                      for i, name in SEEDS.items() if arm == "main" or i == "value"}
        self.plans = {p.identity: p for p in self.seeds.values()}
        self.first = {}
        self.scores = {}
        self.trace = []
        self.ranks = Counter()
        if arm == "main":
            self.archive = Archive(epsilon=policy["epsilon"], empty_floor=policy["empty_floor"])
            self.bandit = Bandit(branch="hc6", seed=policy["seed"], scale=policy["scale"])
            self.stagnant = dict.fromkeys(ISLANDS, 0)
            self.reset = set()
        else:
            self.control = None

    def schedule(self, g):
        allocation = self.bandit.allocate(g) if self.arm == "main" else dict(quota={"control": 12})
        slots, jobs, menus, used = {}, {}, {}, set()
        for island, count in allocation["quota"].items():
            seed = self.seeds[island if self.arm == "main" else "value"]
            n = count - int(g == 1)
            if self.arm == "main":
                key = int(digest([self.policy["seed"], g, island]), 16)
                parents = self.archive.parents(island, (seed.identity,), n,
                                               seed=key, reset=island in self.reset)
            else:
                parents = [seed.identity if g == 1 else self.control.proposer_view()] * n
            if g == 1:
                parents.insert(0, None)  # charge each frozen seed once
            for identity in parents:
                name = f"g{g:02}-s{len(slots)+1:02}"
                parent = self.plans.get(identity)
                lineage = None
                if identity is None:
                    plan = seed
                else:
                    if identity not in menus:
                        menus[identity] = _mutations(parent)
                    choices = menus[identity]
                    # Only previously proposed identities, never performance, break draft repeats.
                    pick = min(choices, key=lambda k: (k in used, k in self.first,
                               digest([self.policy["seed"], self.arm, name, identity, k])))
                    plan = choices[pick]
                    lineage = dict(identity=identity, expression=parent.canonical,
                                   request=self.first.get(identity))
                h = _hypothesis(self.arm, plan, parent)
                root = compile_expression(plan.original, self.arm)
                used.add(root.identity)
                trial = Trial(name, self.arm, "train", g, root.identity, h["expected_sign"])
                slots[name] = dict(identity=root.identity, parent=lineage, island=root.island,
                                   hypothesis=digest(h), expression=root.original)
                jobs[name] = trial, root, h
        return dict(allocation=allocation, slots=slots), jobs

    def advance(self, g, rows):
        if self.arm == "control":
            if g == 1:
                anchor = next((x for x in rows if x.identity == self.seeds["value"].identity), None)
                if anchor is None or not anchor.eligible:
                    raise Rejected("missing paid control baseline")
                self.control = Dormant("hc6", self.policy["epsilon"], anchor)
            refs = [self.control.seed, self.control.incumbent, self.control.parent, *self.control.pool]
            keys = sorted({r.identity for r in [*refs, *rows]})
            pairs = {(a, b): _rho(self.scores[a], self.scores[b]) for a, b in combinations(keys, 2)}
            self.control, event = self.control.step(rows, pairwise=pairs)
            return dict(control=event, state=digest(asdict(self.control))), set()

        winners = self.archive.update(rows)
        update = self.bandit.update(g, winners)
        accepted = {c.request for c, _ in winners}
        self.reset = set()
        restart = {}
        for island in ISLANDS:
            changed = any(c.island == island for c, _ in winners)
            count = 0 if changed else self.stagnant[island] + 1
            key = self.seeds[island].identity
            corr = {r.request: abs(_rho(self.scores[key], self.scores[r.identity]))
                    for r in rows if r.island == island and r.identity != key}
            if count >= 30 or any(v > .85 for v in corr.values()):
                self.reset.add(island)
            self.stagnant[island] = 0 if island in self.reset else count
            restart[island] = dict(seed_correlations=corr, no_acceptances=count,
                                   restart=island in self.reset)
        archive = self.archive.snapshot()
        return dict(update=update, restart=restart, active=archive["active"],
                    cells=len(archive["cells"]), state=digest([archive, self.bandit.snapshot(),
                    sorted(self.reset), self.stagnant])), accepted


def _paid(db, data, policy, trial, plan, hypothesis):
    ticket = db.admit(trial, plan, hypothesis, account="fixture", micros=100)
    if ticket.fresh:
        try:
            report = _run(data, plan, trial.direction, cascade=True)
        except MarketError as exc:
            report = dict(state="BLOCKED", reason=str(exc))
        except Exception:
            db.finish(trial, ticket, {"state": "ENGINE_ERROR"})
            raise
        db.finish(trial, ticket, report)
    report = db.replay(trial)
    if report["state"] in ("IN_FLIGHT", "ENGINE_ERROR"):
        raise Rejected("uncertain training attempt")
    local = _local(policy, plan, report)
    return local, _receipt(plan, trial.request, local, report), _profile(report)


def _check_plan(arm, g, plan, jobs):
    """Check the entire batch before charging its first slot."""
    quota = plan["allocation"]["quota"]
    slots = plan["slots"]
    if arm == "main":
        if set(quota) != set(ISLANDS):
            raise Rejected("unexpected island")
        check_quota(list(quota.values()))
        if Counter(root.island for _, root, _ in jobs.values()) != quota:
            raise Rejected("wrong island allocation")
    elif quota != {"control": 12}:
        raise Rejected("wrong control allocation")
    expected = [f"g{g:02}-s{i+1:02}" for i in range(sum(quota.values()))]
    if list(slots) != expected or list(jobs) != expected:
        raise Rejected("incomplete or reordered schedule")
    for name, (t, root, h) in jobs.items():
        slot = slots[name]
        if (root.arm != arm or t != Trial(name, arm, "train", g, root.identity, 1)
                or slot["island"] != root.island or slot["identity"] != root.identity
                or slot["hypothesis"] != digest(h) or slot["expression"] != root.original):
            raise Rejected("slot does not match training job")


def _round(path, life, data, g):
    db = life.journal
    plan, jobs = path.schedule(g)
    _check_plan(path.arm, g, plan, jobs)
    _checkpoint(db, path.arm, g, "search_plan", plan)
    locals_by_id, rows = {}, []
    for request, (trial, root, h) in jobs.items():
        local, receipt, profile = _paid(db, data, path.policy, trial, root, h)
        if root.identity in path.first:
            # The repeated evaluation is still paid. No fresh nomination or reward.
            local["evidence"]["repeat_of"] = path.first[root.identity]
            if local["state"] == "ELIGIBLE":
                local["state"] = "DUPLICATE"
        else:
            path.first[root.identity] = request
            path.plans[root.identity] = root
            if receipt or any(root.identity == p.identity for p in path.seeds.values()):
                path.scores[root.identity] = profile
            if receipt:
                path.ranks[_signature(profile)] += 1
                rows.append(receipt)
        locals_by_id[request] = local

    event, entered = path.advance(g, rows)
    for request, (trial, _, _) in jobs.items():
        local = locals_by_id[request]
        d = local["evidence"]
        if "archive" in d:
            d["floor_comparison"] = d.pop("archive")
        if (path.arm == "control" and local["state"] == "ELIGIBLE"
                and event["control"]["accepted"] != request):
            local["state"] = "NOT_IMPROVED"
            d["control_hurdle"] = event["control"]["hurdle"]
        local["entered"] = request in entered
        life.record(trial, **local)
    rank = life.rank(g)
    if set(rank["ordered"]) != {k for k, v in locals_by_id.items() if v["state"] == "ELIGIBLE"}:
        raise Rejected("ranking mismatch")
    event.update(generation=g, schedule=digest(plan), quota=plan["allocation"]["quota"],
                 moved=plan["allocation"].get("moved"), fixed=plan["allocation"].get("fixed"),
                 measured=len(rows), entered=sorted(entered), selected=rank["selected"],
                 decisions=dict(Counter(v["state"] for v in locals_by_id.values())),
                 dispositions=rank["disposition_refs"])
    _checkpoint(db, path.arm, g, "search_close", event)
    path.trace.append(event)
    return {k: (trial, root, locals_by_id[k]["state"]) for k, (trial, root, _) in jobs.items()}


def _settle(life, data, jobs, trace):
    seal = life.seal()
    if seal["D"] != len(jobs):
        raise Rejected("unplanned trial count")
    nominated = trace[-1]["selected"]
    validation = None
    if nominated:
        trial, plan, _ = jobs[nominated]
        validation = life.validate(trial, lambda: _validation(data, plan, trial.direction))
    # No signed family protocol / effective count. No fallback to a winner-only matrix.
    for trial, _, state in jobs.values():
        verdict = {"REJECT": "REJECT", "UNTRADEABLE": "REJECT",
                   "EARLY_STOP": "REJECT", "UNRESOLVED": "UNRESOLVED"}.get(state, "INCOMPLETE")
        life.settle(trial, training=verdict, correlation_ok=True if state == "ELIGIBLE" else None,
                    evidence=dict(reason="UNAPPROVED_BATCH", local=state, denominator=len(jobs)))
    return dict(trace=seal["trace"], selected=nominated, validation_label=validation,
                D=seal["D"], S=None, H=None, reason="UNAPPROVED_BATCH")


def run(journal, *, main_rounds=2, control_rounds=2, seed=4, pause_after=None):
    """Deterministic HC6 fixture. Pause after N complete arm rounds and resume by replay.

    One shared, versioned SQLite file. Search states are reconstructed only
    from arm-local schedules and paid training receipts. Both arms seal before
    either validation read. The only scheduled nomination is at each arm's end.
    """
    if (type(main_rounds) is not int or not 1 <= main_rounds <= 28
            or type(control_rounds) is not int or not 1 <= control_rounds <= 31
            or type(seed) is not int or (pause_after is not None and
            (type(pause_after) is not int or not 1 <= pause_after < main_rounds + control_rounds))):
        raise Rejected("invalid dry run horizon")
    data = Fixture("planted")
    rounds = dict(main=main_rounds, control=control_rounds)
    policy = dict(_protocol("search", data, SEEDS.values()), version="synthetic-search-1",
                  seed=seed, scale=.10, branch="hc6", rounds=rounds,
                  validation_rounds={arm: [g] for arm, g in rounds.items()})
    frozen = replace(version(data, policy), schema_version="p08a-synthetic-1")
    db = Journal(Path(journal), frozen, {"fixture": 1_000_000})
    lives = {a: Lifecycle(db, a, (end,), validation_micros=100) for a, end in rounds.items()}
    paths = {a: _Path(a, policy) for a in rounds}
    jobs = {a: {} for a in rounds}
    for g in range(1, max(rounds.values())+1):
        for a in rounds:
            if g > rounds[a]:
                continue
            jobs[a].update(_round(paths[a], lives[a], data, g))
            if sum(len(p.trace) for p in paths.values()) == pause_after:
                return dict(status="PAUSED", charged=db.audit()["charged"], authorizes_mining=False)
    if version(data, policy).evaluator_version != frozen.evaluator_version:
        raise Rejected("build changed during replay")
    for life in lives.values():
        life.seal()
    arms = {}
    for a, path in paths.items():
        results = _settle(lives[a], data, jobs[a], path.trace)
        arms[a] = dict(**results, unique=len(path.first), rounds=path.trace,
                       measured_unique=sum(path.ranks.values()), distinct_rank_paths=len(path.ranks),
                       largest_rank_group=max(path.ranks.values(), default=0),
                       training_digest=digest(path.trace))
    audit = db.audit()
    expected = sum(x["D"] + int(x["selected"] is not None) for x in arms.values())
    if audit["charged"] != expected or audit["stopped"] or version(data, policy).evaluator_version != frozen.evaluator_version:
        raise Rejected("unreconciled season")
    return dict(status="SYNTHETIC_ONLY", arms=arms, policy=policy, build=frozen.evaluator_version,
                charged=expected, bonferroni=bonferroni(expected), authorizes_mining=False)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--journal", type=Path)
    p.add_argument("--main-rounds", type=int, default=2)
    p.add_argument("--control-rounds", type=int, default=2)
    p.add_argument("--seed", type=int, default=4)
    p.add_argument("--pause-after", type=int)
    p.add_argument("--full", action="store_true", help="private receipts, never proposer input")
    args = p.parse_args(argv)
    with TemporaryDirectory() as tmp:
        out = run(args.journal or Path(tmp)/"replay.db", main_rounds=args.main_rounds,
                  control_rounds=args.control_rounds, seed=args.seed, pause_after=args.pause_after)
    if not args.full and "arms" in out:
        del out["policy"]
        for arm in out["arms"].values():
            arm["rounds"] = [dict(generation=r["generation"], quota=r["quota"],
                                  decisions=r["decisions"], entered=len(r["entered"]),
                                  restarts=sum(x["restart"] for x in r["restart"].values())
                                  if "restart" in r else int(r["control"]["restart"]))
                             for r in arm["rounds"]]
    print(json.dumps(out, indent=2, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
