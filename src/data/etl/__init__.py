"""Data ETL: raw (immutable) -> staging clean -> curated PIT -> features.

Spec: data-etl-architecture.md. Verification gates in validate.py;
dataset pipelines in pipelines.py; field registry in registry.py.
"""
from .contracts import ColumnSpec, TableContract
from .registry import FieldRegistry, FieldSpec, admission_errors
from .validate import ValidationReport, check_pit, pit_asof

__all__ = ["ColumnSpec", "TableContract", "FieldRegistry", "FieldSpec",
           "admission_errors", "ValidationReport", "check_pit", "pit_asof"]
