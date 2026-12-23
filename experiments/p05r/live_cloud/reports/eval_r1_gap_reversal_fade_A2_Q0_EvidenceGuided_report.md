# 隔夜跳空后的日内回吐耦合强度（P05-R E_R 结构化研究报告）

> **研究问题**：在动态中证500成分股中，个股在发生隔夜跳空后当日日内收益朝相反方向回吐的耦合强度（即隔夜涨跌与同日日内修正的负向协同关系）是否具有独立于传统短期反转与换手率的五日预测价值？请自主设计可证伪假设、低换手表达、具有明确金融语义的反证实验，并检验真实双周交易成本。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`cs_zscore(rolling_mean(-corr(hfq_open / lag(hfq_close, 1) - 1, hfq_close / hfq_open - 1, 60), 60) - spearman_corr(rolling_mean(-corr(hfq_open / lag(hfq_close, 1) - 1, hfq_close / hfq_open - 1, 60), 60), ret(hfq_close, 5), 20) - spearman_corr(rolling_mean(-corr(hfq_open / lag(hfq_close, 1) - 1, hfq_close / hfq_open - 1, 60), 60), turn, 20))`
- **反证表达式**：`cs_zscore(rolling_mean(corr(hfq_open / lag(hfq_close, 1) - 1, hfq_close / hfq_open - 1, 20), 5) - spearman_corr(rolling_mean(corr(hfq_open / lag(hfq_close, 1) - 1, hfq_close / hfq_open - 1, 20), 5), ret(hfq_close, 5), 20) - spearman_corr(rolling_mean(corr(hfq_open / lag(hfq_close, 1) - 1, hfq_close / hfq_open - 1, 20), 5), turn, 20))`
- **回看窗口 / 最小截面 / 成员口径**：主 139 / 反证 44 / 联合 139 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | -2.13% |
| `bt.beta` | 0.93480 |
| `bt.excess_0x` | -5.15% |
| `bt.excess_1x` | -10.40% |
| `bt.excess_2x` | -15.37% |
| `bt.ir` | -1.56460 |
| `bt.sharpe` | -0.10080 |
| `bt.turnover` | 21.91460 |
| `challenge.causal_high_vol_ic` | 0.01821 |
| `challenge.causal_low_vol_ic` | -0.00001 |
| `challenge.corr_log_float_mv` | -0.01360 |
| `challenge.corr_low_turn60` | -0.03360 |
| `challenge.corr_mom_230_20` | -0.02380 |
| `challenge.corr_ret5` | -0.00830 |
| `challenge.corr_rolling_beta60` | 0.02800 |
| `challenge.corr_vol10` | 0.04210 |
| `challenge.coverage` | 0.99760 |
| `challenge.daily_rank_autocorr` | 0.97050 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 18.38000 |
| `challenge.mean_ic` | 0.00449 |
| `challenge.nw_t10` | 0.84100 |
| `main.causal_high_vol_ic` | -0.01454 |
| `main.causal_low_vol_ic` | 0.00674 |
| `main.corr_log_float_mv` | 0.02220 |
| `main.corr_low_turn60` | 0.03780 |
| `main.corr_mom_230_20` | 0.01420 |
| `main.corr_ret5` | -0.00730 |
| `main.corr_rolling_beta60` | -0.04340 |
| `main.corr_vol10` | -0.02970 |
| `main.coverage` | 0.99760 |
| `main.daily_rank_autocorr` | 0.96170 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | -0.74300 |
| `main.full_ic` | -0.00228 |
| `main.implied_turnover` | 23.90000 |
| `main.mean_ic` | 0.00149 |
| `main.nw_t10` | 0.26110 |
| `main.partial_ic` | -0.00136 |
| `main.partial_t` | -0.42600 |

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

- **[c1]**（置信度：`low`）在动态中证500成分股中，隔夜跳空与同日日内收益的负向耦合强度（隔夜涨跌被日内反向回吐的程度）在剥离短期反转与换手率后，对未来5日收益具有正向预测力，且该效应在低换手表达下可覆盖双周交易成本。
  - 依据：`main.mean_ic`、`main.full_ic`、`bt.excess_2x` · 适用范围：动态中证500成分股，2023-01-09至2025-12-23样本外窗口，5日预测周期 · 边界限制：该假设在本样本中未获统计支持，主项IC与全控制残差IC均不显著且方向不稳定，需视为待检验而非已证实的命题。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项信号的平均秩相关IC为正但幅度很小，Newey-West t统计量远低于常规显著性阈值；在加入短期反转与换手率的部分控制与完整控制后，残差IC转为负值且t统计量不显著，说明主项在控制传统因子后未呈现稳定的正向增量预测力。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：主项信号在样本外窗口的横截面预测表现 · 边界限制：仅反映线性秩相关与残差回归口径，未覆盖非线性或条件状态依赖的预测结构。
- **[c3]**（置信度：`medium`）主项信号的分期方向不一致：早期子期IC为正但不显著，后期子期IC转为负且t统计量为负，未通过分期方向一致性要求。
  - 依据：`main.mean_ic`、`main.nw_t10` · 适用范围：2023-2024与2025两个子期的方向稳定性 · 边界限制：子期划分较粗，后期样本天数较少，方向翻转可能受市场状态影响。
- **[c4]**（置信度：`high`）主项组合在零成本、1倍与2倍双周交易成本下的超额收益均为负，且随成本倍数上升而进一步恶化；组合年化收益为负、信息比与夏普为负，换手率与隐含换手均处于较高水平，换手负担明显。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.ann_return`、`bt.ir`、`bt.sharpe`、`bt.turnover`、`main.implied_turnover` · 适用范围：主项信号对应的多头组合回测，含双周调仓成本情景 · 边界限制：回测基于动态成分股与给定成本假设，未考虑冲击成本的时变结构。

### 竞争解释与反证分析

- **[c5]**（置信度：`medium`）反证实验（缩短相关窗口并改变平滑结构的对照表达）的观测平均IC为正但t统计量不显著，按反证语义判定为方向未明；该结果既不支持也不否定主项机制，提示主项与对照表达的差异可能更多来自窗口与平滑设定而非耦合强度本身的经济含义。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10` · 适用范围：反证对照表达在样本外窗口的表现 · 边界限制：反证语义判定为unknown，不能据此排除或确认替代解释。
- **[c6]**（置信度：`medium`）主项与低换手率因子的横截面相关性为正，指向主项在低换手股票上取值更高，即主项可能部分承载了低换手/流动性溢价的信息，而非独立的隔夜-日内耦合定价机制；同时主项与波动率、滚动贝塔等风险特征存在弱相关，提示其暴露可能部分来自风格与风险维度。
  - 依据：`main.corr_low_turn60`、`main.corr_vol10`、`main.corr_rolling_beta60`、`main.corr_log_float_mv` · 适用范围：主项信号与传统风格因子的横截面相关性 · 边界限制：相关性为弱相关，不能单独确立因果归属，需结合残差检验综合判断。

### 研究局限与风险边界

- **[c7]**（置信度：`medium`）主项信号日度秩自相关较高、隐含换手偏高，低换手表达未能有效压低换手负担；且主项在高低波动分组中的因果IC符号相反，说明效应在不同波动状态下可能异质，整体平均口径可能掩盖状态依赖结构。
  - 依据：`main.daily_rank_autocorr`、`main.implied_turnover`、`main.causal_high_vol_ic`、`main.causal_low_vol_ic` · 适用范围：信号换手特征与波动状态异质性 · 边界限制：分组IC为描述性统计，未做正式的状态交互检验。

### 下一步可证伪检验建议

- **[c8]**（置信度：`low`）后续可在更细的波动状态与流动性分层下检验隔夜-日内耦合的条件预测力，并采用换手约束或持仓缓冲的低换手构造，检验在扣除双周成本后是否存在可交易的正向增量。
  - 依据：`main.causal_high_vol_ic`、`main.causal_low_vol_ic`、`bt.excess_2x`、`bt.turnover` · 适用范围：后续研究设计建议 · 边界限制：属于研究路线建议，尚未在本样本中验证。
