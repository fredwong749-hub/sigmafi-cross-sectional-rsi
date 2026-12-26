"""P03. In-process, purpose-limited snapshots for the trusted evaluator.

The evaluator constructs these objects, never sends them to the proposer,
and passes only a feature reader to the interpreter. There is no raw reader,
implicit 'latest' query, cross-purpose fallback or shared value cache.
Deployment still needs independently enforced identities and storage ACLs.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass, field as internal
from datetime import date, datetime, time, timedelta
from math import fsum, isfinite
from types import MappingProxyType
from typing import Iterable, Mapping
from zoneinfo import ZoneInfo

from .market import Clock, MarketError, Mode, Read, Revision, utc

_STATEMENT = frozenset("assets book_eq debt profit ocf sales".split())
ALLOWED = MappingProxyType({
    "feature": _STATEMENT | frozenset("market_cap ret dvol si_ratio ins_buy ins_sell "
                                      "n_buy n_sell n8k n13f industry".split()),
    "execution": frozenset("vwap adv sigma spread fee locate recall financing price "
                           "volume commission".split()),
    "outcome": frozenset("gross net dividend delisting control split".split()),
})


def _text(s):
    return isinstance(s, str) and bool(s.strip())


def _numeric(x):
    return isinstance(x, (float, int)) and not isinstance(x, bool) and isfinite(x)


def _members(sids):
    ids = tuple(sids)
    if not ids or not all(map(_text, ids)) or len(set(ids)) != len(ids):
        raise MarketError("INVALID_MEMBERSHIP")
    return ids


@dataclass(frozen=True, slots=True)
class Datum:
    """An already mapped observation. None denotes an explicit tombstone."""

    sid: str
    field: str
    observation: int
    value: float | str | None
    clock: Clock
    source_id: str
    period: str | None = None
    sequence: int = 0
    expires_at: datetime | None = None
    age_days: int | None = None
    coverage: int | None = None


@dataclass(frozen=True, slots=True, init=False, repr=False, eq=False)
class Snapshot:
    release: str
    members: tuple[str, ...]
    ceiling: datetime
    mode: Mode
    fields: frozenset[str]
    arm: str
    purpose: str
    locked_at: datetime | None
    _index: Mapping
    _limits: Mapping | None
    _refused: list[str] = internal(default_factory=list)

    def __init__(self, release, members, rows: Iterable[Datum], ceiling, mode, fields, *,
                 arm="main", purpose="feature", locked_at=None, bucket_limits=None):
        members, fields, ceiling = _members(members), frozenset(fields), utc(ceiling)
        if (not _text(release) or arm not in ("main", "control")
                or not isinstance(mode, Mode) or purpose not in ALLOWED
                or not fields or not fields <= ALLOWED[purpose]):
            raise MarketError("FIELD_DENIED")
        if purpose != "feature":
            if locked_at is None or utc(locked_at) > ceiling:
                raise MarketError("LOCK_REQUIRED")
            locked_at = utc(locked_at)
        elif locked_at is not None:
            raise MarketError("UNEXPECTED_LOCK")
        limits = None
        if bucket_limits is not None:
            limits = MappingProxyType({k: utc(v) for k, v in bucket_limits.items()})
        index = defaultdict(list)
        ids = set(members)
        for row in rows:
            if (not isinstance(row, Datum) or row.sid not in ids or row.field not in fields
                    or type(row.observation) is not int or row.observation < 0
                    or not isinstance(row.clock, Clock)):
                raise MarketError("INVALID_PARTITION")
            index[row.field, row.observation].append(
                Revision((row.sid,), row.sequence, row.source_id, row.clock, row))
        for key, value in dict(release=release, members=members, ceiling=ceiling,
                               mode=mode, fields=fields, arm=arm, purpose=purpose,
                               locked_at=locked_at, _limits=limits, _refused=[],
                               _index=MappingProxyType({k: tuple(v) for k, v in index.items()})
                               ).items():
            object.__setattr__(self, key, value)

    @property
    def denials(self):
        return tuple(self._refused)

    def _selected(self, field, observation, as_of, role, arm):
        try:
            if (role != "evaluator" or arm not in (None, self.arm)
                    or not _text(field) or field not in self.fields):
                raise MarketError("FIELD_DENIED")
            key = field, observation
            if type(observation) is not int or observation < 0:
                raise MarketError("BAD_BUCKET")
            at = utc(as_of)
            query = Read(at, self.ceiling, self.mode)
            if self._limits is not None and (key not in self._limits or at > self._limits[key]):
                raise MarketError("BUCKET_DENIED")
            if self.locked_at is not None and at < self.locked_at:
                raise MarketError("LOCK_REQUIRED")
            selected = {}
            for item in query.select(self._index.get(key, ())).values():
                row = item.value
                if not _text(row.source_id):
                    raise MarketError("INVALID_REVISION_ID")
                if row.value is not None and (
                    not (_text(row.value) if field == "industry" else _numeric(row.value))
                    or (field in _STATEMENT and not _text(row.period))
                ):
                    raise MarketError("INVALID_VALUE")
                if row.expires_at is not None:
                    utc(row.expires_at)
                selected[row.sid] = row
            return {sid: selected[sid] for sid in self.members if sid in selected}
        except MarketError as error:
            self._refused.append(str(error))
            raise

    def read(self, field, observation, as_of=None, *, role="evaluator", arm=None):
        """Evaluators only. Keep absent IDs in the frozen denominator."""
        chosen = self._selected(field, observation, as_of, role, arm)
        return {s: r for s, r in chosen.items() if r.value is not None and
                (r.expires_at is None or utc(as_of) < utc(r.expires_at))}

    def reader(self, field, observation, as_of=None):
        """DSL adapter. A non-feature handle cannot be used even for a valid field."""
        if self.purpose != "feature":
            self._refused.append("FIELD_DENIED")
            raise MarketError("FIELD_DENIED")
        chosen = self._selected(field, observation, as_of, "evaluator", self.arm)
        from .dsl import Cell

        def cell(row):
            # Never fall back to an older row after withdrawal or expiry.
            if row is None:
                why = "WARMUP" if field == "ret" and observation == 0 else "MISSING"
                return Cell(None, utc(as_of), "missing", reason=why)
            visible = row.clock.visible_at(self.mode)
            if row.value is None:
                return Cell(None, visible, row.source_id, reason="WITHDRAWN")
            if row.expires_at is not None and utc(as_of) >= utc(row.expires_at):
                return Cell(None, utc(as_of), row.source_id, reason="EXPIRED")
            return Cell(row.value, visible, row.source_id, period=row.period,
                        age_days=row.age_days, coverage=row.coverage)
        return {sid: cell(chosen.get(sid)) for sid in self.members}


@dataclass(frozen=True)
class Event:
    """Normalized non-derivative P/S trades, 8-K items, or mapped 13F shares."""

    sid: str
    kind: str
    chain: str
    line: str
    clock: Clock
    amount: float | None = None
    manager: str = ""
    quarter_end: date | None = None
    sequence: int = 0


def event_bucket(events: Iterable[Event], sid: str, start: datetime, end: datetime,
                 mode: Mode, *, complete: bool) -> dict[str, float | None]:
    """First visible events in (start, end] from full historical chains.

    Input must include predecessor events. Complete means the entire relevant
    source history has been reconciled through the bucket cutoff. The supplied
    clock includes vendor embargoes and any date-precision adjustment.
    """
    start, end = utc(start), utc(end)
    if end <= start or not _text(sid) or not isinstance(mode, Mode):
        raise MarketError("BAD_BUCKET")
    if complete is not True:
        return dict.fromkeys(("n_buy", "n_sell", "ins_buy", "ins_sell", "n8k", "n13f"))
    visible = {}
    for event in events:
        if event.sid != sid or event.clock.visible_at(Mode.HISTORY) > end:
            continue
        at = event.clock.visible_at(mode)
        if at > end:
            continue
        if (event.kind not in ("P", "S", "8K", "13F") or not _text(event.chain)
                or not _text(event.line) or type(event.sequence) is not int or event.sequence < 0):
            raise MarketError("BAD_EVENT")
        if event.kind == "13F":
            if (not _text(event.manager) or type(event.quarter_end) is not date
                    or not _numeric(event.amount) or event.amount < 0):
                raise MarketError("BAD_HOLDING")
            date_floor = event.quarter_end + timedelta(days=45)
            at = max(at, utc(datetime.combine(date_floor, time(), ZoneInfo("America/New_York"))))
            if at > end:
                continue
        # Distinguish original line IDs from the enclosing filing. Repeated
        # deliveries have identical economic content but may have later clocks.
        group = "4" if event.kind in ("P", "S") else event.kind
        key = group, event.chain, event.line, event.sequence
        if key in visible:
            seen_at, old = visible[key]
            if (old.kind, old.amount, old.manager, old.quarter_end) != (
                    event.kind, event.amount, event.manager, event.quarter_end):
                raise MarketError("EVENT_CONFLICT")
            if seen_at <= at:
                continue
        visible[key] = at, event

    # First-positive is evaluated per manager/quarter even if a correction
    # introduced the first positive holding. P/S and 8-K corrections never add
    # another original filing. Only original Form 4 lines enter turnover.
    earliest = {}
    trades = defaultdict(list)
    for at, event in visible.values():
        if event.kind == "13F":
            if not event.amount:
                continue
            key = ("13F", event.manager, event.quarter_end)
        else:
            if event.sequence:
                continue
            key = (event.kind, event.chain)
            if event.kind != "8K" and start < at:
                trades[event.kind].append(event.amount)
        earliest[key] = min(at, earliest.get(key, at))
    counts = Counter(k[0] for k, at in earliest.items() if start < at)
    result = {"n8k": counts["8K"], "n13f": counts["13F"]}
    for kind, direction in (("P", "buy"), ("S", "sell")):
        amounts = trades[kind]
        result["n_" + direction] = counts[kind]
        result["ins_" + direction] = (fsum(sorted(abs(x) for x in amounts))
                                      if all(map(_numeric, amounts)) else None)
    return result


@dataclass(frozen=True)
class ShortReport:
    """One FINRA observation or an unsuccessful fetch. Shares omit inferred shorts."""

    sid: str
    settlement: date
    source_id: str
    status: int
    sequence: int = 0
    shares: int | None = None
    clock: Clock | None = None
    expires_at: datetime | None = None
    correction: bool = False
    checked_at: datetime | None = None


def short_balance(history: Iterable[ShortReport], sid: str, sessions: tuple[date, ...],
                  request: Read) -> tuple[int | None, tuple[str, ...]]:
    """Return stock of short shares and acquisition failures, both separately.

    sessions is the complete pinned XNYS calendar starting by the oldest
    settlement date. The statutory/source floor never proves channel receipt.
    """
    if (not sessions or not _text(sid) or any(type(d) is not date for d in sessions)
            or tuple(sorted(set(sessions))) != sessions):
        raise MarketError("INVALID_CALENDAR")
    ny = ZoneInfo("America/New_York")
    now = utc(request.decision)
    failures, rows = set(), []
    for r in history:
        if r.sid != sid:
            continue
        if r.status != 200:
            if utc(r.checked_at) <= now:
                failures.add(r.source_id)
            continue
        if r.settlement > now.astimezone(ny).date():
            continue
        if r.settlement < sessions[0]:
            raise MarketError("INCOMPLETE_CALENDAR")
        later = [s for s in sessions if s > r.settlement]
        if len(later) < 7:
            if now.astimezone(ny).date() <= sessions[-1]:
                continue
            raise MarketError("INCOMPLETE_CALENDAR")
        floor = datetime.combine(later[6], time(18), ny)
        if r.correction:
            floor = max(floor, datetime(2026, 12, 7, tzinfo=ny))
        if utc(floor) > now:
            continue
        if r.clock is None or r.expires_at is None:
            raise MarketError("BAD_FINRA_CLOCK")
        rows.append(Revision((sid, r.settlement), r.sequence, r.source_id, r.clock, r))
    visible = request.select(rows)
    balance = None
    if visible:
        current = visible[max(visible)].value
        if type(current.shares) is not int or current.shares < 0:
            raise MarketError("BAD_SHARES")
        if now < utc(current.expires_at):
            balance = current.shares
    return balance, tuple(sorted(failures))


def single_quarter(history: Iterable[Revision[float]], sid: str, concept: str, year: int,
                   quarter: int, scope: str, unit: str, request: Read) -> float | None:
    """D11. Canonical YTD key: SID, concept, fiscal year, quarter, scope, unit."""
    if (type(quarter) is not int or not 1 <= quarter <= 4 or type(year) is not int
            or not all(map(_text, (sid, concept, scope, unit)))):
        raise MarketError("BAD_FISCAL_KEY")
    keys = [(sid, concept, year, q, scope, unit)
            for q in range(quarter, max(0, quarter - 2), -1)]
    selected = request.select(row for row in history if row.key in keys)
    if any(k not in selected or selected[k].value is None for k in keys):
        return None
    if not all(_numeric(selected[k].value) for k in keys):
        raise MarketError("BAD_STATEMENT")
    return selected[keys[0]].value - (selected[keys[1]].value if quarter > 1 else 0)


@dataclass(frozen=True)
class DuplicateReport:
    annual_excess: int
    total_excess: int
    repeated_groups: int
    implicated_rows: int


def duplicate_report(keys: Iterable[tuple[int, tuple]], *, same_year_required=False):
    """Retain all raw row locators upstream. Never drop a row using this count."""
    annual, total = set(), Counter()
    for year, key in keys:
        if type(year) is not int or not isinstance(key, tuple) or not key or None in key:
            raise MarketError("INCOMPLETE_PHYSICAL_KEY")
        annual.add((year, key))
        total[key] += 1
    if same_year_required and len(annual) != len(total):
        raise MarketError("CROSS_YEAR_KEY")
    implicated = [n for n in total.values() if n > 1]
    return DuplicateReport(total.total() - len(annual), total.total() - len(total),
                           len(implicated), sum(implicated))


@dataclass(frozen=True, order=True)
class FileStamp:
    path: str
    version: str
    size: int
    sha256: str

    def __post_init__(self):
        if (not _text(self.path) or not _text(self.version) or type(self.size) is not int
                or self.size < 0 or not _text(self.sha256) or len(self.sha256) != 64
                or set(self.sha256) - set("0123456789abcdef")):
            raise MarketError("INVALID_MANIFEST_ENTRY")


def reconcile_files(upstream: Iterable[FileStamp], warehouse: Iterable[FileStamp],
                    received: Iterable[FileStamp]) -> dict:
    """D43 differences, including wrong versions/sizes/digests as replacements.

    Inputs are independent inventories of inspected files. For byte-level
    validation before use see market.verify_release. This comparison requires
    unchanged transfers, separate manifests are required after transformations.
    """
    def inventory(files):
        items = tuple(files)
        if (not all(isinstance(x, FileStamp) for x in items)
                or len({x.path for x in items}) != len(items)):
            raise MarketError("AMBIGUOUS_FILE")
        return set(items)
    base = inventory(upstream)
    if not base:
        raise MarketError("MISSING_RELEASE")
    return {stage: {"missing": tuple(sorted(base - files)), "extra": tuple(sorted(files - base))}
            for stage, files in (("warehouse", inventory(warehouse)),
                                 ("received", inventory(received))) if base != files}


@dataclass(frozen=True)
class Coverage:
    total: int
    prices: int
    listed: int
    actions: int
    filings: int

    @property
    def passed(self):
        return (self.total > 0 and self.prices == self.listed == self.actions == self.total
                and 100 * self.filings >= 95 * self.total)


def coverage(members, *, prices, listed, actions, filings) -> Coverage:
    """Per decision. Each set represents verified status, including known absences."""
    base = set(_members(members))
    counts = []
    for status in (prices, listed, actions, filings):
        rows = tuple(status)
        if not set(rows) <= base or len(rows) != len(set(rows)):
            raise MarketError("COVERAGE_KEY")
        counts.append(len(rows))
    return Coverage(len(base), *counts)
