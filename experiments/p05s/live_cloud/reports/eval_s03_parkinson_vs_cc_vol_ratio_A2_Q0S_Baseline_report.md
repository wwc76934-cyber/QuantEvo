# 高低振幅波动与收盘对收盘波动率之比（日内噪声比）（P05-R E_R 结构化研究报告）

> **研究问题**：在动态中证500成分股中，个股基于最高价/最低价振幅衡量的日内波动幅度（log(high/low) 滚动均值）与传统收盘对收盘收益率标准差之比，是否刻画了日内无方向噪声摩擦并对未来五日收益具有独立于静态波动率的预测能力？请设计竞争反证并检验双周交易成本。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`rank(safe_div(rolling_mean(log(hfq_high) - log(hfq_low), 20), rolling_std(safe_div(hfq_close, hfq_open) - 1, 20)))`
- **反证表达式**：`rank(rolling_std(ret(hfq_close, 1), 20))`
- **回看窗口 / 最小截面 / 成员口径**：主 20 / 反证 21 / 联合 21 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 8.31% |
| `bt.beta` | 0.86010 |
| `bt.excess_0x` | 3.81% |
| `bt.excess_1x` | -0.84% |
| `bt.excess_2x` | -5.28% |
| `bt.ir` | -0.15330 |
| `bt.sharpe` | 0.42120 |
| `bt.turnover` | 17.66450 |
| `challenge.causal_high_vol_ic` | -0.01372 |
| `challenge.causal_low_vol_ic` | -0.07882 |
| `challenge.corr_log_float_mv` | 0.07220 |
| `challenge.corr_low_turn60` | -0.55700 |
| `challenge.corr_mom_230_20` | 0.09770 |
| `challenge.corr_ret5` | 0.00710 |
| `challenge.corr_rolling_beta60` | 0.52800 |
| `challenge.corr_vol10` | 0.85280 |
| `challenge.coverage` | 0.99990 |
| `challenge.daily_rank_autocorr` | 0.98100 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 5.19000 |
| `challenge.mean_ic` | -0.06275 |
| `challenge.nw_t10` | -3.61290 |
| `main.causal_high_vol_ic` | 0.01405 |
| `main.causal_low_vol_ic` | 0.02529 |
| `main.corr_log_float_mv` | 0.02340 |
| `main.corr_low_turn60` | 0.15900 |
| `main.corr_mom_230_20` | 0.06600 |
| `main.corr_ret5` | -0.03360 |
| `main.corr_rolling_beta60` | -0.23700 |
| `main.corr_vol10` | -0.38020 |
| `main.coverage` | 0.99990 |
| `main.daily_rank_autocorr` | 0.92950 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | 0.28700 |
| `main.full_ic` | 0.00102 |
| `main.implied_turnover` | 13.95000 |
| `main.mean_ic` | 0.02252 |
| `main.nw_t10` | 3.03230 |
| `main.partial_ic` | 0.01561 |
| `main.partial_t` | 4.46200 |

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

- **[c1]**（置信度：`medium`）个股日内振幅对数滚动均值与同日收盘对开盘日内收益波动之比，刻画单位方向性波动所承载的日内无方向噪声摩擦；该比值越高，未来5日收益越可能因噪声摩擦被过度定价而出现反转或低预期收益，且该信息应独立于静态收盘波动率水平。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：动态中证500成分股，2023-01-09至2025-12-23样本外评估窗口，20日滚动窗口 · 边界限制：该假设的增量独立性仅得到部分支持：加入完整控制后残差IC不显著，不能视为已被证实。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项平均秩相关为正且NW t(10)显著为正，分期方向一致为正；但加入完整控制变量后，残差IC接近零且t值远低于常规显著性门槛，说明主项预测力在完整控制下未能保持统计显著。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：主项信号在全样本及分期、部分控制与完整控制设定下的IC表现 · 边界限制：完整控制残差IC不显著，不能据此宣称主项具有独立于静态波动率等控制变量的稳健增量预测能力。
- **[c3]**（置信度：`high`）回测在零成本下取得正超额，但在1倍与2倍交易成本下超额转为负值；同时主项隐含换手显著高于对照项，换手负担是成本敏感性的主要来源之一。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`main.implied_turnover`、`challenge.implied_turnover` · 适用范围：双周调仓回测，2023-01-16至2025-12-22执行区间 · 边界限制：成本假设为线性比例成本，未刻画冲击成本与容量约束；高换手使净超额对成本参数高度敏感。

### 竞争解释与反证分析

- **[c4]**（置信度：`medium`）静态收盘波动率对照项的平均秩相关为负且NW t(10)显著为负，反证语义判定为方向一致；该对照项与主项在波动率维度上存在明显相关性，提示主项的部分预测力可能来自与低波动/高波动定价效应的共同暴露，而非纯粹的日内无方向噪声摩擦机制。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`challenge.corr_vol10`、`main.corr_vol10`、`challenge.corr_low_turn60`、`main.corr_low_turn60` · 适用范围：主项与静态波动率对照项的相对表现及横截面相关性 · 边界限制：相关性证据只能说明共同暴露存在，不能单独识别因果机制；反证语义与旧版七门禁参考相互独立，不应混用。

### 研究局限与风险边界

- **[c5]**（置信度：`high`）程序化裁决为rejects：完整控制残差IC未达显著门槛，且1倍与2倍成本下超额均为负，因此不能声称全部门禁通过；主项在2025子期NW t(10)亦未达显著，样本外稳定性存疑。
  - 依据：`main.full_ic`、`main.full_ctrl_t10`、`bt.excess_1x`、`bt.excess_2x`、`main.nw_t10` · 适用范围：门禁裁决与分期稳健性 · 边界限制：裁决基于给定评估窗口与成本设定，结论不应外推至其他市场状态或成本结构。

### 下一步可证伪检验建议

- **[c6]**（置信度：`medium`）后续应检验在剔除静态波动率、换手率与流动性暴露后的正交化信号是否仍具预测力，并在更高换手成本与冲击成本模型下评估净超额的可实现性。
  - 依据：`main.full_ic`、`main.full_ctrl_t10`、`main.corr_low_turn60`、`main.corr_vol10`、`bt.turnover`、`main.implied_turnover` · 适用范围：信号正交化与成本稳健性检验设计 · 边界限制：属于研究设计建议，尚未在给定证据包中执行。
