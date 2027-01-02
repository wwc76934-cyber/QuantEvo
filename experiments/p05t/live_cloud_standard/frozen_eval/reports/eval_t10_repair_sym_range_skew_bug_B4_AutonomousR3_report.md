# 诊断并修复错误实验：用截断收益代替上涨/下跌天数胜率差（P05-T E_T-1.0 结构化研究报告）

> **研究问题**：在动态中证500成分股中，前序错误实验试图衡量中期正收益天数占比与负收益天数占比的净胜率差，却错误写成了 `rolling_sum(positive(ret(hfq_close, 1)), 20) / 20`（混淆了收益幅度与天数占比且缺失负收益天数项）。请诊断该口径错误，构造严格基于示性函数 I(ret>0) 与 I(ret<0) 的正收益天数占比指标，并检验其独立预测价值与成本表现。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`rank(safe_div(rolling_sum(where(ret(hfq_close, 1) > 0, 1, 0), 20) - rolling_sum(where(ret(hfq_close, 1) < 0, 1, 0), 20), 20))`
- **反证表达式**：`rank(safe_div(rolling_sum(positive(ret(hfq_close, 1)), 20) - rolling_sum(negative(ret(hfq_close, 1)), 20), 20))`
- **回看窗口 / 最小截面 / 成员口径**：主 21 / 反证 21 / 联合 21 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | -2.15% |
| `bt.beta` | 0.86140 |
| `bt.excess_0x` | -6.34% |
| `bt.excess_1x` | -10.42% |
| `bt.excess_2x` | -14.32% |
| `bt.ir` | -1.13850 |
| `bt.sharpe` | -0.10420 |
| `bt.turnover` | 17.08440 |
| `challenge.causal_high_vol_ic` | -0.07701 |
| `challenge.causal_low_vol_ic` | -0.01400 |
| `challenge.corr_log_float_mv` | 0.16410 |
| `challenge.corr_low_turn60` | -0.02140 |
| `challenge.corr_mom_230_20` | 0.00970 |
| `challenge.corr_ret5` | 0.42770 |
| `challenge.corr_rolling_beta60` | 0.00080 |
| `challenge.corr_vol10` | 0.21170 |
| `challenge.coverage` | 1.00000 |
| `challenge.daily_rank_autocorr` | 0.93140 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 14.03000 |
| `challenge.mean_ic` | -0.02956 |
| `challenge.nw_t10` | -2.18720 |
| `main.causal_high_vol_ic` | -0.02807 |
| `main.causal_low_vol_ic` | 0.00188 |
| `main.corr_log_float_mv` | 0.10150 |
| `main.corr_low_turn60` | 0.00930 |
| `main.corr_mom_230_20` | 0.02590 |
| `main.corr_ret5` | 0.32450 |
| `main.corr_rolling_beta60` | -0.03730 |
| `main.corr_vol10` | 0.05340 |
| `main.coverage` | 1.00000 |
| `main.daily_rank_autocorr` | 0.93860 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | 1.39500 |
| `main.full_ic` | 0.00688 |
| `main.implied_turnover` | 13.30000 |
| `main.mean_ic` | -0.00551 |
| `main.nw_t10` | -0.59770 |
| `main.partial_ic` | 0.00397 |
| `main.partial_t` | 0.66800 |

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

- **[c1]**（置信度：`low`）在动态中证500成分股中，过去20个交易日正收益天数占比与负收益天数占比之差（净胜率）刻画收益路径的胜率结构，与收益幅度偏度所刻画的幅度不对称性信息不同；净胜率更高的股票未来5日收益更高，且该信号在控制规模、换手与动量后仍有独立残差预测力。
  - 依据：`main.mean_ic`、`main.full_ic`、`main.partial_ic` · 适用范围：动态中证500成分股，20日回看、5日前瞻，2023-01-09至2025-12-23样本外窗口 · 边界限制：该假设在本轮检验中未获支持：主项平均秩相关为负且不显著，完整控制残差 IC 为正但 t 值不足，不能据此确认独立预测力。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）严格基于示性函数构造的净胜率主项在样本外窗口的平均秩相关为负，Newey-West t(10) 为负且绝对值不足2，未达到主项显著性门槛；分期看2023-2024为正但不显著，2025转为负且接近显著，方向不一致。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.days` · 适用范围：主项表达式 rank(safe_div(rolling_sum(I(ret>0),20)-rolling_sum(I(ret<0),20),20))，动态中证500成分股 · 边界限制：仅反映该样本外窗口与20日回看设定；分期方向不一致提示信号稳定性不足。
- **[c3]**（置信度：`high`）在控制规模、换手与动量等变量后，主项的完整控制残差 IC 为正但 t 值不足2，部分控制残差 IC 同样为正且 t 值不足2，均未达到残差显著性门槛。
  - 依据：`main.full_ic`、`main.full_ctrl_t10`、`main.partial_ic`、`main.partial_t` · 适用范围：主项在完整控制与部分控制设定下的残差预测力 · 边界限制：残差 IC 点估计为正但统计不显著，不能据此断言存在独立残差预测力。
- **[c4]**（置信度：`high`）主项组合在0x、1x与2x交易成本下的超额收益均为负，且随成本上升进一步恶化；组合换手较高，隐含换手亦处于较高水平，年化收益与信息比率均为负。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`main.implied_turnover`、`bt.ann_return`、`bt.ir` · 适用范围：主项多空组合回测，76次调仓，2023-01-16至2025-12-22执行窗口 · 边界限制：成本表现结论依赖该回测设定与成本假设；高换手意味着成本敏感度高。

### 竞争解释与反证分析

- **[c5]**（置信度：`medium`）反证口径（以 positive/negative 收益幅度替代示性函数天数计数）的平均秩相关为负且 Newey-West t(10) 显著为负，语义裁决为方向相反；该反证结果与主项均未呈现正向预测力，说明错误口径并非仅因缺失负收益天数项而偶然失效，幅度型构造在本样本中同样不具正向预测性。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`main.mean_ic`、`main.nw_t10` · 适用范围：反证口径与主项在相同样本外窗口的对照 · 边界限制：反证语义裁决与历史七门禁参考严格分离；反证显著为负不直接等价于主项机制被证伪，仅构成竞争性解释与方向性反证。

### 研究局限与风险边界

- **[c6]**（置信度：`high`）程序化门禁裁决为 rejects，历史七项门禁均未通过；主项与反证口径的日度秩自相关均处于较高水平，且与短期收益、规模、波动等变量存在一定相关性，信号可能受既有风格暴露与低换手惯性影响。
  - 依据：`main.daily_rank_autocorr`、`challenge.daily_rank_autocorr`、`main.corr_ret5`、`main.corr_log_float_mv`、`main.corr_vol10`、`challenge.corr_ret5` · 适用范围：门禁裁决与相关性诊断 · 边界限制：相关性诊断仅刻画线性关联，不能替代因果识别；高自相关可能放大回测中的持续性暴露。

### 下一步可证伪检验建议

- **[c7]**（置信度：`medium`）后续可在更长样本与不同回看窗口（如10日、40日）下重复净胜率构造，并检验其对收益幅度偏度、波动与短期反转的中性化处理，以区分胜率结构与幅度不对称性信息。
  - 依据：`main.corr_vol10`、`main.corr_ret5`、`main.causal_high_vol_ic`、`main.causal_low_vol_ic` · 适用范围：净胜率信号的稳健性与机制区分检验 · 边界限制：属于待检验设计，当前证据不足以支持该信号的有效性。
