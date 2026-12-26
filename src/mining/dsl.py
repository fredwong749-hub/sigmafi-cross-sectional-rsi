"""T1: closed, typed factor grammar and evaluator for the fixture registry.

Only the trusted evaluator calls this module. The expression never supplies a
reader, a registry override, a membership mask, a timestamp or a target.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, replace
from datetime import datetime
from hashlib import sha256
from itertools import groupby
import json
from math import fsum, isfinite, prod, sqrt
from numbers import Real
import re
from types import MappingProxyType
from typing import Callable, Mapping

from .market import MarketError, utc

GRAMMAR = "t1-synthetic-1"
REGISTRY = "D-fixture-1"
WINDOWS = frozenset({"5", "21", "63", "126", "252"})
_ROLL = {"sum", "mean", "std", "lag", "delta", "cumret"}
_UNARY = {"neg", "rank", "zscore"}
_BINARY = {"add", "sub", "mul", "div", "neutral"}
_TOKEN = re.compile(r"[a-z][a-z0-9_]*|[0-9]+|[(),]|[ \n\t]+")
_ARITY = {**dict.fromkeys(_UNARY, 1), **dict.fromkeys(_BINARY | _ROLL, 2)}


class DslError(ValueError):
    """Static diagnostics (ordered), or a partition-level input failure."""

    def __init__(self, code, *other):
        self.code = code
        self.codes = tuple(dict.fromkeys((code, *other)))
        super().__init__(code)


def _digest(obj):
    return sha256(json.dumps(obj, separators=(",", ":"), sort_keys=True,
                             allow_nan=False).encode()).hexdigest()


@dataclass(frozen=True)
class Kind:
    unit: str
    daily: bool = False
    basis: str = ""


@dataclass(frozen=True)
class Field:
    kind: Kind
    island: str
    upstream: str


FIELDS = MappingProxyType({
    **dict.fromkeys(("assets", "book_eq", "debt"),
                    Field(Kind("USD", basis="stock"), "value", "D02,D11-D13")),
    **dict.fromkeys(("profit", "ocf", "sales"),
                    Field(Kind("USD", basis="flow"), "value", "D02,D11-D13")),
    "market_cap": Field(Kind("USD", basis="cap"), "value", "D02,D05,D10"),
    "ret": Field(Kind("ratio", True), "momentum", "D05,D07-D09"),
    "dvol": Field(Kind("USD", True, "volume"), "momentum", "D05,D07-D09"),
    "si_ratio": Field(Kind("ratio"), "momentum", "D10,D19"),
    **dict.fromkeys(("ins_buy", "ins_sell"),
                    Field(Kind("USD", True, "event"), "event", "D13,D14")),
    **dict.fromkeys(("n_buy", "n_sell"),
                    Field(Kind("Form4", True), "event", "D13,D14")),
    "n8k": Field(Kind("8-K", True), "event", "D13,D15"),
    "n13f": Field(Kind("manager", True), "event", "D02,D16-D17"),
    "industry": Field(Kind("category"), "", "D02,D04"),
})
SIGNALS = tuple(k for k in FIELDS if k != "industry")


@dataclass(frozen=True)
class Node:
    name: str
    args: tuple[Node, ...] = ()

    def walk(self):
        yield self
        for child in self.args:
            yield from child.walk()

    def render(self, *, canonical=True):
        if not self.args:
            return self.name
        args = [a.render(canonical=canonical) for a in self.args]
        if canonical and self.name in ("add", "mul"):
            args.sort()
        return f"{self.name}({','.join(args)})"


def _parse(source):
    if not isinstance(source, str) or not source:
        raise DslError("SYNTAX")
    tokens, pos = [], 0
    while pos < len(source):
        match = _TOKEN.match(source, pos)
        if not match:
            raise DslError("LEX")
        pos = match.end()
        if not match[0].isspace():
            tokens.append(match[0])
            if len(tokens) > 64:  # at most 15 atoms and 28 delimiters in a legal tree
                raise DslError("COMPLEXITY")
    tokens.append("")
    i = 0

    def parse():
        nonlocal i
        name = tokens[i]
        if name in ("(", ")", ",", ""):
            raise DslError("SYNTAX")
        i += 1
        if tokens[i] != "(":
            if name in _ARITY:
                raise DslError("SYNTAX")
            if name in ("latest", "as_of"):
                raise DslError("TIME_DENIED")
            if name not in FIELDS and not name.isdigit():
                raise DslError("FIELD_DENIED")
            return Node(name)
        if name not in _ARITY:
            raise DslError("OP_DISABLED")
        i += 1
        args = [parse()]
        while tokens[i] == ",":
            i += 1
            args.append(parse())
        if tokens[i] != ")" or len(args) != _ARITY[name]:
            raise DslError("SYNTAX")
        i += 1
        return Node(name, tuple(args))

    root = parse()
    if tokens[i]:
        raise DslError("SYNTAX")
    return root


def _span(node):
    """A daily event amount's aligned window, including nested lag offsets."""
    if not node.args:
        return (0, 0)
    left, right = _span(node.args[0])
    if node.name in _ROLL:
        n = int(node.args[1].name)
        if node.name == "lag":
            return left + n, right + n
        right += n if node.name == "delta" else n - 1
    return left, right


def _infer(node):
    """Return the numeric type and earliest required bucket (backwards)."""
    op = node.name
    if not node.args:
        if op == "industry" or op.isdigit():
            raise DslError("TYPE")
        return FIELDS[op].kind, 0
    x, back = _infer(node.args[0])
    if op == "neg":
        return x, back
    if op in ("rank", "zscore"):
        return Kind("score"), back
    right = node.args[1]
    if op in _ROLL:
        if right.name not in WINDOWS:
            raise DslError("WINDOW")
        if not x.daily or (op == "cumret" and node.args[0].name != "ret"):
            raise DslError("TYPE")
        n = int(right.name)
        return x, back + (n if op in ("lag", "delta") else n - 1)
    if op == "neutral":
        if right.name != "industry":
            raise DslError("TYPE")
        return replace(x, daily=False), back

    y, other = _infer(right)
    back = max(back, other)
    if x.unit != y.unit:
        raise DslError("TYPE")
    if op == "mul":
        if x.unit != "score":
            raise DslError("TYPE")
        return x, back
    if op == "div":
        if x.unit == "score" or (x.basis != y.basis and (x.basis, y.basis) not in
                                 (("flow", "stock"), ("stock", "cap"), ("flow", "cap"))):
            raise DslError("TYPE")
        return Kind("ratio", x.daily and y.daily), back
    if x.basis != y.basis:
        raise DslError("TYPE")
    if x.basis == "event" and _span(node.args[0]) != _span(right):
        raise DslError("TYPE")
    return replace(x, daily=x.daily and y.daily), back


@dataclass(frozen=True)
class Plan:
    original: str
    arm: str
    tree: Node
    fields: tuple[str, ...]
    parameters: int
    interactions: int
    island: str
    history: int
    offset: int
    priority: tuple[str, ...]
    parents: tuple[Plan, ...]
    positions: tuple[tuple[int, ...], ...]
    operation: str

    @property
    def canonical(self):
        return self.tree.render()

    @property
    def identity(self):
        return _digest((GRAMMAR, REGISTRY, self.offset, self.canonical))

    def receipt(self):
        return dict(original=self.original, canonical=self.canonical, identity=self.identity,
                    arm=self.arm, grammar=GRAMMAR, registry=REGISTRY, fields=self.fields,
                    field_count=len(self.fields), nodes=sum(1 for _ in self.tree.walk()),
                    parameters=self.parameters, interactions=self.interactions, island=self.island,
                    history=self.history, offset=self.offset, operation=self.operation,
                    parents=[p.identity for p in self.parents], positions=self.positions,
                    priority=self.priority)


def _substitute(node, path, replacement=None):
    if not path:
        return node if replacement is None else replacement
    i = path[0]
    if type(i) is not int or not 0 <= i < len(node.args):
        raise DslError("ISLAND")
    part = _substitute(node.args[i], path[1:], replacement)
    if replacement is None:
        return part
    return Node(node.name, node.args[:i] + (part,) + node.args[i+1:])


def _one_edit(before, after):
    if before == after:
        return False
    if before in after.args or after in before.args:
        return True  # add/remove a wrapper or a term
    if len(before.args) != len(after.args):
        return False
    if before.name != after.name:
        return before.args == after.args
    diffs = [(a, b) for a, b in zip(before.args, after.args) if a != b]
    return len(diffs) == 1 and _one_edit(*diffs[0])


def _island(tree, fields, arm, priority, parents, positions, operation, offset):
    counts = Counter(FIELDS[f].island for f in fields if f != "industry")
    if not counts:
        raise DslError("TYPE")
    for p in parents:
        if (not isinstance(p, Plan) or p.arm != arm or p.offset != offset
                or p.priority != priority):
            raise DslError("ISLAND")
    if operation == "new":
        if parents or positions or (arm == "main" and len(counts) > 1):
            raise DslError("ISLAND")
    elif operation in ("mutation", "migration"):
        if (len(parents) != 1 or positions or tree.render() == parents[0].canonical
                or not _one_edit(parents[0].tree, tree)):
            raise DslError("ISLAND")
        if operation == "migration" and (arm != "main" or set(counts) == {parents[0].island}):
            raise DslError("ISLAND")
        if operation == "mutation" and arm == "main" and set(counts) != {parents[0].island}:
            raise DslError("ISLAND")
    elif operation == "crossover":
        if (arm != "main" or len(parents) != 2 or len(positions) != 2 or
                parents[0].identity == parents[1].identity or not positions[0]):
            raise DslError("ISLAND")
        donor = _substitute(parents[1].tree, positions[1])
        if (tree.render() in {p.canonical for p in parents}
                or _substitute(parents[0].tree, positions[0], donor) != tree):
            raise DslError("ISLAND")
    else:
        raise DslError("ISLAND")
    winners = {k for k, n in counts.items() if n == max(counts.values())}
    if len(winners) == 1:
        return winners.pop()
    if (len(priority) != len(set(priority))
            or not set(fields).difference({"industry"}) <= set(priority)):
        raise DslError("ISLAND")
    return next(FIELDS[f].island for f in priority if f in fields and FIELDS[f].island in winners)


def compile_expression(expression: str, arm: str = "main", *, allowed=SIGNALS+("industry",),
                       offset: int = 0, priority=SIGNALS, operation="new",
                       parents=(), positions=()) -> Plan:
    """Static-only checks. The fixture priority order is not a live allocation rule.

    offset is the registry's fixed business-day delay for ret/dvol. The return
    reader supplies aligned returns, including evidence for both price endpoints.
    """
    tree = _parse(expression)
    nodes = list(tree.walk())
    fields = tuple(sorted({n.name for n in nodes if n.name in FIELDS}))
    parameters = sum(n.name in _ROLL for n in nodes)
    interactions = sum(n.name in ("mul", "div") for n in nodes)
    errors = []
    if len(nodes) > 15 or len(fields) > 3 or parameters > 2 or interactions > 1:
        errors.append("COMPLEXITY")
    try:
        _infer(tree)
    except DslError as e:
        errors.append(e.code)
    if (arm not in ("main", "control") or not set(fields) <= set(allowed)
            or type(offset) is not int or offset < 0):
        errors.append("FIELD_DENIED")
    priority, parents, positions = tuple(priority or ()), tuple(parents), tuple(map(tuple, positions))
    try:
        island = _island(tree, fields, arm, priority, parents, positions, operation, offset)
    except DslError as e:
        errors.append(e.code)
    if errors:
        raise DslError(*errors)
    history = max(n for _, n in _requirements(tree, offset))
    return Plan(expression, arm, tree, fields, parameters, interactions, island,
                history, offset, priority, parents, positions, operation)


def _requirements(node, offset, back=0):
    if not node.args:
        market = node.name in ("ret", "dvol")
        yield node.name, back + (offset if market else 0) + (node.name == "ret")
    elif node.name in _ROLL:
        yield from _requirements(node.args[0], offset, back + int(node.args[1].name)
                                 - (node.name not in ("lag", "delta")))
    else:
        for arg in node.args:
            yield from _requirements(arg, offset, back)


@dataclass(frozen=True)
class Cell:
    value: float | str | None
    visible_at: datetime
    source_id: str
    period: str | None = None
    reason: str = ""
    age_days: int | None = None
    coverage: int | None = None


@dataclass(frozen=True)
class Result:
    score: float | None
    reason: str
    visible_at: datetime
    lineage: str

    @property
    def valid(self):
        return self.score is not None


@dataclass(frozen=True)
class Evaluation:
    plan: Plan
    rows: dict[str, Result]
    raw: dict[str, float | None]
    decision_at: datetime
    reads: tuple[dict, ...]
    denominators: dict[str, int]
    evidence: dict[str, tuple]

    @property
    def scores(self):
        return {sid: r.score for sid, r in self.rows.items()}

    def receipt(self):
        return {**self.plan.receipt(), "decision_at": self.decision_at.isoformat(),
                "rows": {sid: dict(score=r.score, reason=r.reason, valid=r.valid,
                                   visible_at=r.visible_at.isoformat(), lineage=r.lineage)
                         for sid, r in self.rows.items()},
                "raw": self.raw, "reads": self.reads,
                "denominators": self.denominators, "evidence": self.evidence}


def _checked_time(t):
    try:
        return utc(t)
    except (MarketError, ValueError, OverflowError, TypeError):
        raise DslError("TIME_DENIED") from None


def _checked_number(value):
    if isinstance(value, bool) or not isinstance(value, Real):
        raise DslError("INPUT_BLOCK")
    try:
        value = float(value)
        return value if isfinite(value) else None
    except OverflowError:
        return None


def _arithmetic(op, a):
    x = a[0]
    if op == "neg":
        return -x
    if op == "add":
        return x + a[1]
    if op in ("sub", "delta"):
        return x - a[1]
    if op == "div":
        return x / a[1] if a[1] > 0 else None
    if op == "mul":
        return x * a[1]
    if op == "lag":
        return x
    if op == "cumret":
        return prod(1 + y for y in a) - 1
    if op == "sum":
        return fsum(a)
    mean = fsum(a) / len(a)
    if op == "mean":
        return mean
    if op == "std":
        return sqrt(fsum((y - mean)**2 for y in a) / (len(a) - 1))
    raise DslError("OP_DISABLED")


def _rank(values):
    pairs = sorted(values, key=values.get)
    n = len(pairs)
    start = 0
    scores = {}
    for _, keys in groupby(pairs, key=values.get):
        tied = list(keys)
        scores.update(dict.fromkeys(tied, (start + len(tied) / 2) / n))
        start += len(tied)
    return scores


def _checked_cell(cell, field, cutoff):
    if (not isinstance(cell, Cell) or not isinstance(cell.source_id, str)
            or not cell.source_id.strip() or not isinstance(cell.reason, str)):
        raise DslError("INPUT_BLOCK")
    t = _checked_time(cell.visible_at)
    if t > cutoff:
        raise DslError("TIME_DENIED")
    value, reason = cell.value, cell.reason
    if (cell.period is not None and not isinstance(cell.period, str)) or any(
            n is not None and (type(n) is not int or n < 0) for n in (cell.age_days, cell.coverage)):
        raise DslError("INPUT_BLOCK")
    if value is None:
        reason = reason or "MISSING"
    elif field == "industry":
        if not isinstance(value, str) or not value.strip():
            raise DslError("INPUT_BLOCK")
    else:
        kind = FIELDS[field].kind
        if kind.basis in ("flow", "stock") and (
                not isinstance(cell.period, str) or not cell.period.strip()):
            raise DslError("INPUT_BLOCK")
        value = _checked_number(value)
        if value is None:
            reason = "NONFINITE"
        elif ((field == "ret" and value < -1)
              or (field in ("dvol", "si_ratio", "ins_buy", "ins_sell") and value < 0)
              or (kind.unit in ("manager", "Form4", "8-K")
                  and (value < 0 or not value.is_integer()))):
            value, reason = None, "DOMAIN"
    return replace(cell, value=value, visible_at=t, reason=reason)


def evaluate(plan: Plan, *, sids: tuple[str, ...], decision_at: datetime, ceiling: datetime,
             pool_at: datetime, sessions: tuple[datetime, ...],
             reader: Callable[[str, int, datetime], Mapping[str, Cell]],
             pool_version="synthetic-pool-v1", data_version=None,
             calendar_version="synthetic-calendar-v1", mode=None,
             field_expiry: Mapping[str, datetime] | None = None) -> Evaluation:
    """Run a plan on an authorized partition. A fresh cache is local to this call.

    sessions contains the frozen sequence of trading closes ending at the
    selected anchor. Readers take a zero-based observation index, but the clock
    is determined by the unshifted bucket. Missing SIDs must have explicit
    cells so that a broken join cannot change the cross-sectional denominator.
    """
    if not isinstance(plan, Plan) or plan != compile_expression(
            plan.original, plan.arm, offset=plan.offset, operation=plan.operation,
            parents=plan.parents, positions=plan.positions, priority=plan.priority):
        raise DslError("INPUT_BLOCK")
    decision = _checked_time(decision_at)
    if field_expiry is not None:
        for f in plan.fields:
            if f in field_expiry and decision >= _checked_time(field_expiry[f]):
                raise DslError("FIELD_DENIED")
    pool_time = _checked_time(pool_at)
    if decision > _checked_time(ceiling) or pool_time > decision:
        raise DslError("TIME_DENIED")
    closes = tuple(map(_checked_time, sessions))
    if (not closes or closes[-1].date() > decision.date()
            or any(a.date() >= b.date() for a, b in zip(closes, closes[1:]))
            or (len(closes) > 1 and closes[-2] >= decision)):
        raise DslError("TIME_DENIED")
    if (not sids or not all(isinstance(s, str) and s.strip() for s in sids)
            or len(sids) != len(set(sids))):
        raise DslError("INPUT_BLOCK")
    from .snapshots import Snapshot
    source = getattr(reader, "__self__", None)
    if isinstance(source, Snapshot):
        if data_version is None:
            data_version = source.release
        if mode is None:
            mode = source.mode.value
        if (source.arm != plan.arm or source.purpose != "feature" or
                not set(plan.fields) <= source.fields or mode != source.mode.value or
                source.release != data_version or source.ceiling < decision):
            raise DslError("FIELD_DENIED")
        if set(sids) != set(source.members):
            raise DslError("POOL_MISMATCH")
    else:
        if data_version is None:
            data_version = "synthetic-data-v1"
        if mode is None:
            mode = "history"
    if mode not in ("history", "forward") or not all(
            isinstance(v, str) and v.strip() for v in (pool_version, data_version, calendar_version)):
        raise DslError("INPUT_BLOCK")
    members = tuple(sorted(sids))
    reads, denominators, proofs, cache = [], {}, {}, {}

    def proof(*args):
        digest = _digest(args)
        proofs[digest] = args
        return digest

    scope = proof("partition", plan.identity, mode, calendar_version, data_version)
    pool = proof("pool", scope, pool_version, members, pool_time.isoformat(), decision.isoformat())

    def leaf(field, bucket):
        obs = bucket - (plan.offset if field in ("ret", "dvol") else 0)
        if obs < 0:
            # No market call for a bucket preceding the supplied calendar.
            return dict.fromkeys(members, Cell(None, closes[0] if closes[0] < decision else decision,
                                                proof("warmup", scope, field, obs), reason="WARMUP"))
        cutoff = min(decision, closes[bucket]) if FIELDS[field].kind.daily else decision
        cells = reader(field, obs, cutoff)
        if not isinstance(cells, Mapping) or set(cells) != set(members):
            raise DslError("INPUT_BLOCK")
        values, sparse = {}, {}
        for sid in members:
            c = _checked_cell(cells[sid], field, cutoff)
            source = proof("field", scope, field, obs, closes[obs].isoformat(),
                           cutoff.isoformat(), sid, c.source_id, c.period, c.visible_at.isoformat(),
                           c.value, c.reason, c.age_days, c.coverage)
            values[sid] = replace(c, source_id=source)
            if FIELDS[field].island == "event":
                sparse[sid] = (c.value is None, c.age_days, c.coverage)
        reads.append(dict(field=field, observation=obs, bucket=bucket, as_of=cutoff.isoformat(),
                          sparse=sparse))
        return values

    def cross(node, children):
        x = children[0]
        op = node.name
        groups = {}
        for sid in members:
            if all(a[sid].value is not None for a in children):
                group = children[1][sid].value if op == "neutral" else ""
                groups.setdefault(group, {})[sid] = x[sid].value
        # Include exclusion evidence, not only the inputs of surviving members.
        ts = max([pool_time] + [c.visible_at for child in children for c in child.values()])
        key = proof(op, pool, *(a[s].source_id for a in children for s in members))
        label = node.render(canonical=False)
        denominators[label] = sum(len(g) for g in groups.values())
        out = {}
        for group, values in groups.items():
            n = len(values)
            scores, why = {}, ""
            if op == "neutral":
                denominators[f"{label}:{group}"] = n
            try:
                if op == "rank":
                    scores = _rank(values)
                    if len(set(values.values())) == 1:
                        why = "NO_VARIATION"
                elif n < 2:
                    why = "SMALL_GROUP" if op == "neutral" else "NO_VARIATION"
                else:
                    avg = fsum(values.values()) / n
                    scale = _arithmetic("std", list(values.values())) if op == "zscore" else 1
                    if not scale:
                        why = "NO_VARIATION"
                    else:
                        scores = {s: (v - avg) / scale for s, v in values.items()}
            except OverflowError:
                why = "NONFINITE"
            for sid in values:
                result, reason = scores.get(sid), why
                if result is not None and not isfinite(result):
                    result, reason = None, "NONFINITE"
                out[sid] = Cell(result, ts, key, period=x[sid].period, reason=reason)
        for sid in members:
            if sid not in out:
                why = x[sid].reason if x[sid].value is None else "UNKNOWN_GROUP"
                out[sid] = Cell(None, ts, key, reason=why)
        return out

    def calc(node, bucket):
        if not node.args:
            return leaf(node.name, bucket)
        op = node.name
        if op in _ROLL:
            n = int(node.args[1].name)
            if op == "lag":
                indices = [bucket - n]
            elif op == "delta":
                indices = [bucket, bucket - n]
            else:
                indices = range(bucket - n + 1, bucket + 1)
            children = [run(node.args[0], i) for i in indices]
        else:
            children = [run(a, bucket) for a in node.args]
        if op in ("neutral", "rank", "zscore"):
            return cross(node, children)
        out = {}
        for sid in members:
            inputs = [child[sid] for child in children]
            periods = {c.period for c in inputs if c.period and c.value is not None}
            if len(periods) > 1 and _infer(node.args[0])[0].basis in ("stock", "flow"):
                raise DslError("PERIOD_MISMATCH")
            period = next(iter(periods)) if len(periods) == 1 else None
            latest = max(c.visible_at for c in inputs)
            source = proof(op, *(c.source_id for c in inputs))
            reason = "|".join(dict.fromkeys(c.reason for c in inputs if c.value is None))
            value = None
            if not reason:
                try:
                    value = _arithmetic(op, [c.value for c in inputs])
                    if value is None:
                        reason = "DOMAIN"
                    elif not isfinite(value):
                        value, reason = None, "NONFINITE"
                except OverflowError:
                    reason = "NONFINITE"
            out[sid] = Cell(value, latest, source, period, reason)
        return out

    def run(node, bucket):
        key = (node, bucket)
        if key not in cache:
            cache[key] = calc(node, bucket)
        return cache[key]

    anchor = len(closes) - 1
    result = run(plan.tree, anchor)
    raw = run(plan.tree.args[0], anchor) if plan.tree.name in ("rank", "zscore") else result
    rows = {s: Result(v.value, v.reason, max(v.visible_at, pool_time), proof("row", pool, s, v.source_id))
            for s, v in result.items()}
    return Evaluation(plan, rows, {s: raw[s].value for s in members}, decision, tuple(reads),
                      denominators, proofs)
