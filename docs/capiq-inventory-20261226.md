# CapIQ 平台数据盘点（2026-12-26）

> internal — CapIQ 为 SigmaFi 平台内部数据（S&P Capital IQ 冻结导出），只进 Dropbox /SigmaFi-Data，不进公开仓库。

## 总览

- 物理位置（bt 容器只读挂载）：`/data/market-data/reference/capiq/`，平台产品 `reference.company_snapshot`
- 内容：Capital IQ company snapshot 导出（导出日 2026-08-04），平台 2026-11-28 拷贝落湖并逐文件 sha256 清单（`_manifests/20261128T042335Z.b6ff719c2655.json`）；2026-12-25 有一次 partial 复核 manifest（1 表）
- 状态：**frozen**（无 producer，judged 2026-12-26 仍为冻结导出）；**无财务报表**（income/balance/cashflow 不在此导出内，基本面报表走 ZipLime/EDGAR）
- 规模：83 张 manifest 表 + 1 张附带表（co_hgic）= 84 个表目录；合计 **97.6 GB**、**12,873,253,479 行**
- 本地探针（2026-12-26，pyarrow 逐文件 metadata）行数与平台 manifest 83/83 完全一致
- PIT 时钟：estimates/revisions 表带 fromdate/todate 版本区间（值生效→被替代），即平台 `reference.estimates` 的 PIT 语义来源；事件类带 event 日期字段；快照本身 as_of = 导出日 2026-08-04 的 vintage

## 分组汇总

| 组 | 表数 | GB | 行数 |
|---|---|---|---|
| ownership | 13 | 27.42 | 2,042,650,425 |
| transcripts | 9 | 21.95 | 89,199,503 |
| estimates | 8 | 16.18 | 4,185,389,455 |
| prices | 2 | 10.99 | 609,854,053 |
| estimate_revisions | 4 | 10.16 | 5,175,791,010 |
| key_developments | 6 | 5.80 | 103,856,678 |
| market_cap | 1 | 2.74 | 558,833,568 |
| events | 29 | 1.67 | 77,472,778 |
| identifiers | 11 | 0.65 | 25,548,856 |
| short_interest | 1 | 0.04 | 4,657,153 |

## 逐表清单

| 表 | 组 | 行数 | MB | 文件数 | 主要日期字段范围 |
|---|---|---|---|---|---|
| ciqtranscriptcomponent | transcripts | 86,977,081 | 21926.5 | 11 |  |
| ciqestimatenumericdata | estimates | 4,169,339,999 | 16046.8 | 8 | effectivedate: 2000-03-22→2026-07-17; todate: 2000-03-31→2079-06-06 |
| ciqpriceequity | prices | 606,429,984 | 10958.0 | 6 | pricingdate: 1968-01-02→2026-07-17 |
| ciqownportfolioholding | ownership | 735,809,116 | 9688.7 | 5 | fromdate: 2004-02-02→2026-03-31; todate: 2004-06-29→2026-03-30; holdingdate: 2004-01-31→2026-03-31 |
| ciqownissueholding | ownership | 638,784,193 | 9124.8 | 5 | holdingdate: 2004-01-13→2025-12-18 |
| ciqowncompanyholding | ownership | 628,723,697 | 7763.7 | 4 | holdingdate: 2004-01-31→2025-12-22 |
| ciqestimaterevision | estimate_revisions | 4,065,437,088 | 6418.8 | 4 | asofdate: 1994-12-10→2025-01-25 |
| ciqkeydev | key_developments | 32,961,402 | 5334.9 | 3 | speffectivedate: 2018-04-14→2025-10-31; sptodate: 2018-05-11→2025-11-01; announceddate: 1971-03-08→2025-09-09 |
| ciqestimaterevisiondaily | estimate_revisions | 1,110,353,910 | 3736.6 | 2 | asofdate: 2010-04-14→2025-01-17 |
| ciqmarketcap | market_cap | 558,833,568 | 2736.4 | 2 | pricingdate: 1972-12-13→2026-07-18 |
| ciqevent | events | 17,468,637 | 1019.3 | 1 | speffectivedate: 2018-08-12→2025-07-14; sptodate: 2019-09-01→2025-07-14; announceddate: 1991-06-25→2023-03-24 |
| ciqcompany | identifiers | 23,012,735 | 626.0 | 1 |  |
| ciqowninsidersummary | ownership | 9,265,521 | 389.6 | 1 | mintradedate: 1984-09-01→2017-04-05; maxtradedate: 1984-09-01→2017-04-05; filingdate: 2003-07-29→2022-12-02 |
| ciqkeydevtoobjecttoeventtype | key_developments | 40,072,142 | 366.0 | 1 | speffectivedate: 2018-04-14→2022-02-08; sptodate: 2018-04-17→2025-09-22 |
| ciqowninsiderdetail | ownership | 15,161,310 | 321.7 | 1 | mintradedate: 2001-08-12→2017-02-10; maxtradedate: 1987-02-27→2020-10-06; filingdate: 2003-07-30→2020-11-16 |
| ciqeventtoobjecttoeventtype | events | 19,395,555 | 190.3 | 1 | speffectivedate: 2018-08-12→2023-01-24; sptodate: 2019-03-20→2025-10-29 |
| ciqowninsideraggregatehist | ownership | 14,604,777 | 133.6 | 1 | monthenddate: 2004-05-31→2025-12-31 |
| ciqeventmeetinginfo | events | 1,884,464 | 112.5 | 1 | noticesentondateutc: 1900-01-01→2017-01-26 |
| ciqkeydevtosourcetype | key_developments | 30,822,867 | 100.3 | 1 |  |
| ciqeventcalladditionalinfo | events | 2,661,479 | 66.9 | 1 |  |
| ciqestimateperiod | estimates | 7,946,236 | 53.4 | 1 | periodenddate: 1992-03-31→2064-12-31; advancedate: 1994-10-30→2025-03-17 |
| ciqeventsource | events | 14,440,677 | 50.1 | 1 |  |
| ciqeventsplitinfo | events | 4,329,472 | 45.1 | 1 | speffectivedate: 2022-02-08→2025-11-21; sptodate: 2022-02-28→2025-08-21; exdate: 1992-01-02→2025-04-01 |
| ciqestimateconsensus | estimates | 5,705,097 | 44.5 | 1 |  |
| ciqeventicpresenterinfo | events | 1,504,629 | 40.7 | 1 |  |
| ciqeventcallbasicinfo | events | 2,661,479 | 38.9 | 1 | replaystartdateutc: 1900-01-01→2011-04-15; replaywebuntildateutc: 1900-01-01→2012-04-09; replayphoneuntildateutc: 1900-01-01→2011-04-30 |
| sec_shortint | short_interest | 4,657,153 | 36.3 | 1 | datadate: 2006-07-14→2025-02-14; splitadjdate: 2006-07-14→2025-02-14 |
| ciqestimatecoverage | estimates | 2,380,235 | 36.2 | 1 | analystoriginaldate: 1988-04-04→2026-07-09; analystexpirationdate: 1996-02-29→2079-06-06; brokeroriginaldate: 1988-04-04→2026-07-09 |
| ciqpriceequitydivadjfactor | prices | 3,424,069 | 31.0 | 1 | fromdate: 1960-12-01→1999-12-31; todate: 1971-01-03→1999-12-31 |
| ciqeventerinfo | events | 3,660,139 | 24.2 | 1 | speffectivedate: 2018-08-12→2025-11-03; sptodate: 2019-01-19→2025-11-03; quarterenddate: 2004-01-31→2011-12-31 |
| ciqeventicparticipantinfo | events | 1,719,070 | 19.2 | 1 | presentationdateutc: 2009-12-08→2012-04-05; replaystartdateutc: 2010-07-20→2011-12-14; replayenddateutc: 2010-07-31→2012-12-30 |
| ciqeventcallphoneinfo | events | 1,809,138 | 18.2 | 1 |  |
| ciqtranscript | transcripts | 1,662,282 | 17.9 | 1 | transcriptcreationdateutc: 2008-06-19→2024-08-19 |
| ciqeventtoevent | events | 1,250,231 | 13.7 | 1 | speffectivedate: 2018-08-12→2024-10-03; sptodate: 2019-01-19→2025-10-31 |
| ciqeventtranscribeflag | events | 2,039,494 | 13.0 | 1 | insertdateutc: 2017-06-13→2024-11-28; modifieddateutc: 2017-06-13→2024-11-28 |
| ciqeventictoicparticipant | events | 1,710,931 | 12.8 | 1 | speffectivedate: 2018-08-12→2018-08-12 |
| ciqtradingitem | identifiers | 1,308,671 | 11.5 | 1 |  |
| ciqsecurity | identifiers | 954,478 | 10.8 | 1 | securitystartdate: 1926-01-01→2026-06-23; securityenddate: 1965-11-01→2026-06-30 |
| ciqtranscriptperson | transcripts | 523,917 | 6.8 | 1 |  |
| ciqeventtotranscribetype | events | 832,810 | 6.1 | 1 | insertdateutc: 2017-08-08→2019-05-25 |
| ciqeventicinfo | events | 103,941 | 3.9 | 1 | conferenceenddateutc: 2007-02-12→2040-10-10 |
| ciqgvkeyiid | identifiers | 213,673 | 3.1 | 1 | symbolstartdate: 1965-10-01→2026-07-06; symbolenddate: 1965-09-30→2026-07-09 |
| ciqownholdingcompanysummary | ownership | 245,618 | 1.5 | 1 |  |
| ciqowninsideraggregate | ownership | 55,957 | 1.2 | 1 | datadate: 2026-02-12→2026-02-12 |
| ciqdataitem | identifiers | 11,412 | 0.5 | 1 |  |
| co_hgic | identifiers | 44,811 | 0.4 | 1 |  |
| ciqtranscriptdelayreason | transcripts | 36,174 | 0.3 | 1 | mostimportantdateutc: 2005-11-29→2025-05-02; newdateutc: 2012-02-13→2023-03-21 |
| ciqbrokerrecommendationscale | estimates | 15,783 | 0.1 | 1 |  |
| ciqexchange | identifiers | 2,958 | 0.1 | 1 |  |
| ciqestimatebroker | estimates | 1,953 | 0.0 | 1 |  |
| ciqeventlanguage | events | 481 | 0.0 | 1 |  |
| ciqkeydevcategorytype | key_developments | 139 | 0.0 | 1 |  |
| ciqownholdingperiod | ownership | 88 | 0.0 | 1 | periodstartdate: 2004-01-01→2025-10-01; periodenddate: 2004-03-31→2026-03-31 |
| ciqownholdingperiodhst | ownership | 88 | 0.0 | 1 | periodstartdate: 2004-01-01→2025-10-01; periodenddate: 2004-03-31→2026-03-31 |
| ciqkeydevtimezone | key_developments | 114 | 0.0 | 1 | announceddatetimezoneid: 1→114; announceddatetimezonename: AUS Centra→ZP6 - USSR |
| ciqeventcategorytoeventtype | events | 32 | 0.0 | 1 |  |
| ciqownsectransactiontype | ownership | 21 | 0.0 | 1 |  |
| ciqeventrelationshiptype | events | 26 | 0.0 | 1 |  |
| ciqtranscriptdelayreasontype | transcripts | 19 | 0.0 | 1 |  |
| ciqeventtype | events | 31 | 0.0 | 1 |  |
| ciqsymboltype | identifiers | 33 | 0.0 | 1 |  |
| ciqdataitemestimate | estimates | 145 | 0.0 | 1 |  |
| ciqtradingitemstatus | identifiers | 33 | 0.0 | 1 |  |
| ciqowninsidertransactiontype | ownership | 24 | 0.0 | 1 |  |
| ciqowninstitutiontype | ownership | 15 | 0.0 | 1 |  |
| ciqsecuritytype | identifiers | 25 | 0.0 | 1 |  |
| ciqtranscriptcollectiontype | transcripts | 12 | 0.0 | 1 |  |
| ciqeventperiodtype | events | 15 | 0.0 | 1 |  |
| ciqkeydevobjectroletype | key_developments | 14 | 0.0 | 1 |  |
| ciqtranscriptcomponenttype | transcripts | 8 | 0.0 | 1 |  |
| ciqcompanytype | identifiers | 27 | 0.0 | 1 |  |
| ciqtranscriptpresentationtype | transcripts | 5 | 0.0 | 1 |  |
| ciqestimaterevisionstype | estimate_revisions | 6 | 0.0 | 1 |  |
| ciqtranscriptspeakertype | transcripts | 5 | 0.0 | 1 |  |
| ciqeventobjectroletype | events | 14 | 0.0 | 1 |  |
| ciqeventconferencetype | events | 14 | 0.0 | 1 |  |
| ciqestimaterevisiontype | estimate_revisions | 6 | 0.0 | 1 |  |
| ciqeventtranscribetype | events | 4 | 0.0 | 1 |  |
| ciqestimateperiodtype | estimates | 7 | 0.0 | 1 |  |
| ciqeventmarketindicatortype | events | 3 | 0.0 | 1 |  |
| ciqeventmeetingreason | events | 4 | 0.0 | 1 |  |
| ciqeventsortorder | events | 5 | 0.0 | 1 |  |
| ciqeventstatus | events | 1 | 0.0 | 1 |  |
| ciqeventphonetype | events | 2 | 0.0 | 1 |  |

## 附带 CapIQ 派生目录（同在 reference/ 下，非快照 83 表）

| 目录 | GB | 说明 |
|---|---|---|
| capiq_keydev | 4.5 | 平台加工的 key developments（源 ciqkeydev） |
| capiq_market_cap_1d | 0.79 | 平台加工的日频市值（reference.market_cap:by_security 底座） |
| capiq_quotes_1d | 0.18 | 平台加工的日频报价 |

## 平台侧 CapIQ 来源产品（SDK 产品层，非本次原始导出范围）

reference.estimates / :revisions、reference.market_cap、equity.short_interest@capitaliq、equity.market_bars_1d@capitaliq、news.items@capitaliq、filing.transcripts、filing.13f@capitaliq、reference.issuer_events@capitaliq、reference.gics —— 均为上表快照的加工产品，已在 bt 平台可读；本次以下载原始快照 83 表 + 附带目录为准。
