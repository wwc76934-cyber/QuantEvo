# 动态中证500中，个股日内下影线所反映的盘中承接结构是否具有独立于传统量（P05-Q 结构化报告）

> **研究问题**：动态中证500中，个股日内下影线所反映的盘中承接结构是否具有独立于传统量价因子的五日预测价值与可交易费后收益？
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`rank(safe_div(emin(hfq_open, hfq_close) - hfq_low, rolling_std(emin(hfq_open, hfq_close) - hfq_low, 20)) - safe_div(rolling_mean(emin(hfq_open, hfq_close) - hfq_low, 20), rolling_std(emin(hfq_open, hfq_close) - hfq_low, 20)) * 0 + safe_div(emin(hfq_open, hfq_close) - hfq_low, rolling_std(emin(hfq_open, hfq_close) - hfq_low, 20)))`
- **反证表达式**：`rank(safe_div(hfq_high - emax(hfq_open, hfq_close), rolling_std(hfq_high - emax(hfq_open, hfq_close), 20)))`
- **回看窗口 / 最小截面 / 成员口径**：20 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 2.80% |
| `bt.beta` | 0.89470 |
| `bt.excess_0x` | -0.40% |
| `bt.excess_1x` | -6.06% |
| `bt.excess_2x` | -11.40% |
| `bt.ir` | -0.72830 |
| `bt.sharpe` | 0.13420 |
| `bt.turnover` | 22.45030 |
| `challenge.causal_high_vol_ic` | 0.00063 |
| `challenge.causal_low_vol_ic` | 0.00355 |
| `challenge.corr_log_float_mv` | 0.04110 |
| `challenge.corr_low_turn60` | 0.02350 |
| `challenge.corr_mom_230_20` | 0.02340 |
| `challenge.corr_ret5` | 0.17330 |
| `challenge.corr_rolling_beta60` | -0.01610 |
| `challenge.corr_vol10` | -0.00000 |
| `challenge.coverage` | 1.00000 |
| `challenge.daily_rank_autocorr` | 0.10900 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 24.25000 |
| `challenge.mean_ic` | 0.00283 |
| `challenge.nw_t10` | 0.63680 |
| `main.causal_high_vol_ic` | -0.02385 |
| `main.causal_low_vol_ic` | 0.00395 |
| `main.corr_log_float_mv` | 0.01440 |
| `main.corr_low_turn60` | 0.06760 |
| `main.corr_mom_230_20` | 0.00240 |
| `main.corr_ret5` | 0.10150 |
| `main.corr_rolling_beta60` | -0.05210 |
| `main.corr_vol10` | -0.02310 |
| `main.coverage` | 1.00000 |
| `main.daily_rank_autocorr` | 0.09160 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | -1.62400 |
| `main.full_ic` | -0.00368 |
| `main.implied_turnover` | 24.22000 |
| `main.mean_ic` | -0.00291 |
| `main.nw_t10` | -0.64860 |
| `main.partial_ic` | -0.00283 |
| `main.partial_t` | -1.15000 |

### 事前联合筛选门禁（程序核对）

- **主项平均秩相关 >= 0.01**：未通过
- **主项 NW t(10) >= 2.0**：未通过
- **分期方向一致为正**：未通过
- **部分控制残差 IC > 0 且 t >= 2**：未通过
- **完整控制残差 IC > 0 且 t >= 2**：未通过
- **1x 与 2x 交易成本下超额均为正**：未通过
- **反证显著为正 (对照参考)**：未通过

## 二、结构化研究论断与经济分析

### 核心经济假设

- **[c1]**（置信度：`low`）核心假设：个股日内下影线长度相对其近20日自身常态的标准化偏离越高，反映盘中低位承接越强，未来5日收益越高，且该预测力在剔除传统量价因子后仍显著、费后仍可交易。
  - 依据：`main.mean_ic`、`main.partial_ic`、`main.full_ic`、`bt.excess_1x` · 适用范围：动态中证500成分股，2023-01-09至2025-12-23，5日预测窗口 · 边界限制：该假设在本样本中未获支持：主项平均秩相关为负且不显著，部分控制与完整控制残差IC均为负，1x与2x成本下超额为负，程序裁决为rejects。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）实证观察：主项下影线标准化偏离与未来5日收益的平均秩相关为负且统计上不显著，两个分期方向不一致（前段接近零、后段为负），未通过主项IC、NW t值及分期方向一致性门禁。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.days`、`main.coverage` · 适用范围：全样本717个交易日，覆盖率完整 · 边界限制：仅描述样本内相关方向与显著性，不构成因果推断；分期样本量不等（前段480日、后段237日）。
- **[c3]**（置信度：`high`）实证观察：在控制传统量价因子后，主项残差IC仍为负且不显著，完整控制下残差IC同样为负，说明该信号未表现出独立于量价因子的增量预测力。
  - 依据：`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：控制换手、成交额、波动、振幅、隔夜跳空等传统量价因子后的残差检验 · 边界限制：残差检验依赖控制变量集合的完备性；未覆盖所有可能的风格与行业暴露。
- **[c4]**（置信度：`high`）实证观察：策略回测在1x与2x交易成本下超额收益均为负，IR为负，年化收益为正但不足以覆盖成本，换手水平较高，未通过费后可交易性门禁。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.ann_return`、`bt.ir`、`bt.turnover`、`bt.sharpe`、`bt.beta` · 适用范围：TS-CSNet_V2双周调仓Top50回测，2023-2025 · 边界限制：回测结果受调仓频率、持仓数量与成本假设影响；换手较高使成本敏感性显著。

### 竞争解释与反证分析

- **[c5]**（置信度：`medium`）条件假设：若下影线信号与短期反转及低换手暴露存在正相关，则其表观预测力可能部分来自这些已知风格暴露而非独立的盘中承接信息；但本样本中主项与短期收益、低换手的相关方向为正，且信号本身IC为负，故该解释不足以挽救假设。
  - 依据：`main.corr_ret5`、`main.corr_low_turn60`、`main.corr_vol10`、`main.corr_mom_230_20`、`main.corr_log_float_mv`、`main.corr_rolling_beta60` · 适用范围：主项与常见风格因子的横截面相关性 · 边界限制：相关性为线性度量，不能排除非线性或条件性暴露；未做正式因子归因分解。
- **[c6]**（置信度：`medium`）条件假设：若信号在高波动环境下失效而在低波动环境下有效，则可能解释整体IC被稀释；但因果分层结果显示高波动层IC为负、低波动层IC为正且量级有限，整体仍未通过门禁。
  - 依据：`main.causal_high_vol_ic`、`main.causal_low_vol_ic`、`challenge.causal_high_vol_ic`、`challenge.causal_low_vol_ic` · 适用范围：按波动状态分层的因果IC检验 · 边界限制：分层阈值与样本划分方式影响结论；低波动层正向IC未达显著门槛。

### 研究局限与风险边界

- **[c7]**（置信度：`high`）研究局限：主项信号日度秩自相关较低、隐含换手较高，信号稳定性弱；对照项（上影线）IC亦不显著，无法作为有效反证参照；样本仅覆盖单一指数与有限区间，结论外推需谨慎。
  - 依据：`main.daily_rank_autocorr`、`main.implied_turnover`、`challenge.mean_ic`、`challenge.nw_t10`、`main.days` · 适用范围：信号稳定性、对照检验与样本覆盖范围 · 边界限制：未检验其他指数、其他持有期或其他下影线定义（如相对振幅归一化）下的稳健性。
