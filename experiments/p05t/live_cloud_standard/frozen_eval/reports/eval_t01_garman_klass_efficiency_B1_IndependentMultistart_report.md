# K线实体绝对涨跌幅占当日总振幅之比（日内趋势纯度）（P05-T E_T-1.0 结构化研究报告）

> **研究问题**：在动态中证500成分股中，个股中期日内收盘开盘实体绝对变动 |close-open| 与当日最高最低总振幅 (high-low) 之比（衡量价格运行是有序单边趋势还是上下影线剧烈震荡），在控制传统波动率与短期反转后，是否对未来五日超额收益具有独立预测能力？请设计竞争反证并评估双周真实交易成本。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`cs_zscore(where(rolling_mean(safe_div(abs(hfq_close - hfq_open), hfq_high - hfq_low), 20) > ts_rank(rolling_mean(safe_div(abs(hfq_close - hfq_open), hfq_high - hfq_low), 20), 60), -ret(hfq_close, 5), -0.3 * ret(hfq_close, 5)) - 0.5 * rolling_std(ret(hfq_close, 1), 20))`
- **反证表达式**：`cs_zscore(where(spearman_corr(safe_div(abs(hfq_close - hfq_open), hfq_high - hfq_low), safe_div(hfq_high - hfq_low, hfq_close), 20) > 0, -ret(hfq_close, 5), 0) - 0.5 * rolling_std(ret(hfq_close, 1), 20))`
- **回看窗口 / 最小截面 / 成员口径**：主 79 / 反证 21 / 联合 79 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 5.27% |
| `bt.beta` | 0.97360 |
| `bt.excess_0x` | 2.11% |
| `bt.excess_1x` | -3.62% |
| `bt.excess_2x` | -9.03% |
| `bt.ir` | -0.35930 |
| `bt.sharpe` | 0.23080 |
| `bt.turnover` | 22.22070 |
| `challenge.causal_high_vol_ic` | 0.06354 |
| `challenge.causal_low_vol_ic` | 0.00664 |
| `challenge.corr_log_float_mv` | -0.08450 |
| `challenge.corr_low_turn60` | 0.03340 |
| `challenge.corr_mom_230_20` | -0.02440 |
| `challenge.corr_ret5` | -0.93950 |
| `challenge.corr_rolling_beta60` | -0.04100 |
| `challenge.corr_vol10` | -0.13720 |
| `challenge.coverage` | 0.97460 |
| `challenge.daily_rank_autocorr` | 0.73320 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 25.10000 |
| `challenge.mean_ic` | 0.02069 |
| `challenge.nw_t10` | 1.95500 |
| `main.causal_high_vol_ic` | 0.05805 |
| `main.causal_low_vol_ic` | 0.01279 |
| `main.corr_log_float_mv` | -0.08830 |
| `main.corr_low_turn60` | 0.08380 |
| `main.corr_mom_230_20` | -0.03750 |
| `main.corr_ret5` | -0.87360 |
| `main.corr_rolling_beta60` | -0.08920 |
| `main.corr_vol10` | -0.22170 |
| `main.coverage` | 0.97460 |
| `main.daily_rank_autocorr` | 0.72340 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | 2.02300 |
| `main.full_ic` | 0.00518 |
| `main.implied_turnover` | 24.41000 |
| `main.mean_ic` | 0.02396 |
| `main.nw_t10` | 2.55860 |
| `main.partial_ic` | 0.02187 |
| `main.partial_t` | 3.97400 |

### 事前联合筛选门禁（程序核对）

- **主项平均秩相关 >= 0.01**：通过
- **主项 NW t(10) >= 2.0**：通过
- **分期方向一致为正**：通过
- **部分控制残差 IC > 0 且 t >= 2**：通过
- **完整控制残差 IC > 0 且 t >= 2**：通过
- **1x 与 2x 交易成本下超额均为正**：未通过
- **历史第7项对照参考(反证显著为正，不替代反证语义)**：未通过

## 二、结构化研究论断与经济分析

### 核心经济假设

- **[c1]**（置信度：`medium`）在中证500动态成分股中，日内实体占振幅比例与短期反转的交互项，在控制传统波动率与短期反转后，对未来五日超额收益具有独立预测力；高实体占比叠加近期下跌对应更高未来五日收益，低实体占比叠加近期下跌的反转被削弱。
  - 依据：`main.mean_ic`、`main.partial_ic`、`main.full_ic` · 适用范围：中证500动态成分股，样本区间2023-01-09至2025-12-23，五日持有期截面排序 · 边界限制：该假设的条件化反转方向尚未由反证检验给出明确语义裁决，且成本后表现不支持可交易性。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项平均秩相关为正且NW t统计量超过常规阈值，部分控制残差IC与完整控制残差IC均为正且对应t统计量超过阈值，说明在控制传统波动率与短期反转后主项仍保留一定截面预测信息。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：主项信号全样本截面检验 · 边界限制：完整控制残差IC的绝对水平明显低于未控制主项，独立增量信息有限；统计显著性不等于经济显著性。
- **[c3]**（置信度：`high`）主项在零成本情形下超额收益为正，但在1倍与2倍交易成本下超额收益均为负，且换手率处于较高水平，程序化门禁因此给出拒绝裁决。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`main.implied_turnover`、`bt.ir`、`bt.sharpe` · 适用范围：双周调仓真实交易成本回测，2023-01-16至2025-12-22执行区间 · 边界限制：高换手对成本高度敏感，零成本正超额不能外推为可交易策略；门禁拒绝意味着不能声称全部检验通过。

### 竞争解释与反证分析

- **[c4]**（置信度：`medium`）反证项的平均秩相关为正但NW t统计量未达常规显著阈值，其独立反证语义裁决为未知；同时主项与短期反转的相关性很强，提示主项预测力可能部分由短期反转暴露或波动率相关结构驱动，而非纯粹的条件化反转机制。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`main.corr_ret5`、`main.corr_vol10`、`challenge.corr_ret5`、`challenge.corr_vol10` · 适用范围：主项与反证项的对照及与短期反转、波动率的截面相关 · 边界限制：反证语义为未知，不能据此确认或排除替代解释；相关性为全样本统计，未做因果识别。

### 研究局限与风险边界

- **[c5]**（置信度：`medium`）主项与反证项在2023-2024子期与2025子期的平均秩相关及显著性存在明显差异，2025子期更强，提示预测力可能集中于特定市场阶段，样本分期稳定性不足。
  - 依据：`main.mean_ic`、`challenge.mean_ic`、`main.days`、`challenge.days` · 适用范围：分期稳健性检验 · 边界限制：子期划分仅两段，无法区分市场状态效应与样本偶然性；未提供更多子期或滚动窗口证据。

### 下一步可证伪检验建议

- **[c6]**（置信度：`medium`）需在独立样本外区间检验实体占比与短期反转交互项的条件化反转方向，并在扣除更高换手成本与冲击成本后评估净超额，同时检验对短期反转暴露中性化后的增量预测力。
  - 依据：`main.full_ic`、`main.full_ctrl_t10`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover` · 适用范围：后续验证设计 · 边界限制：当前证据不足以支持该交互机制的可交易性或因果解释。
