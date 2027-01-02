# 中期日收益率上行极值与下行极值的不对称偏度（P05-R E_R 结构化研究报告）

> **研究问题**：在动态中证500成分股中，个股过去一段交易日内最大单日涨幅与最大单日跌幅（或正收益幅度与负收益幅度均值）的不对称性（彩票型右偏偏好代理），在剥离传统短期反转与波动率风格后，是否对未来五日超额收益具有可交易的预测价值？请设计明确金融语义的反证并评估换手与成本。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`neutral(safe_div(rolling_max(ret(hfq_close, 1), 20) - rolling_min(ret(hfq_close, 1), 20), rolling_std(ret(hfq_close, 1), 20)))`
- **反证表达式**：`neutral(safe_div(spearman_corr(ret(hfq_close, 1), lag(ret(hfq_close, 1), 1), 20), rolling_std(ret(hfq_close, 1), 20)))`
- **回看窗口 / 最小截面 / 成员口径**：主 21 / 反证 22 / 联合 22 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 4.21% |
| `bt.beta` | 0.98800 |
| `bt.excess_0x` | 0.16% |
| `bt.excess_1x` | -4.59% |
| `bt.excess_2x` | -9.13% |
| `bt.ir` | -0.80900 |
| `bt.sharpe` | 0.19230 |
| `bt.turnover` | 18.74070 |
| `challenge.causal_high_vol_ic` | -0.00020 |
| `challenge.causal_low_vol_ic` | -0.01051 |
| `challenge.corr_log_float_mv` | 0.00220 |
| `challenge.corr_low_turn60` | -0.03140 |
| `challenge.corr_mom_230_20` | -0.00300 |
| `challenge.corr_ret5` | 0.00760 |
| `challenge.corr_rolling_beta60` | 0.02090 |
| `challenge.corr_vol10` | 0.04840 |
| `challenge.coverage` | 0.99990 |
| `challenge.daily_rank_autocorr` | 0.91420 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 15.43000 |
| `challenge.mean_ic` | -0.00796 |
| `challenge.nw_t10` | -1.68870 |
| `main.causal_high_vol_ic` | -0.00377 |
| `main.causal_low_vol_ic` | -0.00553 |
| `main.corr_log_float_mv` | -0.01050 |
| `main.corr_low_turn60` | 0.00760 |
| `main.corr_mom_230_20` | 0.00370 |
| `main.corr_ret5` | -0.02000 |
| `main.corr_rolling_beta60` | -0.00130 |
| `main.corr_vol10` | 0.05050 |
| `main.coverage` | 0.99990 |
| `main.daily_rank_autocorr` | 0.88800 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | -0.64600 |
| `main.full_ic` | -0.00219 |
| `main.implied_turnover` | 17.86000 |
| `main.mean_ic` | -0.00509 |
| `main.nw_t10` | -1.34900 |
| `main.partial_ic` | -0.00592 |
| `main.partial_t` | -1.76600 |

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

- **[c1]**（置信度：`medium`）在动态中证500成分股中，过去20个交易日最大单日涨幅相对最大单日跌幅的过度不对称（右偏彩票型偏好代理）在剥离短期反转与波动率风格后，仍应对未来5日超额收益具有负向预测价值，即不对称性越高、未来5日超额收益越低。
  - 依据：`main.mean_ic`、`main.full_ic`、`main.partial_ic` · 适用范围：动态中证500成分股，20日窗口，未来5日超额收益，剥离短期反转与波动率后的残差预测 · 边界限制：该假设依赖投资者对极端正收益的过度外推与注意力偏差机制，但本数据集仅能检验统计预测关系，无法直接识别行为机制；且主项与残差IC均为负但未达显著门槛。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项平均秩相关为负且不显著，Newey-West t(10)未达到常规显著性门槛；分期看2023-2024与2025两段方向均为负，其中2025段负向更强但整体仍未通过方向一致为正的门禁。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.days`、`main.coverage` · 适用范围：全样本评估窗口，动态中证500成分股，主项信号 · 边界限制：主项IC绝对值很小，统计上无法拒绝零假设；分期样本量不均衡，2025段天数明显少于2023-2024段。
- **[c3]**（置信度：`high`）在部分控制与完整控制短期反转、波动率等风格后，主项残差IC仍为负且t值未达显著门槛；完整控制残差IC的负向幅度较部分控制进一步收窄，说明控制变量吸收了部分信号但未使其转为正向显著。
  - 依据：`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：剥离短期反转与波动率风格后的残差预测，动态中证500成分股 · 边界限制：残差IC为负且不显著，不能据此断言信号在控制后消失或存在；控制变量集合的完备性受限于给定字段。
- **[c4]**（置信度：`high`）回测层面，零成本超额为正但幅度很小，1倍与2倍交易成本下超额均转为负；组合换手负担很高，隐含换手与实现换手均处于高位，成本对超额侵蚀显著。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`main.implied_turnover`、`bt.ir`、`bt.sharpe` · 适用范围：动态中证500成分股回测，76次再平衡，含1x/2x成本情景 · 边界限制：零成本超额为正但极小，成本后为负；高换手使策略对交易成本高度敏感，回测未覆盖更细成本结构。

### 竞争解释与反证分析

- **[c5]**（置信度：`medium`）反证语义要求正向稳健性，但反证项观测到的平均秩相关为负且t值未达显著，语义裁决为unknown；这提示主项的负向关系可能并非彩票型右偏偏好的独立增量，而更可能与反转或波动率等既有风格暴露的残余相关，或仅为样本内噪声。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`challenge.corr_vol10`、`challenge.corr_ret5`、`main.corr_vol10`、`main.corr_ret5` · 适用范围：反证对照与风格相关性诊断，动态中证500成分股 · 边界限制：反证语义裁决为unknown，不能据此确认或排除竞争解释；相关性为线性秩相关，未刻画非线性交互。

### 研究局限与风险边界

- **[c6]**（置信度：`medium`）主项与反证项的原始换手相关性符号相反，且主项与低换手代理的相关性为正，提示信号与换手结构存在耦合；同时日度秩自相关较高，信号持续性可能放大换手负担，使成本后表现承压。
  - 依据：`main.corr_low_turn60`、`challenge.corr_low_turn60`、`main.daily_rank_autocorr`、`challenge.daily_rank_autocorr`、`bt.turnover` · 适用范围：换手与信号持续性诊断，动态中证500成分股 · 边界限制：相关性仅反映线性关联，不能确定因果方向；换手代理定义差异可能影响符号解读。

### 下一步可证伪检验建议

- **[c7]**（置信度：`medium`）后续应在更严格的成本与容量约束下，检验该不对称性信号在控制短期反转与波动率后的增量信息是否稳定，并设计方向明确的安慰剂与负向对照以区分真实行为偏差与风格残余。
  - 依据：`main.full_ic`、`main.full_ctrl_t10`、`challenge.mean_ic`、`bt.excess_1x`、`bt.excess_2x` · 适用范围：后续验证设计，动态中证500成分股 · 边界限制：当前程序化裁决为rejects，任何后续检验需先解决主项不显著与成本后为负的问题。
