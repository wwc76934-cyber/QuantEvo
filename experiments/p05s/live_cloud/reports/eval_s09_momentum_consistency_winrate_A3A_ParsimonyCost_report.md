# 中期动量的正收益天数一致性（温水煮青蛙效应）（P05-R E_R 结构化研究报告）

> **研究问题**：在动态中证500成分股中，个股中期（如 20 至 60 日）累计涨跌幅结合日度正收益天数占比所刻画的“温水煮青蛙”式平滑连续上涨特征，与少数交易日暴涨驱动的跳跃式动量相比，是否具有更优的未来五日风险调整预测力？请设计反证并评估换手成本。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`rank(safe_div(ret(hfq_close, 20) * safe_div(rolling_sum(positive(ret(hfq_close, 1)), 20), 20), rolling_std(ret(hfq_close, 1), 20)))`
- **反证表达式**：`rank(safe_div(ret(hfq_close, 20) - rolling_max(ret(hfq_close, 1), 20), rolling_std(ret(hfq_close, 1), 20)))`
- **回看窗口 / 最小截面 / 成员口径**：主 21 / 反证 21 / 联合 21 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | -0.83% |
| `bt.beta` | 0.98340 |
| `bt.excess_0x` | -5.45% |
| `bt.excess_1x` | -9.21% |
| `bt.excess_2x` | -12.82% |
| `bt.ir` | -0.64060 |
| `bt.sharpe` | -0.03310 |
| `bt.turnover` | 15.56990 |
| `challenge.causal_high_vol_ic` | -0.07214 |
| `challenge.causal_low_vol_ic` | -0.00349 |
| `challenge.corr_log_float_mv` | 0.16080 |
| `challenge.corr_low_turn60` | -0.00600 |
| `challenge.corr_mom_230_20` | 0.01890 |
| `challenge.corr_ret5` | 0.42900 |
| `challenge.corr_rolling_beta60` | -0.01680 |
| `challenge.corr_vol10` | 0.18140 |
| `challenge.coverage` | 1.00000 |
| `challenge.daily_rank_autocorr` | 0.93220 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 13.99000 |
| `challenge.mean_ic` | -0.02044 |
| `challenge.nw_t10` | -1.67550 |
| `main.causal_high_vol_ic` | -0.07585 |
| `main.causal_low_vol_ic` | -0.00904 |
| `main.corr_log_float_mv` | 0.15810 |
| `main.corr_low_turn60` | 0.03000 |
| `main.corr_mom_230_20` | -0.00090 |
| `main.corr_ret5` | 0.42540 |
| `main.corr_rolling_beta60` | -0.05030 |
| `main.corr_vol10` | 0.13180 |
| `main.coverage` | 1.00000 |
| `main.daily_rank_autocorr` | 0.92490 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | -0.37700 |
| `main.full_ic` | -0.00285 |
| `main.implied_turnover` | 14.43000 |
| `main.mean_ic` | -0.02553 |
| `main.nw_t10` | -1.85050 |
| `main.partial_ic` | -0.01350 |
| `main.partial_t` | -1.58700 |

### 事前联合筛选门禁（程序核对）

- **主项平均秩相关 >= 0.01**：未通过
- **主项 NW t(10) >= 2.0**：未通过
- **分期方向一致为正**：未通过
- **部分控制残差 IC > 0 且 t >= 2**：未通过
- **完整控制残差 IC > 0 且 t >= 2**：未通过
- **1x 与 2x 交易成本下超额均为正**：未通过
- **历史第7项对照参考(反证显著为正，不替代反证语义)**：未通过

## 二、结构化研究论断与经济分析

### 核心经济假设

- **[c1]**（置信度：`low`）在中证500动态成分股中，由高比例日度正收益平滑累积形成的中期累计涨幅（温水煮青蛙式连续上涨），其未来五日风险调整预测力应优于由少数极端单日暴涨驱动的跳跃式动量，后者更易伴随过度反应与后续反转。
  - 依据：`main.mean_ic`、`challenge.mean_ic` · 适用范围：中证500动态成分股，20日累计涨幅与日度正收益占比构造的平滑动量信号，未来5日风险调整收益预测 · 边界限制：该假设在本次密封留出样本中未获方向性支持，主项与反证项平均秩相关均为负，需视为待检验假设而非已证结论。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项平滑动量信号的平均秩相关为负且未达常规显著性门槛，NW t(10) 亦为负；分期看两个子区间方向均为负，2025年子区间负向更明显。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.days` · 适用范围：密封留出样本全窗口及2023-2024、2025两个子区间 · 边界限制：仅反映秩相关方向与显著性，不构成对平滑动量机制的因果判定；子区间样本长度不均衡。
- **[c3]**（置信度：`high`）在加入控制变量后，主项的部分控制残差 IC 与完整控制残差 IC 均为负，且对应 t 值均未达到正向显著门槛，说明主项预测力在控制风格与波动等暴露后并未转正。
  - 依据：`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：主项信号对控制变量集合的残差化检验 · 边界限制：残差 IC 为负不等于证明存在反向可交易alpha，仍需结合成本与换手评估。
- **[c4]**（置信度：`high`）主项组合在零成本、1倍与2倍交易成本下的超额收益均为负，且随成本上升进一步恶化；组合换手水平较高，隐含换手与实现换手均处于高位，换手负担显著侵蚀本已为负的超额。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`main.implied_turnover`、`bt.ir`、`bt.sharpe` · 适用范围：主项多空/多头组合回测，含成本敏感性 · 边界限制：回测基于历史模拟与给定成本假设，未覆盖冲击成本的非线性与容量约束。

### 竞争解释与反证分析

- **[c5]**（置信度：`medium`）反证项（跳跃式动量构造）的平均秩相关同样为负且 NW t(10) 为负，未呈现预期的正向竞争性显著；按反证语义判定为 unknown，说明“平滑优于跳跃”的对比并非由反证项显著为正所支撑，二者在本样本中均未表现出稳定的正向预测力。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`challenge.corr_ret5`、`challenge.corr_vol10` · 适用范围：反证项与主项的竞争性对比，反证语义判定 · 边界限制：反证语义 verdict 为 unknown，不能据此断言反证项无效或主项机制被证伪；反证项与短期收益及波动存在较高相关，可能混入其他暴露。

### 研究局限与风险边界

- **[c6]**（置信度：`medium`）主项与低换手因子的相关性为正，指向其更偏向低换手股票；与短期收益、波动及市值存在一定相关，且日度秩自相关较高，信号持续性可能主要反映风格与低换手暴露而非独立的平滑动量信息。
  - 依据：`main.corr_low_turn60`、`main.corr_ret5`、`main.corr_vol10`、`main.corr_log_float_mv`、`main.daily_rank_autocorr` · 适用范围：主项信号的暴露结构与自相关特征 · 边界限制：相关性为线性/秩相关度量，不能完全排除非线性或条件性暴露；未做正式因子归因分解。

### 下一步可证伪检验建议

- **[c7]**（置信度：`medium`）后续应在更长样本与不同市场状态下，对平滑动量与跳跃动量做正交化处理（剔除短期反转、波动、低换手与市值暴露），并检验二者差值组合的增量预测力与成本后净收益，以区分机制差异与风格暴露。
  - 依据：`main.partial_ic`、`main.full_ic`、`challenge.mean_ic`、`bt.turnover` · 适用范围：后续验证设计 · 边界限制：需额外数据与更长回测窗口，且需预先设定检验门槛以避免多重比较偏误。
