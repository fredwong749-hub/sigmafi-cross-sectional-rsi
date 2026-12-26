"""Independent inventory of a completed synthetic HC6 schedule. Standard library only.

Read only the training ledger metadata and training summaries. No result panels,
validation bits or external data. This checks schedule accounting, not authority,
receipt authenticity or predictive power.
"""
import argparse
from collections import Counter
from contextlib import closing
from hashlib import sha256
import json
from math import isclose
from pathlib import Path
import sqlite3


def check(ok, message):
    if not ok:
        raise ValueError(message)


def _events(db, kind):
    events = []
    for i, raw in db.execute("SELECT id,payload FROM events WHERE kind=? ORDER BY id", (kind,)):
        p = json.loads(raw)
        body = json.dumps(p["data"], sort_keys=True, separators=(",", ":"),
                          ensure_ascii=False, allow_nan=False).encode()
        check(kind == p["event_type"] and sha256(body).hexdigest() == p["payload_ref"],
              "invalid " + kind + " receipt")
        events.append((i, p))
    return events


def _by_id(db, kind):
    events = _events(db, kind)
    rows = {p["data"]["trial_id"]: (i, p) for i, p in events}
    check(len(rows) == len(events), "repeated " + kind)
    return rows


def _reward(data, plan, entries, records, incumbents):
    update = data["update"]
    check(update["branch"] == "hc6" and update["scale"] == .10, "unexpected policy")
    rewarded = set()
    for island, n in plan["allocation"]["quota"].items():
        total = 0.
        for winner in update["details"][island]["winners"]:
            key = winner["request"]
            check(key in entries and key not in rewarded, "invalid credit")
            rewarded.add(key)
            training = records[key]["evidence"]
            cell = ":".join(map(str, training["floor_comparison"]["cell"]))
            check(cell.startswith(island + ":") and winner["cell"] == cell, "wrong cell")
            lcb = training["active"]["lcb"]
            prior = incumbents.get(cell, 0.)
            check(lcb == winner["lcb"] and prior == winner["prior"], "LCB mismatch")
            q = min(1., max(0., (lcb - max(prior, 0.)) / .10))
            check(q == winner["credited_q"], "credit mismatch")
            total += q
            incumbents[cell] = lcb
        check(isclose(total/n, update["reward"][island]), "reward mismatch")
    check(rewarded == entries and len(incumbents) == data["cells"] <= 27
          and len(incumbents) <= data["active"] <= 3*data["cells"], "archive counts")


def audit(db):
    db.execute("BEGIN")
    policy = json.loads(db.execute("SELECT data FROM policy WHERE id=1").fetchone()[0])
    check(policy["version"]["schema_version"] == "p08a-synthetic-1", "wrong journal")
    admissions = _by_id(db, "admit")
    validations = _by_id(db, "lc_charge")
    local = _by_id(db, "lc_local")
    # Project identifiers only. No panel values or validation decisions.
    ids = {k: [x[0] for x in db.execute(
        "SELECT json_extract(payload,'$.data.trial_id') FROM events WHERE kind=?", (k,))]
        for k in ("result", "lc_settle", "lc_label")}
    seals = {p["arm"]: (i, p["data"]["D"]) for i, p in _events(db, "lc_seal")}
    check(set(seals) == {"main", "control"}, "unsealed arm")
    trials = {i: (a, r, g, s, h) for i, a, r, g, s, h in db.execute(
        "SELECT id,arm,request,generation,stage,identity FROM trials")}
    check(set(admissions) == set(local) and sorted(admissions) == sorted(ids["result"])
          == sorted(ids["lc_settle"]), "missing training disposition")
    check(not set(admissions).intersection(validations)
          and set(admissions) | set(validations) == set(trials), "charge mismatch")
    check(all(row["charge_units"] == 1 for _, row in [*admissions.values(), *validations.values()]),
          "invalid charge")
    check(not db.execute("SELECT 1 FROM events WHERE kind IN ('stop','dollar_stop','lc_read_error')").fetchone(),
          "interrupted run")
    attempts = _by_id(db, "lc_attempt")
    check(sorted(attempts) == sorted(validations) == sorted(ids["lc_label"]), "unmatched validation")
    for k, (i, p) in attempts.items():
        source = validations[k][1]["data"]["source_trial_id"]
        check(i > max(x[0] for x in seals.values()) and k in trials and source in admissions
              and trials[k][3] == "validation" and trials[k][0] == trials[source][0] == p["arm"]
              and trials[source][1] == p["request_id"] and trials[source][4] == trials[k][4],
              "validation ordering or binding")
    plans, closes = _events(db, "search_plan"), _events(db, "search_close")
    summaries = {}
    covered = set()
    identities = {}
    for arm, width, limit in (("main", 20, 28), ("control", 12, 31)):
        schedule = [(i,p["data"]) for i,p in plans if p["arm"] == arm]
        batches = [(i,p["data"]) for i,p in closes if p["arm"] == arm]
        check(0 < len(schedule) == len(batches) <= limit, "missing or excess round")
        seen, incumbents, growth = set(), {}, []
        quota, decisions = Counter(), Counter()
        restarts = moved = before = reads = 0
        for g, ((start, plan), (end, batch)) in enumerate(zip(schedule, batches), 1):
            slots = plan["slots"]
            check(before < start < end < seals[arm][0] and batch["generation"] == g,
                  "round order")
            before = end
            ids = [i for i, (a, _, gen, stage, _) in trials.items()
                   if (a, gen, stage) == (arm, g, "train")]
            check(len(ids) == len(slots) == width, "wrong number of slots")
            covered.update(ids)
            entries, records = set(), {}
            counts = Counter()
            check(list(sorted(slots)) == [f"g{g:02}-s{i+1:02}" for i in range(width)],
                  "noncontiguous slots")
            for i in ids:
                a, request, _, _, ast = trials[i]
                paid, receipt = admissions[i]
                lock, outcome = local[i]
                check(start < paid < lock < end and receipt["arm"] == outcome["arm"] == a
                      and receipt["request_id"] == outcome["request_id"] == request,
                      "training ordering or binding")
                slot, row = slots[request], receipt["data"]
                check(slot["identity"] == ast == row["ast_hash"] and
                      slot["hypothesis"] == row["hypothesis_hash"] and
                      slot["island"] == row["island_id"], "unplanned evaluation")
                if slot["parent"] is None:
                    check(g == 1 and not row["parent_ids"] and row["mutation_type"] == "seed",
                          "unexpected seed")
                else:
                    check(row["parent_ids"] == [slot["parent"]["identity"]]
                          and row["mutation_type"] == "mutation"
                          and len(row["parent_trial_ids"]) == int(g > 1), "lineage mismatch")
                for parent in row["parent_trial_ids"]:
                    check(parent in admissions and trials[parent][0] == arm
                          and trials[parent][1] == slot["parent"]["request"] and trials[parent][2] < g
                          and trials[parent][4] == slot["parent"]["identity"],
                          "unpaid or foreign ancestor")
                counts[slot["island"]] += 1
                records[request] = outcome["data"]
                if records[request]["entered"]:
                    check(ast not in seen and arm == "main", "duplicate or foreign entry")
                    entries.add(request)
                seen.add(ast)
            allocated = counts if arm == "main" else {"control": 12}
            check(allocated == batch["quota"] == plan["allocation"]["quota"], "quota mismatch")
            check(entries == set(batch["entered"]), "entry mismatch")
            quota.update(counts)
            growth.append(len(seen))
            decisions.update(x["state"] for x in records.values())
            if batch["selected"]:
                check(g == len(schedule) and any(p["arm"] == arm and p["request_id"] == batch["selected"]
                      for _, p in attempts.values()), "unplanned validation")
                reads += 1
            if arm == "main":
                check(len(counts) == 3 and all(4 <= n <= 8 for n in counts.values()), "island cap")
                _reward(batch, plan, entries, records, incumbents)
                restarts += sum(x["restart"] for x in batch["restart"].values())
                moved += sum(abs(n-batch["fixed"][k]) for k, n in counts.items()) // 2
            else:
                check(len(batch["control"]["pool"]) <= 12, "pool capacity")
                restarts += batch["control"]["restart"]
        n = width*len(schedule)
        check(seals[arm][1] == n and reads == sum(p["arm"] == arm for _,p in attempts.values()),
              "arm totals")
        identities[arm] = seen
        summaries[arm] = dict(training=n, validation=reads, distinct=len(seen), repeats=n-len(seen),
                              cumulative_unique=growth, decisions=dict(decisions), restarts=restarts,
                              slots=dict(quota), moved=moved, occupied=len(incumbents))
    check(covered == set(admissions) and len(trials) <= 1000, "season totals")
    return dict(arms=summaries, charged=len(trials), build=policy["version"]["evaluator_version"],
                overlap=len(identities["main"] & identities["control"]),
                status="SCHEDULE_CHECKED", authorizes_mining=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("journal", type=Path)
    args = parser.parse_args()
    with closing(sqlite3.connect(args.journal.resolve().as_uri() + "?mode=ro", uri=True)) as con:
        print(json.dumps(audit(con), indent=2))
