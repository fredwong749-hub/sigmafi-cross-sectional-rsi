"""Feature-field registry: the ETL -> evaluator/DSL interface.

A field enters the registry only after admission checks that look at
quality, never at returns (design-v2 section 4.3): PIT clock declared,
licence class declared, coverage measured, entity-link confidence
recorded. Registry changes are budget events: version bump + placebo
rerun, both arms get new fields simultaneously.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class FieldSpec:
    name: str
    table: str               # curated table providing the field
    family: str              # island family: value_quality/momentum_revision/event_text/...
    unit: str
    direction: str           # 'higher_better' / 'lower_better' / 'unknown'
    pit_lag_days: float      # event_time -> market_available_at typical lag
    coverage_rate: float     # measured on curated, 0..1
    licence_class: str       # green / amber / red
    sparse: bool = False     # sparse fields get missingness indicators
    entity_link_precision: float | None = None  # text-derived fields
    version: int = 1


def admission_errors(f: FieldSpec, *, production: bool = True) -> list[str]:
    errors = []
    if f.licence_class == "red" and production:
        errors.append("red licence field cannot enter production registry")
    if f.licence_class not in ("green", "amber", "red"):
        errors.append(f"unknown licence_class {f.licence_class}")
    if not (0.0 <= f.coverage_rate <= 1.0):
        errors.append("coverage_rate must be measured in [0,1]")
    if f.pit_lag_days < 0:
        errors.append("pit_lag_days negative: clock not declared honestly")
    if f.entity_link_precision is not None and f.entity_link_precision < 0.95:
        errors.append("entity link precision below 0.95 gate")
    if f.direction not in ("higher_better", "lower_better", "unknown"):
        errors.append(f"unknown direction {f.direction}")
    return errors


class FieldRegistry:
    def __init__(self, version: int = 1):
        self.version = version
        self._fields: dict[str, FieldSpec] = {}

    def register(self, f: FieldSpec, *, production: bool = True) -> None:
        errs = admission_errors(f, production=production)
        if errs:
            raise ValueError(f"field {f.name} rejected: {'; '.join(errs)}")
        if f.name in self._fields:
            raise ValueError(f"field {f.name} already registered; "
                             "bump registry version instead")
        self._fields[f.name] = f

    def names(self) -> list[str]:
        return sorted(self._fields)

    def by_family(self, family: str) -> list[FieldSpec]:
        return [f for f in self._fields.values() if f.family == family]
