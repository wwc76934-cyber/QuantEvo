# 下跌日负收益振幅占总收益波动之比（下行风险份额）（P05-R E_R 结构化研究报告）

> **研究问题**：在动态中证500成分股中，个股过去一段交易日内下跌日负收益率绝对值累计（或下行半波动）占全部交易日绝对收益率累计之比，是否比无方向总波动率更能捕捉恐慌抛压与下行风险补偿？请明确控制传统 10 日波动率与短期反转，设计反证并评估费后表现。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`neutral(safe_div(rolling_mean(rolling_sum(negative(ret(hfq_close, 1)), 20), 5), rolling_mean(rolling_sum(abs(ret(hfq_close, 1)), 20), 5)))`
- **反证表达式**：`neutral(safe_div(rolling_mean(rolling_sum(negative(ret(hfq_close, 1)) * ret(hfq_close, 1), 60), 5), rolling_mean(rolling_sum(ret(hfq_close, 1) * ret(hfq_close, 1), 60), 5)))`
- **回看窗口 / 最小截面 / 成员口径**：主 25 / 反证 65 / 联合 65 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 3.00% |
| `bt.beta` | 0.96790 |
| `bt.excess_0x` | -1.53% |
| `bt.excess_1x` | -5.70% |
| `bt.excess_2x` | -9.69% |
| `bt.ir` | -0.64430 |
| `bt.sharpe` | 0.13360 |
| `bt.turnover` | 16.61510 |
| `challenge.causal_high_vol_ic` | -0.04387 |
| `challenge.causal_low_vol_ic` | -0.01667 |
| `challenge.corr_log_float_mv` | 0.20240 |
| `challenge.corr_low_turn60` | -0.13200 |
| `challenge.corr_mom_230_20` | 0.20110 |
| `challenge.corr_ret5` | 0.08220 |
| `challenge.corr_rolling_beta60` | 0.02630 |
| `challenge.corr_vol10` | 0.20730 |
| `challenge.coverage` | 0.99980 |
| `challenge.daily_rank_autocorr` | 0.99380 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 4.94000 |
| `challenge.mean_ic` | -0.02339 |
| `challenge.nw_t10` | -2.70620 |
| `main.causal_high_vol_ic` | 0.04312 |
| `main.causal_low_vol_ic` | -0.00150 |
| `main.corr_log_float_mv` | -0.15850 |
| `main.corr_low_turn60` | 0.00750 |
| `main.corr_mom_230_20` | -0.04160 |
| `main.corr_ret5` | -0.22520 |
| `main.corr_rolling_beta60` | 0.03130 |
| `main.corr_vol10` | -0.16380 |
| `main.coverage` | 0.99980 |
| `main.daily_rank_autocorr` | 0.98460 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | 0.25400 |
| `main.full_ic` | 0.00182 |
| `main.implied_turnover` | 12.71000 |
| `main.mean_ic` | 0.00952 |
| `main.nw_t10` | 1.01770 |
| `main.partial_ic` | 0.01084 |
| `main.partial_t` | 1.36100 |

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

- **[c1]**（置信度：`low`）在动态中证500成分股中，过去20日下跌日负收益率绝对值累计占全部交易日绝对收益率累计之比（经5日平滑、行业内中性化）刻画恐慌抛压与下行风险补偿，该比例越高未来5日收益越高；在剥离10日波动率与5日短期反转后仍应保留正向预测力，并优于无方向总波动率与60日平方加权下行占比。
  - 依据：`main.mean_ic`、`main.full_ic`、`main.partial_ic`、`challenge.mean_ic` · 适用范围：动态中证500成分股，2023-01至2025-12评估窗口，5日持有期 · 边界限制：该假设在本次评估中未获支持：主项平均秩相关未达传统门槛，完整控制残差IC不显著，反证方向相反，程序化裁决为rejects。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项（20日下行占比、5日平滑、行业内中性化）在评估窗口内平均秩相关为正但幅度很小，NW t(10)未达传统显著性门槛；分期看2023-2024为负、2025为正，方向不一致。部分控制残差IC为正但t值未达2，完整控制（加入10日波动率与5日反转）后残差IC进一步收缩且t值显著低于2，说明主项的正向信息在控制传统波动率与短期反转后基本不显著。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：主项全样本与分期统计 · 边界限制：仅反映秩相关与残差回归统计，不构成因果识别；分期样本量不均衡（2023-2024为480日、2025为237日）。
- **[c3]**（置信度：`high`）费后表现方面，主项组合在0x、1x、2x交易成本下的超额收益均为负，且随成本上升而恶化；组合年化换手与隐含换手均处于较高水平，换手负担明显，信息比率与夏普比率偏低，beta接近1。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`main.implied_turnover`、`bt.ir`、`bt.sharpe`、`bt.beta`、`bt.ann_return` · 适用范围：主项组合回测（76次调仓，2023-01至2025-12） · 边界限制：回测结果依赖成本假设与调仓频率设定；未做容量与冲击成本的进一步分解。

### 竞争解释与反证分析

- **[c4]**（置信度：`medium`）反证（60日平方加权下行占比）的语义预期为正，但观测到的平均秩相关为负且NW t(10)显著为负，语义裁决为opposed；同时主项与10日波动率、5日反转、对数流通市值均呈负相关，与60日低换手代理呈近零相关。这提示主项的正向秩相关可能更多反映与低波动/反转因子的共线结构而非独立的恐慌抛压补偿，且反证方向与假设预期相反，构成对“下行占比优于无方向总波动率”这一论断的反证。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`main.corr_vol10`、`main.corr_ret5`、`main.corr_log_float_mv`、`main.corr_low_turn60`、`challenge.corr_low_turn60`、`challenge.corr_vol10` · 适用范围：反证语义与因子相关性结构 · 边界限制：相关性为横截面秩相关，不能直接等同于因子暴露或因果机制；反证语义裁决与历史7门参考相互独立，不可混用。

### 研究局限与风险边界

- **[c5]**（置信度：`high`）本次评估存在多重限制：主项平均秩相关与NW t值均未通过传统门槛，完整控制残差IC不显著，分期方向不一致，1x与2x成本下超额均为负，程序化裁决为rejects，因此不能声称假设成立或全部门禁通过；此外反证语义为opposed，与假设预期方向相反。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.full_ic`、`main.full_ctrl_t10`、`bt.excess_1x`、`bt.excess_2x`、`challenge.mean_ic`、`challenge.nw_t10` · 适用范围：整体评估结论与门禁状态 · 边界限制：裁决基于sealed_holdout评估窗口与给定成本假设，结论外推至其他市场状态或其他股票池需重新验证。

### 下一步可证伪检验建议

- **[c6]**（置信度：`medium`）后续可在更长样本与不同市场状态下检验下行占比因子的分期稳定性，并构造对10日波动率与5日反转的正交化版本，同时以换手约束或更长平滑窗口降低换手负担，检验费后超额能否转正；并需重新设计方向预期明确的反证以区分独立下行补偿与低波动共线解释。
  - 依据：`main.partial_ic`、`main.full_ic`、`bt.turnover`、`main.implied_turnover`、`challenge.mean_ic`、`main.corr_vol10`、`main.corr_ret5` · 适用范围：后续研究设计建议 · 边界限制：属于研究建议而非已验证结论；正交化与换手约束可能进一步削弱信号强度。
