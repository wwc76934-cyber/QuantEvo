# 多日价格净位移与累计路径总长度之比（趋势效率）（P05-R E_R 结构化研究报告）

> **研究问题**：在动态中证500成分股中，个股过去一段交易日内的收盘价净涨跌幅与逐日绝对涨跌幅累计和之比（Kaufman 多日路径效率，区分流畅单边趋势与剧烈来回拉锯），是否具有独立于短期反转与动量的五日预测价值？请结合路径方向（上涨效率 vs 下跌效率）设计反证实验并检验费后收益。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`rank(where(delta(hfq_close, 20) > 0, safe_div(delta(hfq_close, 20), rolling_sum(abs(delta(hfq_close, 1)), 20)), -safe_div(abs(delta(hfq_close, 20)), rolling_sum(abs(delta(hfq_close, 1)), 20))))`
- **反证表达式**：`rank(safe_div(abs(delta(hfq_close, 20)), rolling_sum(abs(delta(hfq_close, 1)), 20)))`
- **回看窗口 / 最小截面 / 成员口径**：主 21 / 反证 21 / 联合 21 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | -0.14% |
| `bt.beta` | 0.87450 |
| `bt.excess_0x` | -4.50% |
| `bt.excess_1x` | -8.58% |
| `bt.excess_2x` | -12.49% |
| `bt.ir` | -0.74340 |
| `bt.sharpe` | -0.00650 |
| `bt.turnover` | 16.78430 |
| `challenge.causal_high_vol_ic` | 0.01629 |
| `challenge.causal_low_vol_ic` | -0.00298 |
| `challenge.corr_log_float_mv` | -0.01040 |
| `challenge.corr_low_turn60` | -0.01960 |
| `challenge.corr_mom_230_20` | -0.03120 |
| `challenge.corr_ret5` | 0.01420 |
| `challenge.corr_rolling_beta60` | 0.00860 |
| `challenge.corr_vol10` | -0.01300 |
| `challenge.coverage` | 1.00000 |
| `challenge.daily_rank_autocorr` | 0.80700 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 21.61000 |
| `challenge.mean_ic` | 0.00178 |
| `challenge.nw_t10` | 0.22270 |
| `main.causal_high_vol_ic` | -0.08139 |
| `main.causal_low_vol_ic` | -0.00341 |
| `main.corr_log_float_mv` | 0.16020 |
| `main.corr_low_turn60` | -0.00670 |
| `main.corr_mom_230_20` | 0.01110 |
| `main.corr_ret5` | 0.43060 |
| `main.corr_rolling_beta60` | -0.01670 |
| `main.corr_vol10` | 0.19330 |
| `main.coverage` | 1.00000 |
| `main.daily_rank_autocorr` | 0.93060 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | -0.18000 |
| `main.full_ic` | -0.00125 |
| `main.implied_turnover` | 14.11000 |
| `main.mean_ic` | -0.02266 |
| `main.nw_t10` | -1.84930 |
| `main.partial_ic` | -0.01234 |
| `main.partial_t` | -1.50600 |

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

- **[c1]**（置信度：`medium`）方向分解的Kaufman路径效率（高上涨效率对应未来5日收益更高、高下跌效率对应未来5日收益更低）应比无方向绝对效率具有更强的独立五日预测力，且该预测力应独立于短期反转与动量。
  - 依据：`main.mean_ic`、`main.full_ic`、`challenge.mean_ic` · 适用范围：动态中证500成分股，20日路径效率对5日收益的横截面预测 · 边界限制：该假设在本样本中未获支持；方向分解主项与无方向对照均未呈现显著正向预测力。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项方向分解路径效率的平均秩相关为负且未达显著，Newey-West t统计量亦为负且未达常规显著阈值；分期看两个子区间方向均为负，后一子区间负向更明显。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.days` · 适用范围：主项全样本与分期IC · 边界限制：主项IC为负，与假设预期方向相反；不能据此声称存在正向预测价值。
- **[c3]**（置信度：`high`）在部分控制与完整控制后，主项残差IC均为负且t统计量未达显著，说明控制短期反转、动量等变量后主项并未呈现正向独立增量信息。
  - 依据：`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：主项残差IC与t统计 · 边界限制：残差IC为负且不显著，不能支持“独立于短期反转与动量的正向预测价值”这一假设。
- **[c4]**（置信度：`high`）主项组合在零成本、1倍与2倍交易成本下的超额收益均为负，且换手负担较高，费后表现随成本上升进一步恶化；年化收益、信息比率与夏普比率亦为负。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`bt.ann_return`、`bt.ir`、`bt.sharpe` · 适用范围：主项组合回测与费后收益 · 边界限制：零成本超额已为负，成本上升仅放大亏损；换手较高构成额外负担。

### 竞争解释与反证分析

- **[c5]**（置信度：`medium`）无方向绝对效率对照项的平均秩相关为正但不显著，且分期方向不一致；按反证语义其方向性检验结论为未知，不能作为主项方向假设的显著反证或支持证据。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`challenge.days` · 适用范围：无方向绝对效率对照项 · 边界限制：对照项未达显著且分期符号翻转，反证语义判定为unknown，不能替代主项结论。

### 研究局限与风险边界

- **[c6]**（置信度：`medium`）主项与短期反转代理的相关性较高，且与波动率、市值等风格变量存在一定相关；主项日度秩自相关较高，换手隐含水平不低，这些结构特征可能混淆路径效率的独立解释。
  - 依据：`main.corr_ret5`、`main.corr_vol10`、`main.corr_log_float_mv`、`main.daily_rank_autocorr`、`main.implied_turnover` · 适用范围：主项与风格/反转变量的相关性及换手特征 · 边界限制：相关性为样本内描述，不能单独确定因果或排除其他机制。

### 下一步可证伪检验建议

- **[c7]**（置信度：`low`）后续应在更严格的方向分解与中性化框架下，检验上涨效率与下跌效率的非对称预测力，并评估不同回看窗口与换手约束下的费后稳健性。
  - 依据：`main.full_ic`、`main.full_ctrl_t10`、`bt.excess_2x`、`bt.turnover` · 适用范围：后续验证设计 · 边界限制：当前样本未支持主假设，后续测试需避免过拟合并采用独立样本。
