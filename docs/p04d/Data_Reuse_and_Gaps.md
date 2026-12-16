# QuantEvo P04-d — 现有量化数据复用与缺口审计报告（Track A: T01–T03）

- **审计产物**：`experiments/p04d/data_inventory.json`、`experiments/p04d/long_panel_manifest.json`
- **联网采集状态**：**0 次外部金融数据下载**（严格遵守 T03：Coding Agent 不执行联网采集，优先复用本地既有资产）
- **核心结论**：**本地已有数据完全足以支持 P04-d 的 16 年长周期因子研究、规模/行业中性化、2014–2025 PIT 基本面增量研究与最小完整策略回测**，不存在阻塞本阶段研发的硬性数据缺口。

## 一、本地已复用量化数据资产清单（只读复用）

| Asset ID | 来源项目 | 起止时间 | 交易日 / 期数 | 标的规模 | 核心字段与口径 | PIT 属性核查 |
|---|---|---|---|---|---|---|
| `TSCS-V2-EXT-NPZ-2009-2025` | `tscs-alpha` (TS-CSNet) | `2009-01-05`–`2025-12-31` | `4,130` 交易日 / `869` 周频快照 | `1,681` 历史中证500成分股 | `hfq_open/close`, `can_buy_open/can_sell_open`, `raw_float_mv` (`98.62%` 有效), `trailing_amt_20d`, `industry_id`, `bench_h00905`, `bench_000905`（零缺失） | 严格开盘可交易性（含历史板块涨跌停规则）；周频成分股快照；PIT 申万一级行业 |
| `TSCS-V2-EXT-DAILY-2009-2025` | `tscs-alpha` | `2009-01-05`–`2025-12-31` | `4,130` 交易日 / `870` 成员快照 | `1,681` 股（`473.5 MB`） | `bars_raw`（不复权 OHLCV、成交额、换手率 `turn`、`preclose`、`tradestatus`、`is_st`）、`bars_hfq`（后复权 OHLC）、`valuations`（`pe_ttm`, `pb_mrq`, `ps_ttm`, `float_mv`）、`industry_map_pit.parquet`、`000905`/`H00905` | **`industry_map_pit.parquet` 经核查为真实历史 PIT 申万一级行业**（`12,429` 条、`2,019` 个历史生效 `start_date`、`3,774/5,859` 股票含历史行业变迁，覆盖 `1,664/1,681 = 98.99%`）；`csindex_latest_weights.parquet` 显式标记 `pit_historical=False`，**严禁用于历史回测** |
| `TSCS-V2-HOLDOUT-2026` | `tscs-alpha` | `2026-01-09`–`2026-12-08` | `468` 交易日 / `47` 周频快照 | `553` 股（`17.2 MB`） | 同 V2 面板结构 | 仅作 2026 后期稳健性隔离观察（注：TS-CSNet 曾触达，非全局零暴露盲测） |
| `CSI500-ALPHA-DAILY-2014-2025` | `csi500-alpha` | `2014-06-03`–`2025-12-31` | `2,820` 交易日 | `1,323` 股（`178.0 MB`） | 合并日频表（含 `open_tradable`, `close_ok`, `bar_ok`） | `TSCS-V2-EXT-DAILY` 的 2014–2025 子集，保留交叉核验 |
| `DFL-PIT-QUARTERLY-2014-2025` | `dfl-csi-alpha` (CSI-DFL) | `2014Q1`–`2025Q4` | `48` 季报期 | 全 A `11,660` 标的（`353,064` 行） | `code, report_date, pub_date, roe, gross_margin, np_yoy, cfo_per_share, eps` | **`pub_date` 非空率 `100.0%`**（`2014-04-23`–`2026-11-23`），支持严格 `pub_date <= date` 公告日 PIT 对齐（注：未区分事后财报重述版本，已明确标注） |
| `QUANTEVO-P03-SLICE-2022-2023` | `QuantEvo` (P03) | `2022-01-04`–`2023-12-29` | `484` 交易日 | `729` 股（`7.3 MB`） | `hfq_open/close, volume, amount, tradable, in_csi500` | 已在 P01–P04-c 充分暴露，仅保留用于 RSI 跨阶段连续性对比 |

## 二、统一长期研究环境与冻结区间划分（T02）

通过 `quantevo/p04d/long_panel.py` 以**只读方式**读取 `tscs-alpha` 与 `dfl-csi-alpha` 本地文件，在工作区外 `.lab/p04d/panel_long_2009_2025.parquet` 构建带 SHA-256 血缘清单的统一标准化日频面板（绝不向 git 提交任何原始行情），并复用 `tscs_alpha.v2.backtest`（`quantevo/p04d/strategy_bridge.py`）作为最小策略回测引擎：

- **预热期（Warmup）**：`2009-01-05` — `2009-12-31`（滚动窗口预热）
- **早期历史研究区间（Early Research）**：`2010-01-04` — `2016-12-30`（7 年，覆盖牛熊与 2015 极端波动周期）
- **中期验证区间（Mid Validation）**：`2017-01-03` — `2021-12-31`（5 年，覆盖白马/成长/小盘风格切换）
- **后期稳健性区间（Late Robustness — 已暴露历史）**：`2022-01-04` — `2025-12-31`（4 年；明确标注已在 TS-CSNet 与 QuantEvo P01–P04 中暴露，**不宣称为独立零暴露盲测**）

## 三、明确剩余缺口与授权限制（无硬性阻塞）

| 缺口 ID | 优先级 | 缺口内容 | 当前替代与处理 | 是否阻塞 P04-d |
|---|---|---|---|---|
| `GAP-01` | 可选增强 | `2009Q1`–`2013Q4` 季报 PIT 财务数据（ROE/净利同比/CFO） | `2014Q1`–`2025Q4`（12 年）本地已齐备；`2009–2013` 具备日频 `pe_ttm/pb_mrq/ps_ttm/float_mv` + 量价 + 换手 + 行业 | **否**（可选移交） |
| `GAP-02` | 可选商业升级 | 历史日频中证500精确成分股权重与周内临时调仓日 | 本地已有 `870` 期周频成分股快照 + `H00905` 全收益/`000905` 价格指数；`csindex_latest_weights` 已禁用于历史回测 | **否**（需商业数据源） |
| `GAP-03` | 治理/许可 | 上游公开抓取数据（BaoStock/EastMoney）的云模型外发许可边界，以及独立私有盲测保管执行者 | 本地断网研究与策略回测不受限；外部云 LLM 仍严格限制在 `TrustedStatsService` HMAC 签名汇总统计回执边界内，不外发任何原始行情行或证券代码 | **否**（需负责人确认边界） |
