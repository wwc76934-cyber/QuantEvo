# 日内开收盘收益反转信号的衰减半衰期与换手成本平衡（P05-T E_T-1.0 结构化研究报告）

> **研究问题**：在动态中证500成分股中，日内收益率（close/open - 1）的短期滚动均值通常伴随极高换手率。请研究不同平滑周期下 0x→1x 交易成本拖累的变化规律，判断其毛超额是否足以覆盖双周调仓摩擦，若不能覆盖须如实证伪。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`rank(-safe_div(rolling_mean(hfq_close / hfq_open - 1, 5), rolling_std(hfq_close / hfq_open - 1, 20)))`
- **反证表达式**：`rank(-rolling_mean(hfq_close / hfq_open - 1, 5))`
- **回看窗口 / 最小截面 / 成员口径**：主 20 / 反证 5 / 联合 20 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 4.70% |
| `bt.beta` | 0.94590 |
| `bt.excess_0x` | 1.71% |
| `bt.excess_1x` | -4.14% |
| `bt.excess_2x` | -9.66% |
| `bt.ir` | -0.43590 |
| `bt.sharpe` | 0.21130 |
| `bt.turnover` | 22.78550 |
| `challenge.causal_high_vol_ic` | 0.07203 |
| `challenge.causal_low_vol_ic` | 0.00101 |
| `challenge.corr_log_float_mv` | -0.09130 |
| `challenge.corr_low_turn60` | 0.02260 |
| `challenge.corr_mom_230_20` | -0.02230 |
| `challenge.corr_ret5` | -0.90090 |
| `challenge.corr_rolling_beta60` | -0.00270 |
| `challenge.corr_vol10` | -0.09740 |
| `challenge.coverage` | 1.00000 |
| `challenge.daily_rank_autocorr` | 0.76280 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 25.01000 |
| `challenge.mean_ic` | 0.01854 |
| `challenge.nw_t10` | 1.71510 |
| `main.causal_high_vol_ic` | 0.07092 |
| `main.causal_low_vol_ic` | -0.00525 |
| `main.corr_log_float_mv` | -0.09300 |
| `main.corr_low_turn60` | 0.03390 |
| `main.corr_mom_230_20` | -0.02510 |
| `main.corr_ret5` | -0.85260 |
| `main.corr_rolling_beta60` | -0.00940 |
| `main.corr_vol10` | -0.11070 |
| `main.coverage` | 1.00000 |
| `main.daily_rank_autocorr` | 0.77470 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | -0.82600 |
| `main.full_ic` | -0.00295 |
| `main.implied_turnover` | 24.72000 |
| `main.mean_ic` | 0.01356 |
| `main.nw_t10` | 1.34320 |
| `main.partial_ic` | 0.01250 |
| `main.partial_t` | 2.05900 |

### 事前联合筛选门禁（程序核对）

- **主项平均秩相关 >= 0.01**：通过
- **主项 NW t(10) >= 2.0**：未通过
- **分期方向一致为正**：通过
- **部分控制残差 IC > 0 且 t >= 2**：通过
- **完整控制残差 IC > 0 且 t >= 2**：未通过
- **1x 与 2x 交易成本下超额均为正**：未通过
- **历史第7项对照参考(反证显著为正，不替代反证语义)**：未通过

## 二、结构化研究论断与经济分析

### 核心经济假设

- **[c1]**（置信度：`medium`）日内收益（close/open-1）的短期滚动均值刻画的是短期反转/过度反应而非持续动量：过去5日日内收益均值越高，未来5日收益越低；缩短平滑周期可降低滞后与与corr_ret5的共线性，经波动率归一化后负向信号的毛超额或可覆盖双周调仓的1x交易成本。
  - 依据：`main.mean_ic`、`challenge.mean_ic`、`main.corr_ret5`、`challenge.corr_ret5` · 适用范围：动态中证500成分股，双周调仓，2023-01-09至2025-12-23评估窗口 · 边界限制：该假设的收益覆盖部分已被程序化裁决否定；方向性仅由主项与反证项的秩相关符号支持，未构成因果确认。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项（5日均值/20日波动归一化负向信号）平均秩相关为正但NW t(10)未达显著门槛；全控制残差IC为负且t值为负，说明在完整控制集下主项增量信息不成立。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.full_ic`、`main.full_ctrl_t10`、`main.partial_ic`、`main.partial_t` · 适用范围：主项全样本717个交易日 · 边界限制：部分控制残差为正且显著，但完整控制后符号反转，提示增量信息对控制变量集合敏感。
- **[c3]**（置信度：`high`）回测显示0x成本下超额为正，但1x与2x成本下超额均为负，IR为负；换手率处于极高水平，隐含换手与实测换手同量级，双周调仓摩擦显著侵蚀毛超额。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.ir`、`bt.turnover`、`main.implied_turnover`、`challenge.implied_turnover` · 适用范围：双周调仓回测，76次调仓，2023-01-16至2025-12-22执行区间 · 边界限制：成本假设为线性比例成本；未区分冲击成本与佣金结构，换手口径为组合层面近似。

### 竞争解释与反证分析

- **[c4]**（置信度：`medium`）反证项（未做波动率归一化的5日滚动均值）平均秩相关为正且NW t(10)高于主项，但其与corr_ret5呈强负相关，且反证语义裁决为unknown；这提示主项信号可能主要承载与短期反转因子高度重叠的暴露，而非独立的日内收益信息，方向性证据不足以支持唯一机制解释。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`challenge.corr_ret5`、`main.corr_ret5`、`challenge.causal_high_vol_ic`、`challenge.causal_low_vol_ic` · 适用范围：主项与反证项对比，全样本及高/低波动分组 · 边界限制：反证语义为unknown，不能据此断言方向已被独立确认；共线性诊断仅基于秩相关，未做正交化回归。

### 研究局限与风险边界

- **[c5]**（置信度：`high`）程序化门禁裁决为rejects：主项NW t(10)、完整控制残差、1x/2x成本超额及历史第7项对照均未通过，仅主项平均秩相关、分期方向一致与部分控制残差通过；因此不能声称该信号在双周调仓下具备可交易性。
  - 依据：`main.nw_t10`、`main.full_ctrl_t10`、`bt.excess_1x`、`bt.excess_2x`、`main.mean_ic`、`main.partial_t` · 适用范围：E_T-1.0统一协议门禁裁决 · 边界限制：门禁为程序化固定阈值判定，未纳入交易成本非线性与容量约束的细化建模。

### 证据不足 / 明确标记未知项

- **[c7]**（置信度：`low`）高波动分组下主项与反证项的因果IC均明显高于低波动分组，但该分组差异是否由波动率归一化本身驱动、还是由样本构成差异驱动，当前证据无法判定。
  - 依据：`main.causal_high_vol_ic`、`main.causal_low_vol_ic`、`challenge.causal_high_vol_ic`、`challenge.causal_low_vol_ic` · 适用范围：高/低波动分组因果IC对比 · 边界限制：分组为单变量切分，未控制市值、换手与行业暴露。

### 下一步可证伪检验建议

- **[c6]**（置信度：`medium`）后续应检验：在正交化corr_ret5后主项残差是否仍保留增量IC；并测试更长平滑周期与换手约束（如持仓缓冲/换手惩罚）下1x成本超额能否转正，以区分反转暴露与独立alpha。
  - 依据：`main.corr_ret5`、`main.full_ic`、`bt.turnover`、`bt.excess_1x`、`main.partial_ic` · 适用范围：信号构造与组合构建的后续验证 · 边界限制：需在独立样本外窗口复验，避免在同一评估窗口内过拟合调参。
