"""Dataset tiers and Dropbox taxonomy for the bt daily sync.

Tier definitions follow FongFong's instruction (2026-12-24 18:32): every bt
dataset that fits the cross-sectional strategy moves to Dropbox, split by
the bt->Dropbox migration plan into

* **Tier A — move as-is.** Daily-or-slower, PIT-clean products exported in
  full for each trading day (the daily increment is small: full-market daily
  PV is ~0.3 MB/day parquet).
* **Tier B — aggregate on bt, then move.** Intraday / tick products whose
  raw form is far too large to relay (full-market L1 quotes ~6.5 GB/day).
  Aggregation happens inside the container; only the aggregate layer and
  event-window raw slices leave bt.
* **Tier C — never moves** (raw tick archives, raw per-contract option
  trades, live-feed history). Not listed here; see README.

Product facts (history floors, PIT traps) are from
``sigmafi-platform-map.md`` (handbook snapshot 2026-12-24). Reader strings
are ``module.function`` paths inside ``sigmafi_sdk`` per ``access/DATA.md``;
they are resolved lazily on bt and must be confirmed against the live
handbook on first connection — an unresolved reader is reported in the
manifest as ``skipped:no-reader`` instead of failing the run.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from functools import lru_cache
from zoneinfo import ZoneInfo

import exchange_calendars as xcals

# Dropbox taxonomy (must stay in sync with src/data/dropbox_sync.py CATEGORIES)
DROPBOX_BASE = "/SigmaFi-Data"
DROPBOX_CATEGORIES = {
    "pv-daily", "pv-minute", "orderbook", "fundamentals", "13f", "insider",
    "short-interest", "borrow", "estimates", "news", "transcripts",
    "filings-8k", "security-master", "curated", "quarantine", "reports",
    "manifests", "docs",
}

# bt-side staging area (only writable, persistent dir in the container)
REMOTE_OUT_ROOT = "/scratch/out/bt-sync"
REMOTE_JOBS_DIR = "jobs/bt_daily_sync"  # under /scratch, via bin/sf put

# Local staging + state
LOCAL_STAGING = "warehouse/bt-sync-staging"          # relative to project root
LOCAL_STATE = "warehouse/.bt-sync-state.json"
LOCAL_LOG = "warehouse/bt-sync-log.jsonl"

SOURCE_TAG = "sigmafi-bt"  # Dropbox subfolder: <category>/sigmafi-bt/<dataset>/...


@dataclass(frozen=True)
class DatasetSpec:
    """One product in the daily sync."""

    dataset: str            # platform product id, e.g. "equity.bars_1d:panel"
    tier: str               # "A" | "B"
    category: str           # Dropbox taxonomy category
    cadence: str            # "daily" | "semi-monthly" | "forward-daily" | "weekly-check"
    reader: str = ""        # sigmafi_sdk "module.function"; "" = no reader yet
    aggregate: str = ""     # tier B: key into aggregates.AGGREGATES
    notes: str = ""
    kwargs: dict = field(default_factory=dict)
    # Export order = hill-climbing prep priority (FongFong 2026-12-24 18:34):
    # 1 = evaluator consumes directly, 2 = signals/scores + book snapshots,
    # 3 = text index, 4 = everything else.
    priority: int = 4

    @property
    def slug(self) -> str:
        return self.dataset.replace(":", "__").replace("/", "_").replace("@", "_at_")


# ---------------------------------------------------------------------------
# Tier A — export as-is, one trading day at a time
# ---------------------------------------------------------------------------
TIER_A: tuple[DatasetSpec, ...] = (
    DatasetSpec("equity.bars_1d:panel", "A", "pv-daily", "daily",
                priority=1,
                reader="equity.bars",
                kwargs={"freq": "1d", "missing": "skip"},
                notes="日频 PV 主源，2017-11 起，全 security；total-return bar 在此；"
                      "导出走 symbols=None 全 panel（见 bt_export panel 适配器）"),
    DatasetSpec("equity.market_bars_1d:official", "A", "pv-daily", "daily",
                notes="官方 close；reader 待联调确认"),
    DatasetSpec("equity.liquidity_tiers", "A", "pv-daily", "daily",
                notes="日频流动性层 ~14,368 行/session"),
    DatasetSpec("index.bars_1d", "A", "pv-daily", "daily",
                reader="indexes.bars",
                notes="SPX/VIX 族日线；指数成分权重平台无此产品"),
    DatasetSpec("reference.universe:stocks", "A", "security-master", "daily",
                priority=1,
                reader="reference.universe",
                notes="PIT universe 主源，2018 起含退市，session 当日 04:00 ET 已知"),
    DatasetSpec("reference.security_master", "A", "security-master", "daily",
                priority=1,
                reader="reference.securities",
                notes="sid 主键；:identifiers/:backlog 非 PIT，不同步。"
                      "SDK 无 reference.security_master（2026-12-26 联调实测）："
                      "正解 reference.securities(None, as_of=) 返回全 master 快照"
                      "（2026-12-26 as_of 时 68,083 行 × 22 列）"),
    DatasetSpec("corpaction.events", "A", "security-master", "daily",
                priority=1,
                reader="events.corporate_actions",
                notes="公告研究取 max(known_at, 首个公开源)"),
    DatasetSpec("corpaction.payments", "A", "security-master", "daily",
                priority=1,
                notes="2003 起；reader 待联调确认"),
    DatasetSpec("equity.short_interest", "A", "short-interest", "semi-monthly",
                reader="fundamentals.short_interest",
                notes="FINRA 半月；settlement 后第 7 个 NYSE session 18:00 ET 可知；"
                      "无新 settlement 时导出器返回 no-new-data；"
                      "reader 2026-12-26 联调实测确认 fundamentals.short_interest"),
    DatasetSpec("equity.short_volume", "A", "short-interest", "daily",
                notes="仅 FINRA 场外，非全市场做空占比"),
    DatasetSpec("equity.borrow", "A", "borrow", "forward-daily",
                notes="半小时单 broker list，纯 forward 无历史——每日快照就是历史"),
    DatasetSpec("reference.estimates", "A", "estimates", "weekly-check",
                notes="CapIQ 冻结至 2026-07-23，无活源；周检有变更才落"),
    DatasetSpec("reference.estimates:revisions", "A", "estimates", "weekly-check",
                notes="CapIQ 冻结至 2025-02-10"),
    DatasetSpec("filing.13f", "A", "13f", "daily",
                notes="holdingdate 非 PIT，消费侧自加 >=45 天滞后"),
    DatasetSpec("news.items:backfill", "A", "news", "daily",
                priority=3,
                notes="只同步元数据索引（标题/时间/ticker 标签）；全文留 bt documents socket"),
    DatasetSpec("labels.forward", "A", "curated", "daily",
                priority=1,
                notes="平台无此产品（2026-12-26 联调实测：SDK 无 labels 模块、"
                      "catalog 无 labels.forward）——label 改自建：用 panel 的 "
                      "total-return bar 自算（含股息+退市收益），本 spec 保留占位，"
                      "无 reader，导出器记 skipped:no-reader"),
    # Priority 2: strategy signals/scores + book snapshots (hill-climbing
    # prep second wave — comparison baselines, not evaluator inputs).
    DatasetSpec("book.positions", "A", "curated", "forward-daily",
                priority=2,
                notes="platform socket book.positions() 当前持仓/盈亏快照；now 无 PIT，"
                      "每日落一张 forward 积累；reader 待联调确认"),
    DatasetSpec("signals.lines", "A", "curated", "daily",
                priority=2,
                notes="容器内 signals socket 不可用（access/AGENTS.md 明示）；网页端亦无导出通道。"
                      "平台开通前导出器记 skipped:no-reader"),
)

# Platform shared feature tables (15) — Tier A, category curated/features.
# Table list verified 2026-12-26 against the live features registry
# (sigmafi_sdk.features.spec.Spec().tables): exactly these 15 tables.
# Export goes through features.read with the *table id* in kwargs["ids"]
# (features.read accepts a table id and returns all of its features);
# there is no features.table reader in the SDK.
FEATURE_TABLES: tuple[str, ...] = (
    "equity_core.vol_1d", "equity_core.liquidity_1d", "equity_core.factor_1d",
    "equity_core.spread_1d", "equity_core.effective_spread_1d",
    "equity_core.liquidity_mini_1d",
    "equity_market.vol_1d", "equity_market.factor_1d",
    "equity_risk.exposures_1d", "equity_risk.factor_returns_1d",
    "equity_risk.specific_1d", "equity_risk.factor_cov_1d",
    "option_surface.surface_1d", "index_vol.market_vol_1d",
    "calendar.market_1d",
)
TIER_A += tuple(
    DatasetSpec(t, "A", "curated", "daily", reader="features.read", priority=1,
                kwargs={"ids": [t]},
                notes="平台共享特征，先查 handbook features 别自己重算；"
                      "features.read 按表 id 导出全表特征（2026-12-26 联调实测）")
    for t in FEATURE_TABLES
)

# ---------------------------------------------------------------------------
# Tier B — aggregate on bt, move only the aggregate (+ event-window raw)
# ---------------------------------------------------------------------------
TIER_B: tuple[DatasetSpec, ...] = (
    DatasetSpec("equity.market_bars_1m@tiger", "B", "pv-minute", "daily",
                reader="equity.bars", aggregate="minute_daily_features",
                kwargs={"freq": "1m", "missing": "skip"},
                notes="全 ticker 分钟线 2026 起（since_2018 子集有选名前视，截面慎用）；"
                      "落日频衍生 + 事件窗口分钟原始切片"),
    DatasetSpec("equity.market_quotes_1m@tiger", "B", "orderbook", "daily",
                aggregate="nbbo_1m",
                notes="NBBO ~1 行/秒；spread 高估 2-5x，聚合层标注口径；落 1min spread/depth/imbalance"),
    DatasetSpec("equity.trades", "B", "orderbook", "daily",
                aggregate="trades_1m",
                notes="全 ticker 成交；mega cap 有截断；落 1min 成交聚合"),
    DatasetSpec("option.eod", "B", "curated", "daily",
                aggregate="options_daily_summary",
                notes="top500 root 2018 起；落 root×session 汇总（量/OI/PC 比/IV 均值），逐合约留 bt"),
    DatasetSpec("option.greeks_eod", "B", "curated", "daily",
                aggregate="options_daily_summary",
                notes="仅 EOD greeks；与 option.eod 合并汇总"),
    DatasetSpec("option.open_interest", "B", "curated", "daily",
                aggregate="options_daily_summary",
                notes="OI 标 D 实为前日 close 当晨报告"),
)

ALL_DATASETS: tuple[DatasetSpec, ...] = TIER_A + TIER_B

BY_DATASET = {d.dataset: d for d in ALL_DATASETS}


def export_order(specs=ALL_DATASETS) -> list[DatasetSpec]:
    """Datasets in export order: hill-climbing prep priority first
    (evaluator inputs -> signals/book -> text index -> rest), tier A
    before B inside a priority band."""
    return sorted(specs, key=lambda s: (s.priority, s.tier, s.dataset))


def dropbox_path_for(spec: DatasetSpec, trade_date: str, filename: str) -> str:
    """Dropbox path: /SigmaFi-Data/<category>/sigmafi-bt/<slug>/<YYYY>/<file>."""
    return (f"{DROPBOX_BASE}/{spec.category}/{SOURCE_TAG}/{spec.slug}/"
            f"{trade_date[:4]}/{filename}")


def manifest_dropbox_path(trade_date: str) -> str:
    return f"{DROPBOX_BASE}/manifests/{SOURCE_TAG}/{trade_date}-manifest.json"


# ---------------------------------------------------------------------------
# Use the pinned XNYS schedule for the transport and regular-hours filters.
# It does not assign any market, receipt or strategy decision timestamps.
# ---------------------------------------------------------------------------
@lru_cache(maxsize=8)
def _calendar(year: int):
    # Include neighboring sessions even when Jan 1 and Dec 31 are closed.
    return xcals.get_calendar("XNYS", start=f"{year - 1}-12-01", end=f"{year + 1}-01-31")


def is_trading_day(d: date) -> bool:
    return _calendar(d.year).is_session(d)


def session_bounds(d: date) -> tuple[datetime, datetime] | None:
    """UTC [open, close) for XNYS regular trading, or None on a closed day."""
    if not is_trading_day(d):
        return None
    calendar = _calendar(d.year)
    return calendar.session_open(d), calendar.session_close(d)


def previous_trading_day(today: date | None = None,
                         holidays: frozenset[date] = frozenset()) -> date:
    """Last XNYS session before the NY date, excluding any extra closures."""
    d = (today or datetime.now(ZoneInfo("America/New_York")).date()) - timedelta(days=1)
    while d in holidays or not is_trading_day(d):
        d -= timedelta(days=1)
    return d


def as_of_for(trade_date: str) -> str:
    """Transport ceiling at 13 UTC on the next civil day (08 EST or 09 EDT).

    This limits the export read only. Every feature needs its own historical
    or forward visibility evidence and must respect the decision cutoff.
    """
    d = date.fromisoformat(trade_date) + timedelta(days=1)
    return f"{d.isoformat()}T13:00:00+00:00"
