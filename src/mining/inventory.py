"""Frozen P00 baseline and a definition-only P01b catalog. No panel reads."""
from __future__ import annotations

import csv
from collections import Counter
from importlib.metadata import version
from pathlib import Path
import json
import platform
from types import MappingProxyType

import yaml

ROOT = Path(__file__).resolve().parents[2]
SOURCE = "https://github.com/OpenSourceAP/CrossSection/blob/9f053398c4995651d822e90d81526d0644c6f3e5/SignalDoc.csv"
SIGNALDOC_BLOB = "f81cd7ae04eeb3c14eaf0cffd5b621f81ba5a73c"
FAMILIES = {"value", "momentum", "quality", "investment", "low_vol",
            "revision", "liquidity", "short"}
# Entry point or reason deferred. No inferred defaults and no activation of
# production thresholds by loading the config.
USES = {
    "horizon_days": "single: primary label horizon",
    "rebalance": "single: weekly decision clock",
    "ic.mean_ic_min": "scoring: diagnostic mean",
    "ic.icir_min": "scoring: diagnostic weekly ratio",
    "ic.newey_west_lags": "scoring: calendar lag",
    "ic.t_nw_screen": "scoring: diagnostic t",
    "ic.t_nw_live": "deferred: E04 conflict, holdout closed",
    "portfolio.net_sharpe_min": "deferred: weekly vs annualized unresolved",
    "portfolio.weekly_one_way_turnover_max": "single: target and actual diagnostics",
    "portfolio.cost_share_of_gross_max": "single: cost diagnostic",
    "multiple_testing.dsr_screen": "deferred: no cross-trial matrix in one candidate",
    "multiple_testing.dsr_live": "deferred: E04 conflict, holdout closed",
    "multiple_testing.pbo_max": "deferred: no batch, live threshold only",
    "multiple_testing.fdr_q": "deferred: no registered hypothesis family",
    "costs.impact_y": "single: execution.execute",
    "costs.borrow_fee_annual_ban": "single: execution.execute",
    "placebo.random_expressions": "deferred: P11b, not a single candidate",
    "placebo.max_screen_pass_rate": "deferred: P11b, two separate full cohorts",
}


class _Strict(yaml.SafeLoader):
    def construct_mapping(self, node, deep=False):
        result = super().construct_mapping(node, deep)
        if len(result) != len(node.value):
            raise ValueError("duplicate evaluator key")
        return result


def config(path=ROOT / "configs/evaluator.yaml"):
    data = yaml.load(path.read_text(encoding="utf8"), Loader=_Strict)
    values = {}
    for section, item in data.items():
        if "." in section:
            raise ValueError("invalid section")
        if isinstance(item, dict):
            values.update({f"{section}.{k}": v for k, v in item.items()})
        else:
            values[section] = item
    if values.keys() != USES.keys() or values["rebalance"] != "weekly":
        raise ValueError("configuration schema changed")
    for k, v in values.items():
        if k != "rebalance" and (type(v) not in (int, float) or not 0 < v < float("inf")):
            raise ValueError(k)
    if any(type(values[k]) is not int for k in
           ("horizon_days", "ic.newey_west_lags", "placebo.random_expressions")):
        raise ValueError("integer counts required")
    if values["horizon_days"] != 5:
        raise ValueError("unregistered horizon")
    return MappingProxyType(values)


def seeds(path=ROOT / "configs/seed_registry.csv"):
    from .dsl import compile_expression
    with path.open(encoding="utf8", newline="") as f:
        rows = list(csv.DictReader(f))
    groups = Counter(row["family"] for row in rows)
    if (set(groups) != FAMILIES or not all(3 <= n <= 6 for n in groups.values())
            or len({row["id"] for row in rows}) != len(rows)):
        raise ValueError("seed families or IDs")
    for row in rows:
        if (not all(v and v.strip() for v in row.values()) or row["sign"] not in ("1", "-1")
                or int(row["start"]) > int(row["end"])):
            raise ValueError("missing seed evidence")
        expr = row["expression"]
        if row["status"] != ("unavailable" if expr == "-" else "proxy_only"):
            raise ValueError("unverified original definition")
        if expr != "-":
            for arm in ("main", "control"):
                compile_expression(expr, arm=arm)
    return rows


def inventory():
    return dict(python=platform.python_version(),
                packages={p: version(p) for p in ("numpy", "scipy", "pandas", "pyarrow",
                                                  "exchange-calendars", "PyYAML", "duckdb", "pytest")},
                config={k: dict(value=v, consumer=USES[k]) for k, v in config().items()},
                seed_source=SOURCE, blob=SIGNALDOC_BLOB,
                seeds=Counter(r["status"] for r in seeds()))


if __name__ == "__main__":
    print(json.dumps(inventory(), indent=2))
