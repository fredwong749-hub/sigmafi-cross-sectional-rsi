"""Point-in-time primitives for a single authorized input partition.

The caller supplies an immutable release, complete exchange sessions and
the applicable clocks. No reader defaults, private data access or fallback
from a received-data replay to an estimated historical replay.
"""

from __future__ import annotations

from dataclasses import dataclass, fields
from datetime import UTC, date, datetime
from enum import Enum
from hashlib import sha256
from typing import Callable, Generic, Iterable, Mapping, TypeVar


class MarketError(ValueError):
    """A missing or contradictory prerequisite. Never silently drop the SID."""


def utc(t: datetime) -> datetime:
    if not isinstance(t, datetime) or t.utcoffset() is None or t != t:
        raise MarketError("MISSING_OR_NAIVE_CLOCK")
    return t.astimezone(UTC)


class Mode(Enum):
    HISTORY = "history"
    FORWARD = "forward"


@dataclass(frozen=True)
class Clock:
    """Timestamps per source version. Public time includes the release floor."""

    public: datetime
    channel: datetime
    known: datetime
    permitted: datetime
    received: datetime | None = None
    persisted: datetime | None = None
    resolved: datetime | None = None
    checked: datetime | None = None
    ready: datetime | None = None

    def visible_at(self, mode: Mode) -> datetime:
        history = max(map(utc, (self.public, self.channel, self.known, self.permitted)))
        if mode is Mode.HISTORY:
            return history
        if mode is not Mode.FORWARD:
            raise MarketError("MODE_REQUIRED")
        received, saved, mapped, checked, done = map(
            utc, (self.received, self.persisted, self.resolved, self.checked, self.ready)
        )
        if saved < received or min(mapped, checked) < received or done < max(saved, mapped, checked):
            raise MarketError("PROCESSING_CLOCK_ORDER")
        return max(history, done)


T = TypeVar("T")


@dataclass(frozen=True)
class Revision(Generic[T]):
    # Key includes the economic identity within a single product and release.
    key: tuple
    sequence: int
    source_id: str
    clock: Clock
    value: T | None  # None is an explicit withdrawal, never an omitted payload.


@dataclass(frozen=True)
class Read:
    decision: datetime
    ceiling: datetime
    mode: Mode

    def __post_init__(self):
        if utc(self.decision) > utc(self.ceiling):
            raise MarketError("AS_OF_EXCEEDS_CEILING")
        if not isinstance(self.mode, Mode):
            raise MarketError("MODE_REQUIRED")

    def bucket(self, close: datetime) -> Read:
        return Read(min(utc(self.decision), utc(close)), self.ceiling, self.mode)

    def select(self, rows: Iterable[Revision[T]]) -> dict[tuple, Revision[T]]:
        """Filter each version before resolving precedence. Keep tombstones.

        Same-sequence conflicts block the partition even if the conflicting
        records arrive in different physical files. No source ID tie-break.
        """
        cutoff = utc(self.decision)
        seen = {}
        chosen = {}
        for row in rows:
            if row.clock.visible_at(Mode.HISTORY) > cutoff:
                continue
            if row.clock.visible_at(self.mode) > cutoff:
                continue
            if (not row.key or not row.source_id or type(row.sequence) is not int
                    or row.sequence < 0):
                raise MarketError("INVALID_REVISION_ID")
            k = (row.key, row.sequence)
            if k in seen and seen[k] != row:
                raise MarketError("REVISION_CONFLICT")
            seen[k] = row
            if row.key not in chosen or row.sequence > chosen[row.key].sequence:
                chosen[row.key] = row
        return chosen


@dataclass(frozen=True)
class Session:
    day: date
    start: datetime
    end: datetime

    def __post_init__(self):
        if utc(self.start) >= utc(self.end):
            raise MarketError("INVALID_SESSION")


@dataclass(frozen=True)
class Calendar:
    """Frozen regular sessions and independently approved weekly cutoffs."""

    version: str
    sessions: tuple[Session, ...]
    decisions: tuple[datetime, ...]

    def __post_init__(self):
        if not self.version or not self.sessions:
            raise MarketError("CALENDAR_REQUIRED")
        for a, b in zip(self.sessions, self.sessions[1:]):
            if a.day >= b.day or utc(a.end) > utc(b.start):
                raise MarketError("INVALID_CALENDAR")
        if any(utc(a) >= utc(b) for a, b in zip(self.decisions, self.decisions[1:])):
            raise MarketError("INVALID_SCHEDULE")

    def weekly(self, request: Read) -> int:
        at = utc(request.decision)
        if at not in map(utc, self.decisions):
            raise MarketError("NO_FROZEN_DECISION")
        for i in reversed(range(len(self.sessions))):
            if utc(self.sessions[i].end) <= at:
                return i
        raise MarketError("NO_SESSION")

    def previous(self, day: date) -> Session:
        for s in reversed(self.sessions):
            if s.day < day:
                return s
        raise MarketError("NO_SESSION")


@dataclass(frozen=True)
class Universe:
    day: date
    version: str
    members: tuple[str, ...]
    clock: Clock


def read_universe(reader: Callable[[date, Read], Universe], day: date, request: Read) -> Universe:
    """A true empty snapshot returns an empty tuple. Failures never do."""
    try:
        snapshot = reader(day, request)
    except Exception as error:
        raise MarketError("UNIVERSE_READER_FAILED") from error
    if (not isinstance(snapshot, Universe) or snapshot.day != day or not snapshot.version
            or snapshot.clock.visible_at(request.mode) > utc(request.decision)):
        raise MarketError("UNIVERSE_UNVERIFIED")
    if any(not sid for sid in snapshot.members) or len(set(snapshot.members)) != len(snapshot.members):
        raise MarketError("INVALID_MEMBERSHIP")
    return snapshot


@dataclass(frozen=True)
class Listing:
    symbol: str
    sid: str  # permanent share-class ID
    start: date
    end: date | None


def resolve_symbol(history: Iterable[Revision[Listing]], symbol: str, day: date,
                   request: Read) -> str:
    valid = []
    for version in request.select(history).values():
        item = version.value
        if item is None or item.symbol != symbol:
            continue
        if not item.sid or (item.end is not None and item.start >= item.end):
            raise MarketError("INVALID_LISTING")
        if item.start <= day and (item.end is None or day < item.end):
            valid.append(item.sid)
    if len(valid) != 1:
        raise MarketError("AMBIGUOUS_LISTING" if valid else "UNKNOWN_LISTING")
    return valid[0]


@dataclass(frozen=True)
class ReleaseKey:
    """Exact query identity for content reuse, including the permitted view."""

    request: Read
    bucket_end: datetime
    product: str
    release: str
    calendar: str
    universe: str
    actions: str
    permissions: str
    transform: str
    purpose: str
    field_manifest: str

    def __post_init__(self):
        if utc(self.bucket_end) > utc(self.request.decision):
            raise MarketError("FUTURE_BUCKET")
        if not all(getattr(self, f.name) for f in fields(self)):
            raise MarketError("INCOMPLETE_RELEASE_KEY")


def verify_release(expected: ReleaseKey, actual: ReleaseKey, required: set[str],
                   manifest: Mapping[str, str], payloads: Mapping[str, bytes],
                   *, transferred: bool, manifest_published: bool) -> None:
    """Verify received bytes, even for cached files, before granting reuse."""
    if transferred is not True or manifest_published is not True:
        raise MarketError("TRANSFER_INCOMPLETE")
    if expected != actual:
        raise MarketError("WRONG_QUERY")
    if not required or not required.issubset(manifest) or manifest.keys() != payloads.keys():
        raise MarketError("INCOMPLETE_MANIFEST")
    for name, digest in manifest.items():
        if sha256(payloads[name]).hexdigest() != digest:
            raise MarketError("CONTENT_MISMATCH")


def check_prefix(prefix: Mapping, replay: Mapping) -> None:
    """Compare canonical decision outputs (including selected revision IDs).

    Do not include settlement results or physical package identifiers here.
    Inputs must be value snapshots, not references to mutable evaluator state.
    """
    if not prefix or prefix.keys() != replay.keys():
        raise MarketError("PREFIX_SHAPE")
    for key in prefix:
        if prefix[key] != replay[key]:
            raise MarketError(f"PREFIX_CHANGED:{key}")
