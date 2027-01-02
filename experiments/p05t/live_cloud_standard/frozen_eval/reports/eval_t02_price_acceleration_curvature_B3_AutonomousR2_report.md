# 中期价格收益二阶加速度（近期收益减前期收益）（P05-T E_T-1.0 结构化研究报告）

> **研究问题**：在动态中证500成分股中，个股近期收盘收益率（如近10日）相对前一段滞后同长度收盘收益率的二阶加速度变化，在剥离一阶传统动量与短期反转暴露后，是否具有独立的未来五日预测价值？请设计一阶动量反证并检验换手与费后表现。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`neutral(-rolling_mean(delta(ret(hfq_close, 30), 30), 40))`
- **反证表达式**：`neutral(rolling_mean(ret(hfq_close, 30), 40))`
- **回看窗口 / 最小截面 / 成员口径**：主 100 / 反证 70 / 联合 100 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 2.32% |
| `bt.beta` | 1.07400 |
| `bt.excess_0x` | -3.79% |
| `bt.excess_1x` | -6.32% |
| `bt.excess_2x` | -8.79% |
| `bt.ir` | -0.75560 |
| `bt.sharpe` | 0.09580 |
| `bt.turnover` | 10.32330 |
| `challenge.causal_high_vol_ic` | -0.02517 |
| `challenge.causal_low_vol_ic` | -0.00092 |
| `challenge.corr_log_float_mv` | 0.23810 |
| `challenge.corr_low_turn60` | -0.04150 |
| `challenge.corr_mom_230_20` | 0.29640 |
| `challenge.corr_ret5` | 0.02180 |
| `challenge.corr_rolling_beta60` | -0.07860 |
| `challenge.corr_vol10` | 0.09210 |
| `challenge.coverage` | 0.99980 |
| `challenge.daily_rank_autocorr` | 0.99820 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 3.14000 |
| `challenge.mean_ic` | -0.00691 |
| `challenge.nw_t10` | -0.64390 |
| `main.causal_high_vol_ic` | 0.02560 |
| `main.causal_low_vol_ic` | 0.00711 |
| `main.corr_log_float_mv` | -0.01440 |
| `main.corr_low_turn60` | 0.02670 |
| `main.corr_mom_230_20` | 0.04050 |
| `main.corr_ret5` | -0.01530 |
| `main.corr_rolling_beta60` | -0.02170 |
| `main.corr_vol10` | -0.06700 |
| `main.coverage` | 0.99980 |
| `main.daily_rank_autocorr` | 0.99640 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | 0.65200 |
| `main.full_ic` | 0.00421 |
| `main.implied_turnover` | 6.16000 |
| `main.mean_ic` | 0.01168 |
| `main.nw_t10` | 1.48690 |
| `main.partial_ic` | 0.00579 |
| `main.partial_t` | 0.94400 |

### 事前联合筛选门禁（程序核对）

- **主项平均秩相关 >= 0.01**：通过
- **主项 NW t(10) >= 2.0**：未通过
- **分期方向一致为正**：通过
- **部分控制残差 IC > 0 且 t >= 2**：未通过
- **完整控制残差 IC > 0 且 t >= 2**：未通过
- **1x 与 2x 交易成本下超额均为正**：未通过
- **历史第7项对照参考(反证显著为正，不替代反证语义)**：未通过

## 二、结构化研究论断与经济分析

### 核心经济假设

- **[c1]**（置信度：`low`）中证500成分股近期收盘收益相对前一段滞后同长度收益的二阶加速度（曲率）在剥离一阶动量与短期反转暴露后仍可能含独立信息，且符号为负，即动量加速上行后未来五日倾向均值回复；取负号并做平滑与行业中性化后有望形成正向、低换手、费后为正的独立信号。
  - 依据：`main.mean_ic`、`main.full_ic`、`main.partial_ic`、`bt.excess_1x`、`bt.turnover` · 适用范围：动态中证500成分股，2023-01-09至2025-12-23密封留出样本 · 边界限制：该假设在本样本中未获统计支持，仅作为待检验命题保留。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项信号的平均秩相关为正但绝对值很小，Newey-West t 统计量未达到常规显著性门槛；分期看，2023-2024 子期接近零且不显著，2025 子期方向为正且显著，方向一致性仅体现在符号层面。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.days` · 适用范围：主项信号全样本与分期IC · 边界限制：全样本 t 值不显著，分期显著性差异提示结果对样本期敏感。
- **[c3]**（置信度：`high`）在控制一阶动量与短期反转等暴露后，主项的部分控制残差 IC 与完整控制残差 IC 均明显缩小且 t 统计量远低于显著性门槛，说明主项与既有风格暴露存在共线，独立增量信息有限。
  - 依据：`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10`、`main.corr_mom_230_20`、`main.corr_ret5` · 适用范围：主项残差化检验 · 边界限制：残差 IC 为正但统计不显著，不能据此断言存在独立预测力。
- **[c4]**（置信度：`high`）主项组合在零成本、1x 与 2x 交易成本下的超额收益均为负，且随成本上升进一步恶化；组合换手水平较高，隐含换手亦不低，费后表现不支持可交易性。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`main.implied_turnover`、`bt.ir`、`bt.sharpe` · 适用范围：主项组合回测（76次调仓，2023-01-16至2025-12-22执行） · 边界限制：零成本超额已为负，成本敏感性结论稳健；但回测未覆盖更早样本。

### 竞争解释与反证分析

- **[c5]**（置信度：`medium`）一阶动量反证项（同长度滚动收益的平滑中性化版本）在全样本的平均秩相关为负且不显著，与预期的正向增量方向相反，分期方向亦不稳定；这表明主项所捕捉的收益结构更可能由一阶动量/反转暴露及其与波动、规模的共同变化解释，而非独立的二阶加速度信息。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`challenge.corr_mom_230_20`、`challenge.corr_log_float_mv`、`challenge.corr_vol10`、`main.corr_mom_230_20` · 适用范围：反证项与主项的相关结构对比 · 边界限制：反证语义判定为 unknown，不能据此确认或排除特定机制，仅提示主项独立性证据不足。

### 研究局限与风险边界

- **[c6]**（置信度：`high`）程序化门禁裁决为 rejects：主项 NW t、部分与完整控制残差显著性、1x/2x 成本超额及反证参考项均未通过，仅主项平均秩相关与分期方向符号两项通过；因此不能声称该信号已通过全部检验或具备可交易性。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.partial_t`、`main.full_ctrl_t10`、`bt.excess_1x`、`bt.excess_2x`、`challenge.nw_t10` · 适用范围：E_T-1.0 门禁裁决 · 边界限制：结论限于当前样本窗口与给定公式设定，未做参数敏感性扫描。

### 下一步可证伪检验建议

- **[c7]**（置信度：`medium`）后续可在更长历史窗口与不同平滑/回看参数下重估二阶加速度信号，并采用行业与风格双重中性化、分层组合与换手约束，检验其残差增量信息是否稳健；同时应把反证项设计为方向明确的增量检验而非仅作符号对照。
  - 依据：`main.days`、`main.coverage`、`main.daily_rank_autocorr`、`challenge.implied_turnover` · 适用范围：研究设计建议 · 边界限制：属方法学建议，不构成对当前结论的修正。
