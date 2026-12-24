# 中期上涨日成交金额占总成交金额之比（主动资金流入代理）（P05-R E_R 结构化研究报告）

> **研究问题**：在动态中证500成分股中，个股过去一段交易日内收盘上涨日的成交金额总和占全部交易日成交金额总和之比（区分资金净流入累积与资金净流出派发），在剥离短期反转、换手率与市值暴露后，是否具有可交易的五日预测价值？请设计下跌日成交额占比或纯成交额增长作为反证并评估真实交易成本。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`neutral(-safe_div(rolling_sum(where(delta(hfq_close, 1) > 0, amount, 0), 40), rolling_sum(amount, 40)))`
- **反证表达式**：`neutral(safe_div(rolling_sum(where(delta(hfq_close, 1) < 0, amount, 0), 40), rolling_sum(amount, 40)))`
- **回看窗口 / 最小截面 / 成员口径**：主 41 / 反证 41 / 联合 41 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 3.30% |
| `bt.beta` | 0.96090 |
| `bt.excess_0x` | -2.23% |
| `bt.excess_1x` | -5.42% |
| `bt.excess_2x` | -8.52% |
| `bt.ir` | -0.74120 |
| `bt.sharpe` | 0.15120 |
| `bt.turnover` | 12.80640 |
| `challenge.causal_high_vol_ic` | 0.01616 |
| `challenge.causal_low_vol_ic` | -0.00026 |
| `challenge.corr_log_float_mv` | -0.09400 |
| `challenge.corr_low_turn60` | 0.02790 |
| `challenge.corr_mom_230_20` | -0.07050 |
| `challenge.corr_ret5` | -0.19880 |
| `challenge.corr_rolling_beta60` | 0.03540 |
| `challenge.corr_vol10` | -0.04040 |
| `challenge.coverage` | 0.99580 |
| `challenge.daily_rank_autocorr` | 0.96390 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 7.43000 |
| `challenge.mean_ic` | 0.00379 |
| `challenge.nw_t10` | 0.53150 |
| `main.causal_high_vol_ic` | 0.01931 |
| `main.causal_low_vol_ic` | 0.00996 |
| `main.corr_log_float_mv` | -0.12530 |
| `main.corr_low_turn60` | 0.10320 |
| `main.corr_mom_230_20` | -0.09420 |
| `main.corr_ret5` | -0.19010 |
| `main.corr_rolling_beta60` | -0.01540 |
| `main.corr_vol10` | -0.14830 |
| `main.coverage` | 0.99580 |
| `main.daily_rank_autocorr` | 0.96430 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | 0.05500 |
| `main.full_ic` | 0.00029 |
| `main.implied_turnover` | 7.40000 |
| `main.mean_ic` | 0.01227 |
| `main.nw_t10` | 1.75280 |
| `main.partial_ic` | 0.00939 |
| `main.partial_t` | 1.60800 |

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

- **[c1]**（置信度：`low`）在中证500动态成分股中，过去40个交易日上涨日成交额占比（放量上涨/资金追高）越高，未来5日收益越低；取负号后（低上涨日占比）在剥离短期反转、换手率与市值暴露后仍应具正向五日预测价值，且换手低于14x、1x费后超额为正。
  - 依据：`main.mean_ic`、`main.full_ic`、`bt.excess_1x`、`bt.turnover` · 适用范围：中证500动态成分股，40日上涨日成交额占比，5日预测窗口，2023-01至2025-12评估窗口 · 边界限制：该假设在本评估中未被程序化门禁通过（verdict=rejects），仅作为待检验命题保留，不应视为已证实结论。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`medium`）主项平均秩相关（mean_ic）为正但幅度有限，NW t(10) 未达到常规显著性门槛；分期看2023-2024年IC接近零且不显著，2025年IC明显抬升且t值显著，方向在分期上一致为正但强度高度集中于后段。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.days` · 适用范围：主项因子在全样本与分期（2023_2024、2025）的秩相关表现 · 边界限制：分期显著性差异提示结果对样本期敏感，2025年单期显著性不足以支撑全样本稳健性。
- **[c3]**（置信度：`high`）在加入完整控制变量后，主项残差IC（full_ic）接近于零且full_ctrl_t10远低于显著性门槛；部分控制残差IC（partial_ic）虽为正但partial_t同样未达显著，说明剥离短期反转、换手率与市值暴露后主项预测力基本被吸收。
  - 依据：`main.full_ic`、`main.full_ctrl_t10`、`main.partial_ic`、`main.partial_t` · 适用范围：主项因子在部分控制与完整控制回归残差下的IC与t统计 · 边界限制：残差IC接近零仅表明线性控制后增量信息有限，不排除非线性或条件性增量。
- **[c4]**（置信度：`high`）回测层面，主项在0x、1x、2x交易成本下的超额收益均为负，且随成本上升而进一步恶化；组合换手率处于较高水平，隐含换手亦不低，换手负担对费后超额形成明显拖累。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`main.implied_turnover` · 适用范围：主项多头组合在0x/1x/2x成本假设下的超额与换手特征 · 边界限制：超额为负且换手偏高，与假设中“1x费后超额为正、换手低于14x”的预期不符；换手数值需结合组合构建方式解读。

### 竞争解释与反证分析

- **[c5]**（置信度：`medium`）反证项（下跌日成交额占比）的独立语义判定为unknown：其观测平均IC为正但NW t(10)不显著，与反证语义预期的负号方向不一致，无法确认其作为方向性反证的有效性；因此不能据此排除主项信号主要反映短期反转或波动暴露等竞争性解释。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`challenge.corr_ret5`、`main.corr_ret5` · 适用范围：下跌日成交额占比反证项的方向语义与相关性结构 · 边界限制：反证语义判定为unknown，既不能确认也不能否定方向性反证；反证项与主项在短期反转暴露上均呈负相关，提示两者可能共享反转成分。

### 研究局限与风险边界

- **[c6]**（置信度：`medium`）主项与短期反转、波动率及市值暴露存在不可忽略的相关性，且日度秩自相关很高，表明因子信号变化缓慢、换手主要由组合再平衡驱动；这些结构性暴露使“剥离控制后仍有增量”的论断难以成立。
  - 依据：`main.corr_ret5`、`main.corr_vol10`、`main.corr_log_float_mv`、`main.daily_rank_autocorr`、`main.corr_low_turn60` · 适用范围：主项因子的暴露相关性与信号持续性 · 边界限制：相关性为全样本统计，未区分分期稳定性；高自相关也可能放大回测换手估计的不确定性。

### 下一步可证伪检验建议

- **[c7]**（置信度：`low`）后续可在更严格的行业与风格中性化框架下，检验上涨日成交额占比在控制反转与波动后的条件增量，并采用换手惩罚与分年滚动窗口评估其稳定性；同时应重新设计方向语义明确的反证（如纯成交额增长）以区分反转与资金流解释。
  - 依据：`main.partial_ic`、`main.full_ic`、`challenge.mean_ic`、`bt.turnover` · 适用范围：后续研究设计建议 · 边界限制：属于研究路径建议，非当前证据支持的结论。
