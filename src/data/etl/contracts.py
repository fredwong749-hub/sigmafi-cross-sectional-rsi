"""Table contracts: the schema every ETL layer must satisfy.

A contract is frozen per dataset version. Changing a contract is a version
bump, never an in-place edit, so curated history stays reproducible.
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class ColumnSpec:
    name: str
    dtype: str  # pandas dtype family: 'string', 'float', 'int', 'bool', 'datetime'
    nullable: bool = True
    unit: str | None = None  # e.g. 'shares', 'USD', 'ratio', 'days'
    description: str = ""


@dataclass(frozen=True)
class TableContract:
    """Contract for one curated table.

    Dual-clock rule (design-v2 section 3.3): every row carries
    ``event_time`` (when the fact is about), ``market_available_at``
    (when the market could first know it) and ``corpus_available_at``
    (when our corpus ingested it). Backtests may only use rows with
    ``market_available_at <= decision_time``; the corpus clock exists to
    audit backfill selection bias, never to widen visibility.
    """

    name: str
    version: int
    columns: tuple[ColumnSpec, ...]
    primary_key: tuple[str, ...]
    event_time_col: str = "event_time"
    market_available_col: str = "market_available_at"
    corpus_available_col: str = "corpus_available_at"
    licence_class: str = "green"  # green / amber / red (data-universe-plan section 5)
    source: str = ""
    notes: str = ""

    @property
    def column_names(self) -> list[str]:
        return [c.name for c in self.columns]

    def spec(self, name: str) -> ColumnSpec | None:
        for c in self.columns:
            if c.name == name:
                return c
        return None


# Columns every curated table must carry, appended by the pipeline runner.
LINEAGE_COLUMNS: tuple[ColumnSpec, ...] = (
    ColumnSpec("event_time", "datetime", nullable=False,
               description="valid/event time the fact describes"),
    ColumnSpec("market_available_at", "datetime", nullable=False,
               description="first moment the market could know this row"),
    ColumnSpec("corpus_available_at", "datetime", nullable=False,
               description="when our corpus ingested this row (audit clock)"),
    ColumnSpec("source_dataset", "string", nullable=False),
    ColumnSpec("source_revision", "string", nullable=False,
               description="pinned source revision / vintage id"),
    ColumnSpec("etl_version", "string", nullable=False),
    ColumnSpec("licence_class", "string", nullable=False),
)
