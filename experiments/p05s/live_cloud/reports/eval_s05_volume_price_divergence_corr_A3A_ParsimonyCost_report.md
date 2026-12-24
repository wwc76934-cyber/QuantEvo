# 收盘收益率与成交金额变化的滚动量价相关性（P05-R E_R 结构化研究报告）

> **研究问题**：在动态中证500成分股中，个股日收盘收益率与当日成交金额变化率之间的中期滚动相关性（区分量价齐升/缩量下跌的协同结构与放量滞涨/缩量虚涨的背离结构），是否具有独立于反转、换手率与波动率的五日预测价值？请设计有辨别力的反证并评估双周成本。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`neutral(-corr(ret(hfq_close, 1), ret(amount, 1), 60))`
- **反证表达式**：`neutral(-corr(ret(hfq_close, 1), ret(amount, 1), 40))`
- **回看窗口 / 最小截面 / 成员口径**：主 61 / 反证 41 / 联合 61 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 5.20% |
| `bt.beta` | 0.89030 |
| `bt.excess_0x` | -1.38% |
| `bt.excess_1x` | -3.69% |
| `bt.excess_2x` | -5.94% |
| `bt.ir` | -0.52040 |
| `bt.sharpe` | 0.25500 |
| `bt.turnover` | 9.10940 |
| `challenge.causal_high_vol_ic` | 0.01830 |
| `challenge.causal_low_vol_ic` | 0.01392 |
| `challenge.corr_log_float_mv` | -0.02160 |
| `challenge.corr_low_turn60` | 0.16570 |
| `challenge.corr_mom_230_20` | -0.00010 |
| `challenge.corr_ret5` | -0.09860 |
| `challenge.corr_rolling_beta60` | -0.10580 |
| `challenge.corr_vol10` | -0.16470 |
| `challenge.coverage` | 0.99330 |
| `challenge.daily_rank_autocorr` | 0.97330 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 6.67000 |
| `challenge.mean_ic` | 0.01501 |
| `challenge.nw_t10` | 2.53850 |
| `main.causal_high_vol_ic` | 0.01216 |
| `main.causal_low_vol_ic` | 0.01962 |
| `main.corr_log_float_mv` | -0.01340 |
| `main.corr_low_turn60` | 0.19930 |
| `main.corr_mom_230_20` | -0.01270 |
| `main.corr_ret5` | -0.07020 |
| `main.corr_rolling_beta60` | -0.12260 |
| `main.corr_vol10` | -0.15080 |
| `main.coverage` | 0.99330 |
| `main.daily_rank_autocorr` | 0.98230 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | 1.43600 |
| `main.full_ic` | 0.00703 |
| `main.implied_turnover` | 4.48000 |
| `main.mean_ic` | 0.01778 |
| `main.nw_t10` | 2.82060 |
| `main.partial_ic` | 0.01349 |
| `main.partial_t` | 2.56500 |

### 事前联合筛选门禁（程序核对）

- **主项平均秩相关 >= 0.01**：通过
- **主项 NW t(10) >= 2.0**：通过
- **分期方向一致为正**：通过
- **部分控制残差 IC > 0 且 t >= 2**：通过
- **完整控制残差 IC > 0 且 t >= 2**：未通过
- **1x 与 2x 交易成本下超额均为正**：未通过
- **历史第7项对照参考(反证显著为正，不替代反证语义)**：通过

## 二、结构化研究论断与经济分析

### 核心经济假设

- **[c1]**（置信度：`medium`）量价背离结构（负号滚动相关）若具有中期持续性，则60日窗口经行业中性化后应保留与40日窗口相近的残差预测力与成本后超额；若60日窗口相对40日窗口出现衰减，则说明该信号对中期窗口长度敏感，窗口选择本身构成风险。
  - 依据：`main.mean_ic`、`challenge.mean_ic`、`main.full_ic`、`challenge.nw_t10` · 适用范围：动态中证500成分股，2023-01-09至2025-12-23评估窗口，日频信号、五日预测目标 · 边界限制：该假设仅比较60日与40日两个窗口，未覆盖其他窗口长度，无法排除更短或更长窗口表现更优的可能。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项60日窗口的日度秩相关均值与NW t(10)均高于40日挑战项，且主项在两个子期方向一致为正；但主项在完整控制（反转、换手率、波动率等）后的残差IC虽为正，其t值未达到预设显著性门槛，说明独立增量预测力在严格控制下未被确认。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.full_ic`、`main.full_ctrl_t10`、`main.partial_ic`、`main.partial_t` · 适用范围：主项60日窗口，全样本与子期，含部分控制与完整控制残差 · 边界限制：完整控制残差t值未过门槛，不能据此断言信号完全无增量，只能说明在当前控制集与样本下证据不足。
- **[c3]**（置信度：`high`）主项组合在双周调仓下换手负担较高，零成本、1倍与2倍交易成本下的超额收益均为负，且随成本倍数上升而进一步恶化；因此该信号在双周频率下不具备成本后可行性。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`bt.ir`、`bt.sharpe` · 适用范围：主项60日窗口，双周调仓回测，2023-01-16至2025-12-22执行区间 · 边界限制：回测未包含冲击成本与容量约束的精细建模，换手估计基于信号隐含换手，实际执行成本可能更高。

### 竞争解释与反证分析

- **[c4]**（置信度：`medium`）反证项（40日窗口）在稳健性语义下方向与预期一致且显著为正，但其与主项的差异可能反映窗口长度敏感性而非独立机制；同时主项与低换手率因子呈正相关、与短期反转及波动率因子呈负相关，提示部分预测力可能由换手率与波动率暴露所承载，而非量价背离结构本身的独立信息。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`main.corr_low_turn60`、`main.corr_ret5`、`main.corr_vol10`、`main.partial_ic` · 适用范围：主项与挑战项的因子相关性结构及反证语义 · 边界限制：相关性仅刻画线性暴露，无法排除非线性或条件性独立信息；反证语义与历史门禁结论分离，不能互相替代。

### 研究局限与风险边界

- **[c5]**（置信度：`high`）程序化裁决为拒绝，历史门禁中完整控制残差显著性与双周成本后超额两项未通过，因此不能声称该信号已通过全部检验；此外样本仅覆盖单一指数成分股与有限评估窗口，结论外推至其他股票池或更长周期需谨慎。
  - 依据：`main.full_ctrl_t10`、`bt.excess_1x`、`bt.excess_2x`、`main.coverage`、`main.days` · 适用范围：整体研究结论的适用边界 · 边界限制：覆盖度与天数仅反映数据可用性，不构成对信号稳健性的额外支持。

### 下一步可证伪检验建议

- **[c6]**（置信度：`low`）后续可在更长历史区间与不同股票池上检验窗口长度敏感性，并引入换手率与波动率的非线性控制及分行业、分市值分层检验，以区分窗口选择效应与真实量价背离机制。
  - 依据：`main.corr_log_float_mv`、`main.corr_rolling_beta60`、`main.causal_high_vol_ic`、`main.causal_low_vol_ic` · 适用范围：后续验证设计 · 边界限制：该测试为建议性设计，尚未执行，不构成对当前结论的支持。
