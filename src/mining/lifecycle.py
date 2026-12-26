"""P07 synthetic HC6 protocol. Only the trusted evaluator owns this handle.

A round commits its ranking and at most one validation reservation in the
same transaction. A later arm seal precedes the first validation read. No
resampling or replacement on a miss, crash, missing label or batch rejection.
None of these records are proposer feedback or authority to mine.
"""
from __future__ import annotations

from dataclasses import dataclass
import json
from math import isfinite
from typing import Callable

from .journal import Journal, digest, encoded
from .ledger import CAPS, Trial, Rejected, _key

_LOCAL = {"ELIGIBLE", "EARLY_STOP", "UNTRADEABLE", "REJECT", "DUPLICATE", "NOT_IMPROVED",
          "INCOMPLETE", "UNRESOLVED", "ENGINE_ERROR"}
_BATCH = {"PASS", "REJECT", "INCOMPLETE", "UNRESOLVED"}


def _evidence(data):
    if not isinstance(data, dict) or not data:
        raise Rejected("nonempty evidence required")
    try:
        return json.loads(encoded(data))
    except (TypeError, ValueError) as exc:
        raise Rejected("invalid evidence") from exc


def _open(db):
    if db.execute("SELECT 1 FROM events WHERE kind IN ('stop','dollar_stop')").fetchone():
        raise Rejected("season halted")


@dataclass(frozen=True)
class Lifecycle:
    journal: Journal
    arm: str
    validation_rounds: tuple[int, ...]
    validation_account: str = "fixture"
    validation_micros: int = 0

    def __post_init__(self):
        if self.arm not in ("main", "control") or not isinstance(self.journal, Journal):
            raise Rejected("invalid lifecycle scope")
        rounds = self.validation_rounds
        if (not isinstance(rounds, tuple) or len(rounds) > CAPS[self.arm, "validation"]
                or any(type(g) is not int or not 1 <= g <= self._max_round for g in rounds)
                or tuple(sorted(set(rounds))) != rounds
                or type(self.validation_micros) is not int or self.validation_micros < 0):
            raise Rejected("invalid validation plan")
        plan = dict(rounds=list(rounds), account=self.validation_account,
                    micros=self.validation_micros, protocol="synthetic-HC6-v1")
        with self.journal._transaction() as (db, policy):
            if self.validation_account not in policy["limits"]:
                raise Rejected("unknown validation account")
            key = self._scope()
            previous = self._get(db, key, "plan")
            if previous is None:
                _open(db)
                if self._roots(db):
                    raise Rejected("schedule must be frozen before first training charge")
                self.journal._log(db, key, "lc_plan", plan)
            elif previous != plan:
                raise Rejected("validation plan changed")

    @property
    def _max_round(self):
        return 28 if self.arm == "main" else 31

    def _scope(self, generation=None):
        if generation is not None and (type(generation) is not int or
                                        not 1 <= generation <= self._max_round):
            raise Rejected("invalid generation")
        return Trial(f"hc6:{generation}", self.arm, "train", generation or 1, "schedule")

    def _get(self, db, trial, stage):
        record = self.journal._event(db, trial, "lc_" + stage)
        if not record:
            return None
        if (record["version_id"] != self.journal.version or
                record["payload_ref"] != digest(record["data"])):
            raise Rejected("stale lifecycle record")
        return record["data"]

    def _root(self, db, t):
        if not isinstance(t, Trial) or t.arm != self.arm or t.stage != "train":
            raise Rejected("wrong trial scope")
        return self.journal._registered(db, t)

    def _roots(self, db, generation=None):
        rows = db.execute(
            "SELECT request,arm,stage,generation,identity,direction FROM trials "
            "WHERE arm=? AND stage='train' AND (? IS NULL OR generation=?) ORDER BY id",
            (self.arm, generation, generation))
        return [Trial(*row) for row in rows]

    def record(self, trial, *, state, fitness=None, entered=False, evidence):
        """Lock the evaluator's training-only disposition and separate cell decision."""
        if (state not in _LOCAL or type(entered) is not bool
                or (fitness is not None and
                    (type(fitness) not in (float, int) or not isfinite(fitness)))
                or (state == "ELIGIBLE" or entered) and fitness is None
                or (entered and state not in ("ELIGIBLE", "REJECT"))):
            raise Rejected("invalid local disposition")
        with self.journal._transaction() as (db, _):
            source = self._root(db, trial)
            result = self.journal._event(db, trial, "result")
            if not result or result["data"]["trial_id"] != source["trial_id"]:
                raise Rejected("unsettled training receipt")
            report = result["data"]["report"]
            if (state == "ELIGIBLE" or entered) and (
                    report["state"] in {"BLOCKED", "PENDING", "FILL_GAP", "ENGINE_ERROR",
                                        "PRESCREEN", "EARLY_STOP", "UNTRADEABLE", "REJECT"}
                    or report.get("cost_pass") is False or report.get("cost_reason")):
                raise Rejected("failed training receipt")
            if report["state"] == "ENGINE_ERROR" and state != "ENGINE_ERROR":
                raise Rejected("engine failure cannot become an economic label")
            if self.arm == "control" and (state == "EARLY_STOP" or entered):
                raise Rejected("control requires full evaluation and no archive")
            data = dict(state=state, fitness=fitness, entered=entered, evidence=_evidence(evidence),
                        trial_id=source["trial_id"], generation=trial.generation,
                        result_ref=result["payload_ref"])
            prior = self._get(db, trial, "local")
            if prior is not None:
                if encoded(prior) != encoded(data):
                    raise Rejected("training decision changed")
                return prior
            _open(db)
            if self._get(db, self._scope(trial.generation), "rank") or self._get(db, self._scope(), "seal"):
                raise Rejected("training closed")
            self.journal._log(db, trial, "lc_local", data)
            return data

    def _charge(self, db, policy, selected):
        source = self._root(db, selected)
        stage = "validation"
        target = Trial("hc6-validation:" + digest(_key(selected)), self.arm, stage,
                       selected.generation, selected.identity, selected.direction)
        self.journal._available(db, self.arm, stage, target.generation)
        if db.execute("SELECT 1 FROM trials WHERE arm=? AND request=?",
                      (self.arm, target.request)).fetchone():
            raise Rejected("reservation conflict")
        account, fee = self.validation_account, self.validation_micros
        spent = db.execute(
            "SELECT coalesce(sum(json_extract(payload,'$.billing_microusd')),0) "
            "FROM events WHERE kind IN ('admit','lc_charge') AND json_extract(payload,'$.data.account')=?",
            (account,)).fetchone()[0]
        cap = policy["limits"][account]
        if spent + fee > cap:
            raise Rejected("dollar cap")
        receipt = db.execute("INSERT INTO trials(arm,request,stage,generation,identity,direction)"
                             " VALUES(?,?,?,?,?,?)", _key(target)).lastrowid
        count = db.execute("SELECT count(*) FROM trials WHERE arm=? AND stage=?",
                           (self.arm, stage)).fetchone()[0]
        data = dict(trial_id=receipt, source_trial_id=source["trial_id"], split=stage,
                    generation=target.generation, candidate_id=source["candidate_id"],
                    account=account, account_balance=cap-spent-fee)
        self.journal._log(db, target, "lc_charge", data, units=1, bucket=stage,
                          remaining=CAPS[self.arm, stage]-count, billing=fee)
        for percent in (50, 80, 100):
            if 100*spent < percent*cap <= 100*(spent+fee):
                self.journal._log(db, target, "alert" if percent < 100 else "dollar_stop",
                                  dict(account=account, percent=percent, trial_id=receipt))
        return receipt

    def rank(self, generation):
        """Rank from already committed rows. The caller cannot nominate a subset."""
        key = self._scope(generation)
        with self.journal._transaction() as (db, policy):
            old = self._get(db, key, "rank")
            if old:
                return old
            _open(db)
            if self._get(db, self._scope(), "seal"):
                raise Rejected("sealed")
            roots = self._roots(db)
            for g in {t.generation for t in roots if t.generation < generation}:
                if not self._get(db, self._scope(g), "rank"):
                    raise Rejected("unranked earlier round")
            batch = [t for t in roots if t.generation == generation]
            if not batch:
                raise Rejected("empty round")
            choices, refs = [], []
            for t in batch:
                source = self._root(db, t)
                local = self._get(db, t, "local")
                if not local or local["trial_id"] != source["trial_id"]:
                    raise Rejected("missing candidate disposition")
                # Only arm-local identity enters the replay trace. Global IDs are
                # still available to the privileged auditor through lc_charge.
                refs.append(digest([source["candidate_id"], source["arm_sequence"],
                                    {k:v for k,v in local.items() if k not in ("trial_id", "result_ref")}]))
                if local["state"] == "ELIGIBLE":
                    choices.append((-local["fitness"], source["ast_hash"], source["arm_sequence"], t))
            ordered = [item[-1] for item in sorted(choices)]
            selected = ordered[0] if ordered and generation in self.validation_rounds else None
            data = dict(generation=generation, ordered=[t.request for t in ordered],
                        selected=selected.request if selected else None, disposition_refs=refs,
                        validation_trial_id=self._charge(db, policy, selected) if selected else None)
            self.journal._log(db, key, "lc_rank", data)
            return data

    def seal(self):
        with self.journal._transaction() as (db, _):
            key = self._scope()
            prior = self._get(db, key, "seal")
            if prior:
                return prior
            _open(db)
            roots = self._roots(db)
            if not roots:
                raise Rejected("empty arm")
            ranks = []
            for g in sorted({t.generation for t in roots}):
                rank = self._get(db, self._scope(g), "rank")
                if not rank or len(rank["disposition_refs"]) != sum(t.generation == g for t in roots):
                    raise Rejected("incomplete round")
                ranks.append(digest({k:v for k,v in rank.items() if k != "validation_trial_id"}))
            data = dict(D=len(roots), ranks=ranks, trace=digest(ranks))
            self.journal._log(db, key, "lc_seal", data)
            return data

    def _selected(self, db, t):
        self._root(db, t)
        if not self._get(db, self._scope(), "seal"):
            raise Rejected("training trajectory not sealed")
        rank = self._get(db, self._scope(t.generation), "rank")
        if rank["selected"] != t.request:
            return None
        return rank["validation_trial_id"]

    def validate(self, trial, reader: Callable[[], bool | None]):
        """Commit the read attempt BEFORE accessing evidence. No automatic retry."""
        if not callable(reader):
            raise Rejected("missing isolated reader")
        with self.journal._transaction() as (db, _):
            ticket = self._selected(db, trial)
            if ticket is None:
                raise Rejected("not selected")
            prior = self._get(db, trial, "label")
            if prior:
                return prior["validation_label"]
            _open(db)
            if self._get(db, trial, "attempt"):
                raise Rejected("uncertain validation exposure")
            self.journal._log(db, trial, "lc_attempt", dict(trial_id=ticket))
        try:
            label = reader()
            if label is not None and type(label) is not bool:
                raise Rejected("invalid validation label")
        except Exception:
            with self.journal._transaction() as (db, _):
                self.journal._log(db, trial, "lc_read_error", dict(trial_id=ticket))
            raise
        with self.journal._transaction() as (db, _):
            _open(db)
            self.journal._log(db, trial, "lc_label",
                              dict(trial_id=ticket, validation_label=label))
        return label

    def settle(self, trial, *, training, correlation_ok, evidence, supplement=None):
        """Post-seal, training verdict first. A supplement cannot create a new read."""
        if (training not in _BATCH or correlation_ok is not None and type(correlation_ok) is not bool
                or supplement is not None and (not isinstance(supplement, str) or not supplement.strip())):
            raise Rejected("invalid settlement")
        with self.journal._transaction() as (db, _):
            ticket = self._selected(db, trial)
            sent = ticket is not None
            local = self._get(db, trial, "local")
            label = self._get(db, trial, "label") if sent else None
            if sent and label is None:
                raise Rejected("validation not resolved")
            if training == "PASS" and local["state"] != "ELIGIBLE":
                raise Rejected("ineligible candidate cannot pass")
            if local["state"] in ("ENGINE_ERROR", "INCOMPLETE", "UNRESOLVED", "DUPLICATE", "NOT_IMPROVED") and training in ("PASS", "REJECT"):
                raise Rejected("missing or invalid evidence")
            y = label["validation_label"] if sent else None
            state, promoted = training, False if training == "REJECT" else None
            if training == "PASS":
                if not sent:
                    state = "UNSENT"
                elif correlation_ok is False:
                    state, promoted = "CORRELATION_FAILED", False
                elif y is None or correlation_ok is None:
                    state = "INCOMPLETE"
                else:
                    state, promoted = ("PROMOTED", True) if y else ("VALIDATION_FAILED", False)
            data = dict(trial_id=local["trial_id"], training=training, sent=sent, validation_label=y,
                        promoted=promoted, state=state, correlation_ok=correlation_ok,
                        evidence=_evidence(evidence), supplement=supplement, authorizes_mining=False)
            previous = self._get(db, trial, "settle")
            stage = "supplement" if supplement else "settle"
            prior = self._get(db, trial, stage)
            if prior:
                if encoded(prior) != encoded(data):
                    raise Rejected("settlement changed")
                return prior
            _open(db)
            if supplement and (not previous or previous["training"] != "INCOMPLETE"
                               or local["state"] != "ELIGIBLE" or training not in ("PASS", "REJECT")
                               or previous["correlation_ok"] != correlation_ok):
                raise Rejected("not a missing-batch supplement")
            if sent:
                for other in self._roots(db):
                    if other.generation >= trial.generation:
                        continue
                    rank = self._get(db, self._scope(other.generation), "rank")
                    if rank["selected"] != other.request:
                        continue
                    old = self._final(db, other)
                    if not old or old["state"] in ("INCOMPLETE", "UNRESOLVED"):
                        raise Rejected("earlier promotion unresolved")
            self.journal._log(db, trial, "lc_"+stage, data)
            return data

    def _final(self, db, t):
        return self._get(db, t, "supplement") or self._get(db, t, "settle")

    def status(self, trial):
        with self.journal._transaction() as (db, _):
            self._root(db, trial)
            final = self._final(db, trial)
            if final:
                return final
            local = self._get(db, trial, "local")
            rank = self._get(db, self._scope(trial.generation), "rank")
            label = self._get(db, trial, "label")
            sent = rank["selected"] == trial.request if rank else None
            if label:
                state = "VALIDATED" if label["validation_label"] is not None else "UNMATURED"
            elif self._get(db, trial, "attempt"):
                state = "EXPOSURE_PENDING"
            elif rank:
                state = "SENT" if sent else "UNSENT"
            elif local:
                state = local["state"]
            else:
                state = "TRAINED" if self.journal._event(db, trial, "result") else "IN_FLIGHT"
            return dict(state=state, sent=sent, local=local, training=None, promoted=None,
                        validation_label=label["validation_label"] if label else None)

    def summary(self):
        """Synthetic arm only. Suppress final counters when evidence is absent."""
        with self.journal._transaction() as (db, _):
            seal = self._get(db, self._scope(), "seal")
            roots = self._roots(db)
            rows = [self._final(db, t) for t in roots]
            leak = db.execute("SELECT 1 FROM events WHERE kind='stop' LIMIT 1").fetchone()
            known = bool(seal) and not leak and all(x and x["training"] in ("PASS","REJECT") for x in rows)
            complete = known and all(x["state"] not in ("INCOMPLETE","UNRESOLVED") for x in rows)
            return dict(D=len(rows), S=sum(x["training"] == "PASS" for x in rows) if known else None,
                        H=sum(x["promoted"] is True for x in rows) if complete else None,
                        sealed=bool(seal), authorizes_mining=False)
