# 中期价格收益二阶加速度（近期收益减前期收益）（P05-T E_T-1.0 结构化研究报告）

> **研究问题**：在动态中证500成分股中，个股近期收盘收益率（如近10日）相对前一段滞后同长度收盘收益率的二阶加速度变化，在剥离一阶传统动量与短期反转暴露后，是否具有独立的未来五日预测价值？请设计一阶动量反证并检验换手与费后表现。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`rank(rolling_mean(delta(ret(hfq_close, 10), 10), 60) - rolling_mean(rolling_mean(delta(ret(hfq_close, 10), 10), 60) * ret(hfq_close, 20), 1) - rolling_mean(rolling_mean(delta(ret(hfq_close, 10), 10), 60) * ret(hfq_close, 230), 1))`
- **反证表达式**：`rank(rolling_mean(delta(ret(hfq_close, 10), 10), 120) - rolling_mean(rolling_mean(delta(ret(hfq_close, 10), 10), 120) * ret(hfq_close, 20), 1) - rolling_mean(rolling_mean(delta(ret(hfq_close, 10), 10), 120) * ret(hfq_close, 230), 1))`
- **回看窗口 / 最小截面 / 成员口径**：主 231 / 反证 231 / 联合 231 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | -3.09% |
| `bt.beta` | 1.07420 |
| `bt.excess_0x` | -6.59% |
| `bt.excess_1x` | -11.28% |
| `bt.excess_2x` | -15.74% |
| `bt.ir` | -1.19900 |
| `bt.sharpe` | -0.12500 |
| `bt.turnover` | 19.78540 |
| `challenge.causal_high_vol_ic` | -0.04503 |
| `challenge.causal_low_vol_ic` | 0.00676 |
| `challenge.corr_log_float_mv` | -0.01760 |
| `challenge.corr_low_turn60` | 0.01240 |
| `challenge.corr_mom_230_20` | -0.16770 |
| `challenge.corr_ret5` | 0.11150 |
| `challenge.corr_rolling_beta60` | -0.00030 |
| `challenge.corr_vol10` | 0.08140 |
| `challenge.coverage` | 0.99880 |
| `challenge.daily_rank_autocorr` | 0.97320 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 20.55000 |
| `challenge.mean_ic` | -0.00603 |
| `challenge.nw_t10` | -0.58630 |
| `main.causal_high_vol_ic` | -0.03152 |
| `main.causal_low_vol_ic` | -0.00885 |
| `main.corr_log_float_mv` | -0.01220 |
| `main.corr_low_turn60` | 0.03730 |
| `main.corr_mom_230_20` | -0.15890 |
| `main.corr_ret5` | 0.11560 |
| `main.corr_rolling_beta60` | 0.00070 |
| `main.corr_vol10` | 0.07570 |
| `main.coverage` | 0.99880 |
| `main.daily_rank_autocorr` | 0.97320 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | -0.37100 |
| `main.full_ic` | -0.00226 |
| `main.implied_turnover` | 20.35000 |
| `main.mean_ic` | -0.01445 |
| `main.nw_t10` | -1.34420 |
| `main.partial_ic` | -0.00466 |
| `main.partial_t` | -0.71200 |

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

- **[c1]**（置信度：`high`）若二阶加速度信号承载独立于一阶动量的信息，则在剥离20日反转与230日动量暴露后，长窗平滑的加速度残差仍应对未来5日收益保持正向预测；若残差IC消失或转负，则该信号更可能是动量/反转的非线性重述。
  - 依据：`main.full_ic`、`main.partial_ic`、`main.mean_ic` · 适用范围：动态中证500成分股，2023-01-09至2025-12-23评估窗口，未来5日收益预测 · 边界限制：该假设以残差IC方向与显著性作为独立信息判据，未直接检验非线性重述的具体函数形式。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项信号的平均秩相关为负且未达到正向显著性门槛，NW t(10)同样为负；分期看两个子区间方向均为负，未呈现一致正向预测。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.days` · 适用范围：主项60日平滑加速度信号，全样本评估窗口 · 边界限制：仅反映样本内评估窗口的秩相关统计，不构成对样本外其他市场状态的推断。
- **[c3]**（置信度：`high`）在控制一阶动量与反转暴露后，主项部分控制残差IC与完整控制残差IC均为负且未达到正向显著性门槛，完整控制t值亦为负；因此剥离一阶暴露后未观察到独立的正向预测残差。
  - 依据：`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：主项信号，20日反转与230日动量控制下的残差检验 · 边界限制：残差检验依赖线性控制设定，无法排除非线性控制形式下的残余信息。
- **[c4]**（置信度：`high`）回测层面主项在零成本、1倍与2倍交易成本下的超额收益均为负，年化收益与信息比率亦为负，且换手水平很高；成本上升使超额进一步恶化。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.ann_return`、`bt.ir`、`bt.turnover`、`main.implied_turnover` · 适用范围：主项信号76次调仓的回测区间，含成本敏感性 · 边界限制：回测结果受调仓频率与成本假设影响，换手极高时成本敏感性尤为突出。

### 竞争解释与反证分析

- **[c5]**（置信度：`medium`）反证（长窗120日平滑）版本的平均秩相关与NW t(10)同样为负且不显著，反证语义判定为unknown；结合主项与反证均未出现正向增量证据，更支持“该二阶加速度信号主要是一阶动量/反转暴露的非线性重述或噪声”这一竞争性解释，而非独立信息源。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`main.corr_mom_230_20`、`main.corr_ret5` · 适用范围：主项与反证对照，剥离一阶暴露后的增量检验 · 边界限制：反证语义为unknown而非显著负向，竞争性解释尚未被强反证确认，仅为主项与反证一致不支持独立信息的归纳。

### 研究局限与风险边界

- **[c6]**（置信度：`high`）程序化裁决为rejects，历史七项门禁均未通过；因此不能声称该信号在任何门槛下通过检验，结论仅限本评估窗口与既定控制设定。
  - 依据：`main.mean_ic`、`main.full_ic`、`bt.excess_1x`、`bt.excess_2x` · 适用范围：E_T-1.0统一协议下的门禁裁决与结论边界 · 边界限制：裁决基于固定评估窗口与线性控制，未覆盖其他市场制度或替代构造。

### 下一步可证伪检验建议

- **[c7]**（置信度：`medium`）后续可在非线性控制（如分位数回归或树模型残差化）与不同平滑窗口下重检残差IC，并检验低换手构造能否在扣除成本后保留任何增量信息。
  - 依据：`main.partial_ic`、`main.full_ic`、`bt.turnover`、`challenge.mean_ic` · 适用范围：信号改进与稳健性再检验方向 · 边界限制：属于待验证方向，当前证据不支持其必然产生正向结果。
