# QuantEvo V1.0 数据准备协议与合法替代方案

QuantEvo 公开仓库**不包含任何受限供应商行情数据、个股私有缓存或 API 密钥**。系统严格区分两种运行数据模式，确保任何外部开发者在零私有数据条件下即可完整运行和复现，同时也为拥有合法授权数据的研究用户提供标准接入协议。

---

## 一、Mode 1：零数据离线演示模式（开箱即用）

运行以下命令无需任何外部行情文件或 API Key：

```bash
quantevo demo
quantevo verify --main "neutral(-rolling_std(safe_div(hfq_close, hfq_open) - 1, 20))" \
                --challenge "neutral(-rolling_std(safe_div(hfq_open, lag(hfq_close, 1)) - 1, 20))"
quantevo replay
```

- **内置合成面板生成器**（`quantevo.v1.config.generate_synthetic_market_panel`）：确定性生成包含 `360` 个交易日 × `80` 只虚拟标的（`SYN0000`–`SYN0079`，含动态活跃成员、停牌掩码、8 个虚拟行业、隔夜/日内收益结构与波动率聚集特征）的日频宽表。
- **明确标识边界**：所有基于合成面板的输出均强制标注 `OFFLINE_SYNTHETIC_DEMO` / `SYNTHETIC_DEMO_PANEL`，仅用于验证双引擎计算、前缀因果性、费用敏感性与确定性可信报告链路，**严禁冒充真实市场表现**。

---

## 二、Mode 2：接入合法授权日频行情面板

若您拥有合法授权的 A 股或自定义股票池日频历史数据（例如来自您自行购买/授权的开源或商业数据源），请将其转换为单个 NumPy 压缩宽表文件 `wide_cache_2009_2025.npz`，并通过环境变量 `QUANTEVO_DATA_DIR` 或 `QUANTEVO_PANEL_NPZ` 指向该路径。

### 2.1 必需字段与张量协议

设交易日数量为 `T`（按升序排列）、股票数量为 `N`，`.npz` 文件须包含以下键：

| 键名 | 类型与形状 | 口径与金融语义要求 |
| :--- | :--- | :--- |
| `dates` | `str[T]` (`YYYY-MM-DD`) | 严格递增的交易日历字符串 |
| `codes` | `str[N]` | 标的标识符数组（本地保存，外发防火墙禁止向外部模型发送个股标识） |
| `hfq_open` | `float64[T, N]` | 后复权开盘价（用于执行价格、隔夜与日内收益率） |
| `hfq_high` | `float64[T, N]` | 后复权最高价 |
| `hfq_low` | `float64[T, N]` | 后复权最低价 |
| `hfq_close` | `float64[T, N]` | 后复权收盘价 |
| `volume` | `float64[T, N]` | 成交量（股），缺测填 `NaN` |
| `amount` | `float64[T, N]` | 成交额（元，未复权名义金额；禁止与后复权价差直接相除） |
| `turn` | `float64[T, N]` | 换手率（%），缺测填 `NaN` |
| `float_mv` | `float64[T, N]` | 历史时点流通市值（用于规模风格残差控制） |
| `industry_id` | `float64[T, N]` | 历史时点行业编号（仅用于 `neutral(...)` 截面行业去均值） |
| `in_csi500` | `float64[T, N]` | 动态股票池成员掩码（`1.0` = 当日成分股，`0.0` = 非成分股；禁止使用最新成分股回填全历史） |
| `tradable` | `float64[T, N]` | 当日可交易掩码（`1.0` = 正常可交易，`0.0` = 停牌/一字涨跌停等不可交易） |

### 2.2 样本隔离与防泄漏铁律

1. **三段物理样本切分**：
   - 探索集（Exploration）：`2010-01-04` 至 `2019-12-23`
   - 验证集（Validation）：`2020-01-16` 至 `2022-12-21`
   - 封存留出集（Sealed Holdout）：`2023-01-09` 至 `2025-12-23`（默认物理截断；仅在单次锁定最终候选后允许显式开启）
2. **Purge 隔离间隔与次日开盘执行**：信号在交易日 `t` 收盘后计算，于次日 `t+1` 开盘执行（`first_signal_date < first_exec_date`），前瞻收益标签严格使用 `open(t+6) / open(t+1) - 1`，相邻区间之间保留交易日 Purge 间隙。
3. **无外部私有目录强依赖**：V1.0 内置独立向量化回测引擎 `quantevo.v1.config.run_standalone_backtest_v1`，在任何全新工作目录只需提供上述标准 `.npz` 文件即可完成全部因子评估、风格控制、双引擎 Oracle 核验与 0x/1x/2x 交易成本回测，无需挂载历史研究阶段使用的第三方私有仓库。
