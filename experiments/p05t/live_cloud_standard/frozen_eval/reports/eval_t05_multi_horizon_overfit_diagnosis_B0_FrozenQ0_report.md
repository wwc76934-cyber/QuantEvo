# 高频条件切换因子的样本内拟合与跨期稳健性诊断（P05-T E_T-1.0 结构化研究报告）

> **研究问题**：在动态中证500成分股中，用极短窗口（5日）收益率偏离叠加波动状态条件切换构造反转因子，往往在探索期录得较高指标但在跨期发生剧烈衰减。请研究如何通过结构简约化与跨分期一致性诊断，识别高样本外衰减风险并比较简约版本与条件切换版本的跨期稳健性。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`rank(-1 * rolling_mean(ret(hfq_close, 5), 3) * where(safe_div(rolling_std(ret(hfq_close, 1), 20), rolling_std(ret(hfq_close, 1), 120)) > 1, 0.5, 1))`
- **反证表达式**：`rank(-1 * rolling_mean(ret(hfq_close, 5), 3))`
- **回看窗口 / 最小截面 / 成员口径**：主 121 / 反证 8 / 联合 121 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 6.50% |
| `bt.beta` | 1.07350 |
| `bt.excess_0x` | 3.32% |
| `bt.excess_1x` | -2.50% |
| `bt.excess_2x` | -8.00% |
| `bt.ir` | -0.16690 |
| `bt.sharpe` | 0.25920 |
| `bt.turnover` | 22.31960 |
| `challenge.causal_high_vol_ic` | 0.06903 |
| `challenge.causal_low_vol_ic` | 0.00384 |
| `challenge.corr_log_float_mv` | -0.09080 |
| `challenge.corr_low_turn60` | -0.02880 |
| `challenge.corr_mom_230_20` | -0.01210 |
| `challenge.corr_ret5` | -0.85100 |
| `challenge.corr_rolling_beta60` | 0.01900 |
| `challenge.corr_vol10` | -0.07670 |
| `challenge.coverage` | 0.99980 |
| `challenge.daily_rank_autocorr` | 0.89460 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 25.52000 |
| `challenge.mean_ic` | 0.01993 |
| `challenge.nw_t10` | 1.58510 |
| `main.causal_high_vol_ic` | 0.06582 |
| `main.causal_low_vol_ic` | 0.00380 |
| `main.corr_log_float_mv` | -0.09140 |
| `main.corr_low_turn60` | -0.02420 |
| `main.corr_mom_230_20` | -0.01220 |
| `main.corr_ret5` | -0.83130 |
| `main.corr_rolling_beta60` | 0.01620 |
| `main.corr_vol10` | -0.08710 |
| `main.coverage` | 0.99980 |
| `main.daily_rank_autocorr` | 0.89160 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | -0.26300 |
| `main.full_ic` | -0.00111 |
| `main.implied_turnover` | 25.22000 |
| `main.mean_ic` | 0.01911 |
| `main.nw_t10` | 1.59220 |
| `main.partial_ic` | 0.01257 |
| `main.partial_t` | 1.77800 |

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

- **[c1]**（置信度：`medium`）极短窗口反转在动态中证500成分股中主要暴露于短期收益风格（corr_ret5），硬阈值波动状态切换虽能提升全控制残差显著性，但引入换手与状态不对称；用连续波动比温和降权叠加短窗平滑，可在保留残差信息的同时降低换手与跨期衰减风险，使简约版本与条件切换版本的稳健性差异可被跨分期一致性诊断识别。
  - 依据：`main.corr_ret5`、`main.full_ic`、`main.full_ctrl_t10`、`main.implied_turnover`、`challenge.implied_turnover` · 适用范围：动态中证500成分股，2023-01-09至2025-12-23评估窗口 · 边界限制：该假设为研究起点，尚未经独立样本外或跨市场验证；硬阈值切换的增量显著性在完整控制下未获支持。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项（连续波动比温和降权叠加短窗平滑）的平均秩相关（main.mean_ic）为正，但NW t(10)（main.nw_t10）未达到常规显著性门槛；全控制残差IC（main.full_ic）为负且其t值（main.full_ctrl_t10）为负，部分控制残差IC（main.partial_ic）为正但t值（main.partial_t）未达门槛。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.full_ic`、`main.full_ctrl_t10`、`main.partial_ic`、`main.partial_t` · 适用范围：主项因子在sealed_holdout评估窗口的全样本统计 · 边界限制：统计显著性不足，不能据此断言因子有效；全控制残差为负提示在控制多风格后信息消失或反转。
- **[c3]**（置信度：`high`）主项与简约挑战版本（challenge）的换手水平均较高（main.implied_turnover与challenge.implied_turnover），且主项在1x与2x交易成本下的超额收益（bt.excess_1x、bt.excess_2x）均为负，0x成本下超额（bt.excess_0x）为正；主项与挑战版本的平均秩相关（main.mean_ic、challenge.mean_ic）接近，挑战版本NW t值（challenge.nw_t10）亦未达显著门槛。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`main.implied_turnover`、`challenge.implied_turnover`、`main.mean_ic`、`challenge.mean_ic`、`challenge.nw_t10` · 适用范围：主项与简约挑战版本在评估窗口的回测与统计对比 · 边界限制：成本后超额为负表明高换手侵蚀收益；两版本差异在统计上不显著，无法据此判定简约化带来稳健性提升。

### 竞争解释与反证分析

- **[c4]**（置信度：`medium`）主项与挑战版本的平均秩相关均与短期收益风格（corr_ret5）呈强负相关，且高波动状态下的条件IC（causal_high_vol_ic）明显高于低波动状态（causal_low_vol_ic），提示观测到的IC可能主要反映短期收益风格暴露与波动状态不对称，而非独立于风格的条件切换信息；全控制残差IC为负进一步支持该竞争解释。
  - 依据：`main.corr_ret5`、`challenge.corr_ret5`、`main.causal_high_vol_ic`、`main.causal_low_vol_ic`、`challenge.causal_high_vol_ic`、`challenge.causal_low_vol_ic`、`main.full_ic` · 适用范围：主项与挑战版本在评估窗口的风格相关与条件IC分解 · 边界限制：相关与条件IC分解为描述性证据，不能排除其他未控制风格或非线性机制；反证语义裁决为unknown，未提供独立方向性确认。

### 研究局限与风险边界

- **[c5]**（置信度：`high`）程序化门禁裁决为rejects：主项NW t值、部分与完整控制残差显著性、以及1x/2x成本下超额均为负或未达门槛，历史第7项反证参考亦未通过；因此不能声称因子通过全部检验，跨期稳健性结论受限。
  - 依据：`main.nw_t10`、`main.partial_t`、`main.full_ctrl_t10`、`bt.excess_1x`、`bt.excess_2x` · 适用范围：E_T-1.0程序化门禁与历史7项门禁结果 · 边界限制：门禁为固定阈值裁决，未考虑多重检验校正与样本期结构变化；结论仅适用于当前评估窗口与因子定义。

### 下一步可证伪检验建议

- **[c6]**（置信度：`medium`）建议在独立样本外区间与不同成分股动态调整频率下，对连续波动比降权参数与短窗平滑长度做敏感性分析，并采用跨分期一致性诊断（分期方向、分期IC衰减幅度、换手与成本后超额）比较简约版本与条件切换版本的稳健性差异。
  - 依据：`main.mean_ic`、`challenge.mean_ic`、`main.implied_turnover`、`challenge.implied_turnover`、`bt.excess_1x` · 适用范围：后续研究设计建议 · 边界限制：当前评估窗口内两版本统计差异不显著，需更长样本与独立区间验证。
