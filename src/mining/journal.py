"""Trusted single-candidate service. Local simulation only, no model-facing DB.

Use a new DB per frozen season. Reservations cover a fixed evaluation fee in
integer microdollars, not an estimate of external LLM costs. A new request
is a new charge. A retried request can only read the stored receipt.
"""
from __future__ import annotations

from contextlib import closing, contextmanager
from dataclasses import dataclass, asdict
from datetime import UTC, datetime
from hashlib import sha256
import json
from pathlib import Path
from uuid import uuid4

from .dsl import Plan, compile_expression
from .ledger import Ledger, Trial, CAPS, Rejected, _key


def encoded(data):
    return json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                      allow_nan=False)


def digest(data):
    return sha256(encoded(data).encode()).hexdigest()


def _text(s):
    return isinstance(s, str) and bool(s.strip())


def validate(h):
    if not isinstance(h, dict) or set(h) != {
            "mechanism", "expression", "expected_sign", "horizon_decay", "failure_conditions",
            "expected_correlation", "failure_refs", "capacity_note"}:
        raise Rejected("hypothesis keys")
    for name in ("mechanism", "expression", "capacity_note"):
        if not _text(h[name]):
            raise Rejected(name)
    if type(h["expected_sign"]) is not int or h["expected_sign"] not in (-1, 1):
        raise Rejected("sign")
    for name, keys in (("horizon_decay", {"days", "prediction"}),
                       ("expected_correlation", {"against", "lo", "hi"})):
        if not isinstance(h[name], dict) or set(h[name]) != keys:
            raise Rejected(name)
    d, c = h["horizon_decay"], h["expected_correlation"]
    if not (type(d["days"]) is int and d["days"] == 5 and _text(d["prediction"])
            and _text(c["against"]) and all(type(c[k]) in (int, float) for k in ("lo", "hi"))
            and -1 <= c["lo"] <= c["hi"] <= 1):
        raise Rejected("horizon or correlation")
    conditions = h["failure_conditions"]
    if (not isinstance(conditions, list) or len(conditions) < 2
            or any(not isinstance(x, dict) or set(x) !=
                   {"source", "lag", "threshold", "change", "missing"}
                   or not all(map(_text, x.values())) for x in conditions)
            or len(set(map(encoded, conditions))) < 2):
        raise Rejected("failure conditions")
    refs = h["failure_refs"]
    if (not isinstance(refs, list) or not refs or any(
            not isinstance(x, dict) or set(x) != {"id", "difference"}
            or not all(map(_text, x.values())) or x["id"] == "NO_MATCH" for x in refs)):
        raise Rejected("missing failure reference")


@dataclass(frozen=True)
class Version:
    season_id: str
    release_id: str
    snapshot_manifest: str
    grammar_version: str
    registry_version: str
    evaluator_version: str
    cost_version: str
    split_version: str
    universe_id: str
    book_version: str
    family_id: str
    gate_version: str
    bin_version: str
    budget_version: str
    schema_version: str = "single-synthetic-1"

    def __post_init__(self):
        if not all(map(_text, asdict(self).values())):
            raise Rejected("missing version")


@dataclass(frozen=True)
class Ticket:
    trial: int
    fresh: bool
    binding: str = ""


def budget_identity():
    """The manual holdout allocation is inaccessible to this service."""
    return sum(CAPS.values()) + 5


class Journal(Ledger):
    def __init__(self, path: Path, version: Version, limits: dict[str, int]):
        if (not isinstance(version, Version) or not limits or any(
                not _text(k) or type(n) is not int or not 0 < n < 2**62 for k, n in limits.items())):
            raise Rejected("missing budget or version")
        self.policy = encoded(dict(version=asdict(version), limits=limits))
        super().__init__(path, "journal:" + digest(self.policy))
        with closing(self._connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("CREATE INDEX IF NOT EXISTS journal_receipt ON events("
                       "kind,json_extract(payload,'$.arm'),json_extract(payload,'$.request_id'))")
            db.execute("CREATE TABLE IF NOT EXISTS policy(id INTEGER PRIMARY KEY CHECK(id=1),"
                       " data TEXT NOT NULL)")
            for verb in ("update", "delete"):
                db.execute(f"CREATE TRIGGER IF NOT EXISTS policy_no_{verb} BEFORE {verb} ON policy "
                           "BEGIN SELECT RAISE(ABORT,'append only'); END")
            db.execute("INSERT OR IGNORE INTO policy VALUES(1,?)", (self.policy,))
            self._check(db)

    def _check(self, db):
        if (db.execute("SELECT version FROM seasons").fetchone() != (self.version,)
                or db.execute("SELECT data FROM policy").fetchone() != (self.policy,)
                or "journal:" + digest(self.policy) != self.version):
            raise Rejected("season or policy mismatch")
        return json.loads(self.policy)

    @contextmanager
    def _transaction(self):
        with closing(self._connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            yield db, self._check(db)

    def _log(self, db, trial, kind, data, *, correction=None, units=0,
             remaining=None, bucket="noncharge", billing=0):
        doc = dict(arm=trial.arm, request_id=trial.request, event_type=kind,
                   season_id=json.loads(self.policy)["version"]["season_id"],
                   actor_id="synthetic-evaluator", correction_of=correction,
                   budget_bucket=bucket, charge_units=units, budget_after=remaining,
                   billing_microusd=billing, version_id=self.version,
                   payload_ref=digest(data), data=data)
        if kind == "stop":
            # Ledger.audit counts incident debt separately from ordinary trials.
            doc["extra"] = data["extra"]
        db.execute("INSERT INTO events(kind,payload) VALUES(?,?)", (kind, encoded(doc)))

    def report_leak(self, trial: Trial, extra: int):
        """Atomically record already exposed, previously uncharged drafts and halt.

        Use a unique incident request per arm. For 60 exposed drafts including
        20 admitted candidates, extra is 40. A stop is not an authorization to
        evaluate; the dollar cost of the incident is unresolved. Record even
        over-cap debt, including later discoveries after the initial halt.
        """
        key = _key(trial)
        if trial.stage != "train" or type(extra) is not int or not 0 < extra < 2**63:
            raise Rejected("invalid leak report")
        incident = dict(reason="prescreen", extra=extra, stamp=digest([key, extra]),
                        generation=trial.generation, identity=trial.identity,
                        direction=trial.direction)
        with self._transaction() as (db, _):
            previous = self._event(db, trial, "stop")
            if previous:
                if previous["data"] != incident:
                    raise Rejected("retry changed leak report")
                return
            self._log(db, trial, "stop", incident, billing=None, bucket="incident")

    def prescreen(self, trial, code):
        _key(trial)
        if not _text(code):
            raise Rejected("missing reason")
        with self._transaction() as (db, _):
            if db.execute("SELECT 1 FROM events WHERE kind IN ('stop','dollar_stop')").fetchone():
                raise Rejected("season halted")
            self._log(db, trial, "prescreen", {"reason": code})

    def admit(self, trial, plan, hypothesis, *, account, micros):
        key = _key(trial)
        if type(plan) is not Plan or plan.parents or plan.positions or plan.operation != "new":
            raise Rejected("expected root plan")
        try:
            compiled = compile_expression(plan.original, trial.arm, offset=plan.offset,
                                          priority=plan.priority)
        except (TypeError, ValueError, KeyError) as exc:
            raise Rejected("invalid plan") from exc
        if compiled != plan:
            raise Rejected("inconsistent plan")
        plan = compiled
        if (trial.stage != "train" or plan.arm != trial.arm or trial.identity != plan.identity
                or not _text(account) or type(micros) is not int or micros < 0):
            raise Rejected("invalid registration")
        hypothesis = json.loads(encoded(hypothesis))
        validate(hypothesis)
        if (trial.direction != hypothesis["expected_sign"] or plan.original != hypothesis["expression"]
                or plan.parents or plan.operation != "new"):
            raise Rejected("registration disagreement or non-root candidate")
        stamp = digest([key, hypothesis, plan.receipt(), account, micros])
        with self._transaction() as (db, policy):
            v = policy["version"]
            if (v["grammar_version"] != plan.receipt()["grammar"]
                    or v["registry_version"] != plan.receipt()["registry"]
                    or account not in policy["limits"]):
                raise Rejected("unregistered version or billing account")
            prior = db.execute("SELECT id FROM trials WHERE arm=? AND request=?", key[:2]).fetchone()
            if prior:
                record = self._event(db, trial, "admit")
                if not record or record["data"]["stamp"] != stamp:
                    raise Rejected("retry changed payload")
                self._log(db, trial, "retry", {"trial_id": prior[0]})
                return Ticket(prior[0], False)
            if db.execute("SELECT 1 FROM events WHERE kind IN ('stop','dollar_stop')").fetchone():
                raise Rejected("season halted")
            if db.execute(
                    "SELECT 1 FROM events WHERE kind IN ('lc_seal','lc_rank') "
                    "AND json_extract(payload,'$.arm')=? AND (kind='lc_seal' OR "
                    "json_extract(payload,'$.data.generation') >= ?) LIMIT 1",
                    (trial.arm, trial.generation)).fetchone():
                raise Rejected("round or arm sealed")
            self._available(db, trial.arm, trial.stage, trial.generation)
            spent = db.execute(
                "SELECT coalesce(sum(json_extract(payload,'$.billing_microusd')),0) "
                "FROM events WHERE kind IN ('admit','lc_charge') AND json_extract(payload,'$.data.account')=?",
                (account,)).fetchone()[0]
            cap = policy["limits"][account]
            if spent + micros > cap:
                raise Rejected("dollar cap")
            duplicate = db.execute("SELECT min(id) FROM trials WHERE identity=? AND direction=?",
                                   (trial.identity, trial.direction)).fetchone()[0]
            trial_id = db.execute("INSERT INTO trials(arm,request,stage,generation,identity,direction)"
                                  " VALUES(?,?,?,?,?,?)", key).lastrowid
            seq = db.execute("SELECT count(*) FROM trials WHERE arm=? AND stage='train'", (trial.arm,)).fetchone()[0]
            binding = digest([self.version, stamp, trial_id, uuid4().hex])
            payload = dict(stamp=stamp, binding=binding, trial_id=trial_id,
                           candidate_id=digest([plan.identity, hypothesis]),
                           duplicate_of=duplicate, arm_sequence=seq, split="train", generation=trial.generation,
                           locked_at=datetime.now(UTC).isoformat(), hypothesis=hypothesis,
                           hypothesis_hash=digest(hypothesis), expected_sign=trial.direction,
                           expected_horizon_days=5, ast_hash=plan.identity, dsl_expression=plan.canonical,
                           island_id=plan.island, parent_trial_ids=[], parent_ids=[], mutation_type="root",
                           account=account, account_balance=cap-spent-micros)
            if v["schema_version"] == "p08a-synthetic-1":
                payload.update(self._scheduled(db, trial, plan, hypothesis))
            self._log(db, trial, "admit", payload, units=1, billing=micros,
                      remaining=CAPS[trial.arm, "train"]-seq, bucket="train")
            for percent in (50, 80, 100):
                if 100*spent < percent*cap <= 100*(spent+micros):
                    self._log(db, trial, "alert" if percent < 100 else "dollar_stop",
                              {"account": account, "percent": percent, "trial_id": trial_id})
        return Ticket(trial_id, True, binding)

    def _scheduled(self, db, trial, plan, hypothesis):
        """Bind root execution to its precommitted search slot and DSL mutation."""
        scope = Trial(f"search:{trial.generation}", trial.arm, "train", trial.generation, "plan")
        doc = self._event(db, scope, "search_plan")
        if not doc or doc["version_id"] != self.version or digest(doc["data"]) != doc["payload_ref"]:
            raise Rejected("missing frozen allocation")
        slot = doc["data"]["slots"].get(trial.request)
        if not slot or slot["identity"] != trial.identity or slot["hypothesis"] != digest(hypothesis):
            raise Rejected("unscheduled candidate")
        parent = slot["parent"]
        info = dict(schedule_ref=doc["payload_ref"], mutation_type="seed")
        if not parent:
            return info
        source = compile_expression(parent["expression"], trial.arm)
        if source.identity != parent["identity"]:
            raise Rejected("incorrect parent")
        compile_expression(plan.original, trial.arm, parents=(source,), operation="mutation")
        prior = []
        if parent["request"] is not None:
            row = db.execute("SELECT id FROM trials WHERE request=? AND arm=? AND identity=? "
                             "AND stage='train' AND generation<?", (parent["request"], trial.arm,
                             source.identity, trial.generation)).fetchone()
            if not row:
                raise Rejected("no earlier paid parent in this arm")
            prior.append(row[0])
        return dict(info, mutation_type="mutation", parent_ids=[source.identity], parent_trial_ids=prior)

    @staticmethod
    def _event(db, trial, kind):
        row = db.execute("SELECT payload FROM events WHERE kind=? AND "
                         "json_extract(payload,'$.arm')=? AND json_extract(payload,'$.request_id')=?",
                         (kind, trial.arm, trial.request)).fetchone()
        return json.loads(row[0]) if row else None

    def _registered(self, db, trial):
        key = _key(trial)
        row = db.execute("SELECT id,stage,generation,identity,direction FROM trials "
                         "WHERE arm=? AND request=?", key[:2]).fetchone()
        lock = self._event(db, trial, "admit")
        if (not row or row[1:] != key[2:] or not lock or lock["version_id"] != self.version
                or lock["data"]["trial_id"] != row[0]):
            raise Rejected("unregistered or mismatched trial")
        return lock["data"]

    def finish(self, trial, ticket, report):
        with self._transaction() as (db, _):
            lock = self._registered(db, trial)
            if (type(ticket) is not Ticket or type(ticket.trial) is not int
                    or lock["trial_id"] != ticket.trial or ticket.fresh is not True
                    or not ticket.binding or ticket.binding != lock.get("binding")
                    or self._event(db, trial, "result") or not isinstance(report, dict)
                    or not _text(report.get("state"))):
                raise Rejected("missing or consumed ticket")
            self._log(db, trial, "result", dict(trial_id=ticket.trial, report=report))

    def replay(self, trial):
        with self._transaction() as (db, _):
            self._registered(db, trial)
            record = self._event(db, trial, "result")
            return record["data"]["report"] if record else {"state": "IN_FLIGHT"}

    def correct(self, trial, note):
        with self._transaction() as (db, _):
            self._registered(db, trial)
            row = db.execute("SELECT id,payload FROM events WHERE kind='result' AND "
                             "json_extract(payload,'$.arm')=? AND json_extract(payload,'$.request_id')=?",
                             (trial.arm, trial.request)).fetchone()
            if not row or not _text(note):
                raise Rejected("missing original or correction")
            self._log(db, trial, "correction", dict(note=note,
                      trial_id=json.loads(row[1])["data"]["trial_id"]), correction=row[0])

    def records(self):
        """Private audit stream. Never send to either proposer."""
        with self._transaction() as (db, _):
            return [dict(event_id=k, recorded_at=t, **json.loads(s)) for k, t, s in
                    db.execute("SELECT id,stamp,payload FROM events ORDER BY id")]

    def proposer_view(self, arm):
        # Bins remain closed until P06b. Do not expose global IDs or outcomes.
        if arm not in ("main", "control"):
            raise Rejected("unknown arm")
        return tuple(dict(request=x["request_id"], event=x["event_type"]) for x in self.records()
                     if x["arm"] == arm and x["event_type"] in ("admit", "prescreen"))
