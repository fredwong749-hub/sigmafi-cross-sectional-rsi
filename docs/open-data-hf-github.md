# Hugging Face / GitHub 公开数据（2026-12-24 查）

分级：A = 现在可用（234 只阶段）；B = 研究可用但 licence/PIT 有坑；C = 避开。

## A 级

### OpenSourceAP/CrossSection（HF）— 种子因子与安慰剂
212 个已发表 cross-sectional predictors + 114 placebos，firm-level characteristics 面板（5.54M 行 × 211 列）+ 日/月组合收益，CC BY 4.0，HF 直接下载，最新 release 2026.10。
用途：种子因子库、拥挤参照、安慰剂校准（placebo 现成）、evaluator 量级验证。月频为主，周频信号要自己重算，但定义和符号现成。
https://huggingface.co/datasets/OpenSourceAP/CrossSection

### Valuein（GitHub）— PIT 基本面免费层
SEC EDGAR 全量：19,000+ 公司（含退市）、1993 起、120.5M+ 标准化 facts，每条带 filing_date + accepted_at 毫秒、fact_id 溯源，Parquet/DuckDB。免费层：S&P 500 历史成员（含 former）5 年 + 全历史 benchmark 层注册免费；全 universe 付费。
用途：234 只阶段基本面 PIT 可直接用免费层验证；扩 2,500 只时评估付费层 vs Sharadar。
https://github.com/valuein/valuein

### Equibles（GitHub，AGPL）— 自托管监管数据
SEC filings/XBRL、13F、insider、国会交易、FINRA short data、FRED、CFTC/CBOE、日价，74 个 MCP tools，docker 自托管无 key。
用途：13F/Form4/short interest 管线参考实现或直接自托管补数。AGPL 注意传染性，只跑服务不嵌代码。
https://github.com/daniel3303/Equibles

### FINRA short interest（HF FinzData 样本 + 官方 API）
官方免费半月数据，HF 有近 12 个月样本（507K 行）。自己从 FINRA API 落库存 vintage 是正道。
https://huggingface.co/datasets/FinzData/finra-short-interest

## B 级

### defeatbeta/yahoo-finance-data（HF）
价格/报表/243K earnings transcripts/1.7M news/SEC 索引，定期刷新，约 4.8GB。Yahoo 来源 licence 存疑、非 PIT（报表重述、退市缺失）。
用途：transcripts/news 补语料覆盖（尤其尾部股票）、原型验证；不进正式回测面板。
https://huggingface.co/datasets/defeatbeta/yahoo-finance-data

### FNSPID（HF Zihan1004/FNSPID）
15.7M 新闻记录、4,775 家、1999–2023，带 ticker 和时间戳，CC BY-NC（非商业）。
用途：新闻信号历史研究、打分模型预训练/验证；商业实盘不能直接用，2023 后断档。
https://huggingface.co/datasets/Zihan1004/FNSPID

### Brianferrell787/financial-news-multisource（HF，gated）
57.1M 行新闻 1990–2025，24 个子集统一 schema，带 trading-date policy 防 look-ahead。非商业 licence。
用途：同 FNSPID，覆盖更全。
https://huggingface.co/datasets/Brianferrell787/financial-news-multisource

### kapilrao/SEC-EDGAR / PleIAs/SEC / eloukas/edgar-corpus（HF）
SEC 全文语料，kapilrao 约 43B tokens。用途：文本模型训练/实体解析金标辅助；信号回测用自有语料即可。

### K0D1Z/sp500-quantitative-dataset（GitHub）
S&P500 PIT 管线：历史成分反推 + EDGAR XBRL 按 filing date merge_asof + Tiingo 退市价。用途：管线代码参考，universe 只有 S&P500。
https://github.com/k0d1z/sp500-quantitative-dataset

### h0d4r1/historical-market-data（HF）
66.9GB parquet：1m 股票/期权 bars，含 Russell 2000 近似组（1,900 只）、short interest/volume。来源 Syncster，licence other、无准确性保证。
用途：微结构/成本建模原型；正式数据不能靠它。
https://huggingface.co/datasets/h0d4r1/historical-market-data

## C 级（避开）

- mito0o852/OHLCV-1m 等无 licence 的商业数据转存（Finnhub 来源）：法律风险 + 来源不明。
- quant-research-dataset（HF gated）：CRSP/Compustat/OptionMetrics 转存，要求自证 vendor 授权——没有 WRDS 授权就是侵权，别碰。
- 各种 Yahoo 爬取价做正式回测：退市缺失 = survivorship bias。

## 对计划的影响

234 只阶段基本零采购：OSAP 种子/安慰剂 + Valuein 免费层基本面 + 现有 Databento 行情 + FINRA 落库，即可跑通 evaluator。
扩 2,500 只时再决策：Valuein 付费层 vs Sharadar 商业版二选一（基本面），Norgate 补指数成分 PIT，ORTEX 补借券日频。
新闻/transcripts 公开集只做研究验证，实盘信号仍用自有语料（licence + 时效）。
