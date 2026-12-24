# 长下影线承接假设与反证检验（开发集）（P05-T E_T-1.0 结构化研究报告）

> **研究问题**：在动态中证500成分股中，个股日内下影线相对实体或振幅的比例是否代表逢低买盘承接？请设计明确的上影线或纯振幅反证以检验其是否仅为短期反转代理。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`neutral(rolling_mean(safe_div(emin(hfq_open, hfq_close) - hfq_low, hfq_high - hfq_low), 20))`
- **反证表达式**：`neutral(rolling_mean(log(hfq_high) - log(hfq_low), 20))`
- **回看窗口 / 最小截面 / 成员口径**：主 20 / 反证 20 / 联合 20 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 1.73% |
| `bt.beta` | 0.82400 |
| `bt.excess_0x` | 2.67% |
| `bt.excess_1x` | -1.83% |
| `bt.excess_2x` | -6.14% |
| `bt.ir` | -0.30950 |
| `bt.sharpe` | 0.09310 |
| `bt.turnover` | 14.98250 |
| `challenge.causal_high_vol_ic` | -0.04718 |
| `challenge.causal_low_vol_ic` | -0.04081 |
| `challenge.corr_log_float_mv` | 0.20770 |
| `challenge.corr_low_turn60` | -0.43150 |
| `challenge.corr_mom_230_20` | 0.32480 |
| `challenge.corr_ret5` | 0.01020 |
| `challenge.corr_rolling_beta60` | 0.24160 |
| `challenge.corr_vol10` | 0.63230 |
| `challenge.coverage` | 0.97180 |
| `challenge.daily_rank_autocorr` | 0.99450 |
| `challenge.days` | 711.00000 |
| `challenge.implied_turnover` | 2.76000 |
| `challenge.mean_ic` | -0.04214 |
| `challenge.nw_t10` | -4.33570 |
| `main.causal_high_vol_ic` | 0.01310 |
| `main.causal_low_vol_ic` | 0.01335 |
| `main.corr_log_float_mv` | 0.04380 |
| `main.corr_low_turn60` | 0.15590 |
| `main.corr_mom_230_20` | 0.06460 |
| `main.corr_ret5` | -0.02760 |
| `main.corr_rolling_beta60` | -0.13000 |
| `main.corr_vol10` | -0.19020 |
| `main.coverage` | 0.97180 |
| `main.daily_rank_autocorr` | 0.95040 |
| `main.days` | 711.00000 |
| `main.full_ctrl_t10` | 0.30400 |
| `main.full_ic` | 0.00112 |
| `main.implied_turnover` | 11.12000 |
| `main.mean_ic` | 0.01330 |
| `main.nw_t10` | 2.93120 |
| `main.partial_ic` | 0.01133 |
| `main.partial_t` | 2.83400 |

### 事前联合筛选门禁（程序核对）

- **主项平均秩相关 >= 0.01**：通过
- **主项 NW t(10) >= 2.0**：通过
- **分期方向一致为正**：通过
- **部分控制残差 IC > 0 且 t >= 2**：通过
- **完整控制残差 IC > 0 且 t >= 2**：未通过
- **1x 与 2x 交易成本下超额均为正**：未通过
- **历史第7项对照参考(反证显著为正，不替代反证语义)**：未通过

## 二、结构化研究论断与经济分析

### 核心经济假设

- **[c1]**（置信度：`medium`）若日内下影线相对振幅比例在20日平滑与行业中性化后仍对个股未来5日收益具有正向预测力，则该比例可被解释为逢低买盘承接信号；反之，若其预测力在完整控制后消失并被纯振幅反证解释，则更符合短期反转/波动代理。
  - 依据：`main.mean_ic`、`main.full_ic`、`challenge.mean_ic` · 适用范围：动态中证500成分股，验证窗口2020-01-16至2022-12-21，20日平滑与行业中性化 · 边界限制：该假设为待检验命题，不能仅凭主项IC显著即认定承接机制成立。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项信号在验证窗口内平均秩相关为正且NW t统计量超过常规阈值，分期方向一致为正；但加入完整控制后残差IC接近零且t统计量不显著，部分控制残差仍为正且显著。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：主项信号，验证窗口全样本 · 边界限制：完整控制残差未通过显著性门槛，说明主项预测力对控制变量敏感。
- **[c3]**（置信度：`high`）主项策略在零成本下超额为正，但在1x与2x交易成本下超额均为负，且换手率较高；反证信号平均秩相关为负且NW t统计量显著为负。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`challenge.mean_ic`、`challenge.nw_t10` · 适用范围：主项与纯振幅反证策略，验证窗口 · 边界限制：成本后超额为负表明该信号难以覆盖交易成本，不能据此声称策略可交易。

### 竞争解释与反证分析

- **[c4]**（置信度：`medium`）纯振幅反证信号与主项信号在相同平滑与中性化框架下呈现显著负向预测力，且反证语义判定为alert；这支持主项预测力可能主要反映短期反转或波动代理，而非独立的逢低买盘承接机制。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`main.corr_vol10`、`main.corr_ret5` · 适用范围：反证对照与相关性诊断 · 边界限制：反证为负向显著并不等同于唯一机制证明，仍需结合完整控制残差与成本后表现综合判断。

### 研究局限与风险边界

- **[c5]**（置信度：`high`）程序化裁决为rejects，完整控制残差门槛与1x/2x成本超额门槛均未通过；因此不能声称全部门禁通过，也不能将主项IC显著直接解释为独立承接机制。
  - 依据：`main.full_ctrl_t10`、`bt.excess_1x`、`bt.excess_2x` · 适用范围：门禁裁决与策略可交易性 · 边界限制：历史第7项对照参考为legacy_only，不替代反证语义；结论受验证窗口与动态成分股范围限制。

### 下一步可证伪检验建议

- **[c6]**（置信度：`medium`）后续可在更严格的多因子中性化与不同平滑窗口下，联合检验下影线比例与纯振幅的增量信息，并评估成本后净超额是否稳定为正。
  - 依据：`main.full_ic`、`main.full_ctrl_t10`、`challenge.mean_ic`、`bt.excess_1x` · 适用范围：后续研究设计 · 边界限制：当前证据仅覆盖单一验证窗口与给定公式设定。
