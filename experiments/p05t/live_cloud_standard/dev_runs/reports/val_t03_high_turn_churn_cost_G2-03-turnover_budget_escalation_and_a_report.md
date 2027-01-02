# 筹码换手摩擦比值的换手率与费后衰减检验（P05-T E_T-1.0 结构化研究报告）

> **研究问题**：在动态中证500成分股中，中期累计换手率与绝对价格变动幅度之比在不同平滑窗口下的换手率与费后净超额变化如何？请明确量化 0x→1x 成本拖累并检验是否可覆盖交易成本。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`neutral(-safe_div(rolling_sum(turn, 20), rolling_sum(abs(ret(hfq_close, 1)), 20)))`
- **反证表达式**：`neutral(-rolling_mean(turn, 20))`
- **回看窗口 / 最小截面 / 成员口径**：主 21 / 反证 20 / 联合 21 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 4.70% |
| `bt.beta` | 0.85470 |
| `bt.excess_0x` | 3.08% |
| `bt.excess_1x` | 1.03% |
| `bt.excess_2x` | -0.97% |
| `bt.ir` | 0.08900 |
| `bt.sharpe` | 0.24550 |
| `bt.turnover` | 6.74790 |
| `challenge.causal_high_vol_ic` | 0.02852 |
| `challenge.causal_low_vol_ic` | 0.03817 |
| `challenge.corr_log_float_mv` | 0.10520 |
| `challenge.corr_low_turn60` | 0.68000 |
| `challenge.corr_mom_230_20` | -0.12230 |
| `challenge.corr_ret5` | 0.00800 |
| `challenge.corr_rolling_beta60` | -0.25060 |
| `challenge.corr_vol10` | -0.37380 |
| `challenge.coverage` | 0.99410 |
| `challenge.daily_rank_autocorr` | 0.99770 |
| `challenge.days` | 711.00000 |
| `challenge.implied_turnover` | 1.93000 |
| `challenge.mean_ic` | 0.03616 |
| `challenge.nw_t10` | 5.61200 |
| `main.causal_high_vol_ic` | 0.01796 |
| `main.causal_low_vol_ic` | 0.02854 |
| `main.corr_log_float_mv` | 0.23780 |
| `main.corr_low_turn60` | 0.68150 |
| `main.corr_mom_230_20` | -0.01730 |
| `main.corr_ret5` | 0.02160 |
| `main.corr_rolling_beta60` | -0.19590 |
| `main.corr_vol10` | -0.12860 |
| `main.coverage` | 0.99410 |
| `main.daily_rank_autocorr` | 0.99440 |
| `main.days` | 711.00000 |
| `main.full_ctrl_t10` | 2.17500 |
| `main.full_ic` | 0.00931 |
| `main.implied_turnover` | 1.65000 |
| `main.mean_ic` | 0.02633 |
| `main.nw_t10` | 4.54970 |
| `main.partial_ic` | 0.02700 |
| `main.partial_t` | 5.44500 |

### 事前联合筛选门禁（程序核对）

- **主项平均秩相关 >= 0.01**：通过
- **主项 NW t(10) >= 2.0**：通过
- **分期方向一致为正**：通过
- **部分控制残差 IC > 0 且 t >= 2**：通过
- **完整控制残差 IC > 0 且 t >= 2**：通过
- **1x 与 2x 交易成本下超额均为正**：未通过
- **历史第7项对照参考(反证显著为正，不替代反证语义)**：通过

## 二、结构化研究论断与经济分析

### 核心经济假设

- **[c1]**（置信度：`medium`）中期累计换手率相对绝对价格变动幅度越高，可能反映成交活跃但价格未充分重估（筹码分散或过度交易），从而对未来5日收益形成负向预测；该关系需在控制规模、动量与波动后仍成立，且费后净超额须覆盖1x交易成本。
  - 依据：`main.mean_ic`、`main.full_ic`、`bt.excess_1x` · 适用范围：动态中证500成分股，验证期2020-01-16至2022-12-21，5日持有期 · 边界限制：该论断为待检验假设，其经济机制解释尚未被独立因果设计识别；成本覆盖条件在程序化裁决中未满足。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项信号在验证期呈现正向平均秩相关，且NW t统计量显著为正；分期方向一致为正。
  - 依据：`main.mean_ic`、`main.nw_t10` · 适用范围：主项表达式 neutral(-safe_div(rolling_sum(turn,20), rolling_sum(abs(ret(hfq_close,1)),20)))，验证期全样本 · 边界限制：仅反映秩相关方向与显著性，不构成因果证据；未包含成本后表现。
- **[c3]**（置信度：`high`）在部分控制与完整控制（规模、动量、波动等）后，主项残差IC仍为正且t统计量达到显著水平，但完整控制后的残差IC明显低于原始IC。
  - 依据：`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：主项信号，验证期，控制变量集见formula_meta · 边界限制：残差IC下降提示部分预测力与已有风格因子重叠；控制变量集有限，不能排除其他未控混杂。
- **[c4]**（置信度：`high`）回测中0x成本下超额为正，1x成本下超额仍为正但大幅收窄，2x成本下超额转为负；组合换手率处于较高水平。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover` · 适用范围：验证期回测，76次调仓，动态中证500成分股 · 边界限制：2x成本下超额为负，程序化裁决为rejects，不能声称全部门禁通过；换手率与成本假设对结论敏感。

### 竞争解释与反证分析

- **[c5]**（置信度：`medium`）反证对照（低换手率类信号）在预期负向语义下观测到显著正向IC，语义裁决为opposed，说明主项的正向预测力可能部分来自与低换手/低波动风格的共同暴露，而非换手率与价格变动之比本身的独立信息。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`challenge.corr_low_turn60`、`main.corr_low_turn60` · 适用范围：反证对照表达式 neutral(-rolling_mean(turn,20))，验证期 · 边界限制：反证语义裁决与历史7门禁参考严格分离；相关性为横截面相关，不能直接归因。

### 研究局限与风险边界

- **[c6]**（置信度：`high`）主项与低换手率对照信号存在较高横截面相关，且与规模、波动等风格存在相关暴露；完整控制后IC衰减，叠加2x成本下超额为负，表明该信号的独立增量信息与费后稳健性有限。
  - 依据：`main.corr_low_turn60`、`main.corr_log_float_mv`、`main.corr_vol10`、`main.full_ic`、`bt.excess_2x` · 适用范围：验证期全样本 · 边界限制：相关暴露与残差衰减仅描述统计关系，未做因果识别；成本敏感性依赖换手率估计。

### 下一步可证伪检验建议

- **[c7]**（置信度：`medium`）需在更长样本与不同市场状态下检验主项信号在完整控制后的增量IC稳定性，并采用更贴近实际的换手率与冲击成本模型复核1x/2x成本下的费后净超额。
  - 依据：`main.full_ic`、`bt.turnover`、`bt.excess_1x`、`bt.excess_2x` · 适用范围：后续研究设计建议 · 边界限制：当前验证期仅覆盖2020-2022，样本外与制度变化下的稳健性未知。
