"""Transactional reservations for a single season. One database per season.

The principal here is the trusted evaluator. Proposers do not get DB handles,
trial numbers, budgets or timestamps. Admission is not a grant to read labels.
"""
from __future__ import annotations

from contextlib import closing
from dataclasses import dataclass
import json
from pathlib import Path
import sqlite3


class Rejected(ValueError):
    pass


# Do not borrow the five separate human holdout slots.
CAPS = {
    ("main", "train"): 560, ("control", "train"): 372,
    ("main", "validation"): 28, ("control", "validation"): 27,
    ("shared", "recheck"): 8,
}


@dataclass(frozen=True)
class Trial:
    request: str
    arm: str
    stage: str
    generation: int
    identity: str   # locked strategy identity including direction and horizon
    direction: int = 1


def _key(t: Trial) -> tuple:
    pool = "shared" if t.stage == "recheck" else t.arm
    if (pool, t.stage) not in CAPS or t.arm not in ("main", "control"):
        raise Rejected("unknown arm, stage or privileged holdout")
    if type(t.generation) is not int or not 1 <= t.generation <= (28 if t.arm == "main" else 31):
        raise Rejected("invalid generation")
    if type(t.direction) is not int or t.direction not in (-1, 1):
        raise Rejected("invalid direction")
    for value in (t.identity, t.request):
        if not isinstance(value, str) or not value.strip():
            raise Rejected("empty identity")
    return (t.arm, t.request, t.stage, t.generation, t.identity, t.direction)


_SCHEMA = """
CREATE TABLE IF NOT EXISTS seasons (
    singleton INTEGER PRIMARY KEY CHECK(singleton=1), version TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS trials (
    id INTEGER PRIMARY KEY, arm TEXT NOT NULL, request TEXT NOT NULL,
    stage TEXT NOT NULL, generation INTEGER NOT NULL, identity TEXT NOT NULL,
    direction INTEGER NOT NULL, UNIQUE(arm,request)
);
CREATE TABLE IF NOT EXISTS events (
    id INTEGER PRIMARY KEY, kind TEXT NOT NULL, payload TEXT NOT NULL,
    stamp TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
"""


class Ledger:
    def __init__(self, path: Path, version: str):
        self.path = Path(path)
        if not isinstance(version, str) or not version.strip():
            raise Rejected("missing locked season and policy")
        self.version = version
        with closing(self._connect()) as db, db:
            db.executescript(_SCHEMA)
            for table in ("trials", "events", "seasons"):
                for verb in ("update", "delete"):
                    db.execute(f"""CREATE TRIGGER IF NOT EXISTS {table}_no_{verb}
                        BEFORE {verb} ON {table}
                        BEGIN SELECT RAISE(ABORT, 'append only'); END""")
            db.execute("INSERT OR IGNORE INTO seasons VALUES(1,?)", (version,))
            if db.execute("SELECT version FROM seasons").fetchone()[0] != version:
                raise Rejected("policy or season changed: independent recalibration required")

    def _connect(self):
        db = sqlite3.connect(self.path, timeout=10)
        db.execute("PRAGMA recursive_triggers = ON")
        return db

    def reserve(self, group: list[Trial], *, prescreen_leaked: int = 0) -> list[int]:
        """All-or-none. Keys are arm scoped. A retry returns the original IDs.

        prescreen_leaked is the number of EXTRA already exposed drafts. This
        exceptional path records actual exposures and locks BOTH arms. It is
        never permission to continue. No silent refund after a failed run.
        """
        if self.version.startswith("journal:"):
            raise Rejected("use journal admission with a fixed budget")
        if type(prescreen_leaked) is not int or prescreen_leaked < 0:
            raise Rejected("bad leak count")
        try:
            keys = [_key(t) for t in group]
            if not keys or len({k[:2] for k in keys}) != len(keys):
                raise Rejected("empty group or duplicate idempotency key")
        except (Rejected, AttributeError, TypeError):
            if prescreen_leaked:
                with closing(self._connect()) as db, db:
                    db.execute("INSERT INTO events(kind,payload) VALUES('stop',?)",
                               (json.dumps({"reason": "prescreen, malformed batch",
                                            "extra": prescreen_leaked}),))
            raise Rejected("invalid or empty group") from None
        failure = None
        ids = []
        with closing(self._connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            if db.execute("SELECT version FROM seasons").fetchone() != (self.version,):
                raise Rejected("season changed")
            if db.execute("SELECT 1 FROM events WHERE kind='stop' LIMIT 1").fetchone():
                raise Rejected("stopped")
            db.execute("SAVEPOINT batch")
            try:
                for key in keys:
                    old = db.execute(
                        "SELECT id,stage,generation,identity,direction FROM trials "
                        "WHERE arm=? AND request=?", key[:2]).fetchone()
                    if old:
                        if old[1:] != key[2:]:
                            raise Rejected("retry changed payload")
                        ids.append(old[0])
                        db.execute("INSERT INTO events(kind,payload) VALUES('retry',?)",
                                   (str(old[0]),))
                        continue
                    arm, request, stage, generation, _, _ = key
                    if not prescreen_leaked:
                        self._available(db, arm, stage, generation)
                        if stage == "validation" and not db.execute(
                            "SELECT 1 FROM trials WHERE arm=? AND stage='train' "
                            "AND generation=? AND identity=? AND direction=?",
                            (arm, generation, key[4], key[5])
                        ).fetchone():
                            raise Rejected("no matching train receipt")
                    row = db.execute("INSERT INTO trials(arm,request,stage,generation,"
                                     "identity,direction) VALUES(?,?,?,?,?,?)", key)
                    ids.append(row.lastrowid)
            except Rejected as exc:
                db.execute("ROLLBACK TO batch")
                failure = str(exc)
                db.execute("INSERT INTO events(kind,payload) VALUES('reject',?)",
                           (json.dumps([failure, keys]),))
            if prescreen_leaked:
                failure = "revealed returns in prescreen"
                db.execute("INSERT INTO events(kind,payload) VALUES('stop',?)",
                           (json.dumps({"reason": failure, "extra": prescreen_leaked,
                                        "batch": keys}),))
        if failure:
            raise Rejected(failure)
        return ids

    @staticmethod
    def _available(db, arm, stage, generation):
        pool = "shared" if stage == "recheck" else arm
        n, same_round = db.execute(
            "SELECT count(*),coalesce(sum(generation=?),0) FROM trials "
            "WHERE stage=? AND (arm=? OR ?='shared')",
            (generation, stage, arm, pool)).fetchone()
        if n >= CAPS[pool, stage]:
            raise Rejected("stage cap")
        limit = 20 if arm == "main" else 12
        if stage == "validation":
            limit = 1
        if stage != "recheck" and same_round >= limit:
            raise Rejected("generation cap")

    def audit(self) -> dict:
        """Independent reviewer only. The first receipt owns attribution."""
        with closing(self._connect()) as db, db:
            db.execute("BEGIN")
            rows = db.execute("SELECT arm,identity,stage FROM trials ORDER BY id").fetchall()
            # Full result payloads can contain entire synthetic panels. Only a
            # stop receipt contributes debt to this audit.
            events = db.execute("SELECT kind,CASE WHEN kind='stop' THEN payload END "
                                "FROM events ORDER BY id").fetchall()
        first, counts = {}, {}
        for arm, ident, stage in rows:
            if stage == "train":
                first.setdefault(ident, arm)
            counts[arm, stage] = counts.get((arm, stage), 0) + 1
        extra = sum(json.loads(s)["extra"] for k, s in events if k == "stop")
        return {"counts": counts, "charged": len(rows)+extra, "first": first,
                "events": [k for k, _ in events], "stopped": bool(extra) or any(k == "dollar_stop" for k, _ in events)}
