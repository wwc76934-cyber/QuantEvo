# 换手率时序分位（ts_rank(turn)）相对静态低换手风格的剥离检验（P05-T E_T-1.0 结构化研究报告）

> **研究问题**：在动态中证500成分股中，个股当日换手率在其过去中期窗口内的时序百分位（ts_rank(turn, N)），在控制静态低换手因子（low_turn60）与市值后，是否仍具独立于静态流动性风格的预测能力？若被风格完全吸收请诚实判定为伪 Alpha。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`neutral(rolling_mean(ts_rank(turn, 60), 20))`
- **反证表达式**：`neutral(rolling_mean(ts_rank(turn, 120), 20))`
- **回看窗口 / 最小截面 / 成员口径**：主 79 / 反证 139 / 联合 139 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 6.41% |
| `bt.beta` | 1.04280 |
| `bt.excess_0x` | 0.89% |
| `bt.excess_1x` | -2.58% |
| `bt.excess_2x` | -5.93% |
| `bt.ir` | -0.31990 |
| `bt.sharpe` | 0.27480 |
| `bt.turnover` | 13.52080 |
| `challenge.causal_high_vol_ic` | -0.02596 |
| `challenge.causal_low_vol_ic` | -0.01848 |
| `challenge.corr_log_float_mv` | 0.03330 |
| `challenge.corr_low_turn60` | -0.07690 |
| `challenge.corr_mom_230_20` | -0.00080 |
| `challenge.corr_ret5` | 0.02460 |
| `challenge.corr_rolling_beta60` | -0.00220 |
| `challenge.corr_vol10` | 0.23190 |
| `challenge.coverage` | 0.98530 |
| `challenge.daily_rank_autocorr` | 0.99400 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 5.47000 |
| `challenge.mean_ic` | -0.02032 |
| `challenge.nw_t10` | -3.13200 |
| `main.causal_high_vol_ic` | -0.03052 |
| `main.causal_low_vol_ic` | -0.01400 |
| `main.corr_log_float_mv` | 0.02230 |
| `main.corr_low_turn60` | 0.02340 |
| `main.corr_mom_230_20` | -0.03520 |
| `main.corr_ret5` | 0.03810 |
| `main.corr_rolling_beta60` | -0.03350 |
| `main.corr_vol10` | 0.21190 |
| `main.coverage` | 0.98530 |
| `main.daily_rank_autocorr` | 0.99130 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | -0.93700 |
| `main.full_ic` | -0.00454 |
| `main.implied_turnover` | 7.84000 |
| `main.mean_ic` | -0.01808 |
| `main.nw_t10` | -2.98200 |
| `main.partial_ic` | -0.01651 |
| `main.partial_t` | -3.10400 |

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

- **[c1]**（置信度：`low`）经20日平滑的60日时序换手分位在行业中性化后，可能捕捉中期流动性拥挤度的缓慢变化，并在控制静态低换手因子与市值后保留独立预测力，同时换手率处于可覆盖成本的水平。
  - 依据：`main.mean_ic`、`main.full_ic`、`main.implied_turnover`、`bt.excess_1x` · 适用范围：动态中证500成分股，2023-01-09至2025-12-23评估窗口 · 边界限制：该假设在本样本中未获支持：主项IC方向为负、完整控制残差IC不显著、1x成本超额为负，且换手率高于假设所要求的可覆盖水平。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项平均秩相关为负且NW t统计量显著为负，分期方向在2023-2024与2025两段均为负，未达到主项IC与显著性门禁。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.days`、`main.coverage` · 适用范围：主项 neutral(rolling_mean(ts_rank(turn,60),20))，全样本与分期 · 边界限制：仅反映秩相关统计，不构成对收益来源的因果解释；分期样本长度不同，2025段天数较少。
- **[c3]**（置信度：`high`）部分控制残差IC为负且t统计量显著为负；完整控制残差IC为负但t统计量不显著，说明在加入静态低换手与市值控制后独立预测力未通过门禁。
  - 依据：`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：主项在部分控制与完整控制下的残差IC · 边界限制：残差IC符号为负，不能据此声称存在正向独立Alpha；完整控制下不显著亦不能排除其他未控制风格的影响。
- **[c4]**（置信度：`high`）回测在0x成本下超额为正，但在1x与2x交易成本下超额均为负，且换手率处于较高水平，成本覆盖门禁未通过。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`main.implied_turnover`、`bt.ir`、`bt.sharpe` · 适用范围：主项回测，76次再平衡，2023-01-16至2025-12-22执行区间 · 边界限制：成本假设为1x/2x情景，实际交易成本与冲击成本可能不同；0x超额为正不代表可交易收益。

### 经济机制解读

- **[c6]**（置信度：`medium`）主项与短期波动类暴露存在正相关，且与静态低换手因子相关性较弱，提示时序换手分位可能更多承载波动/短期风格信息而非独立于静态流动性风格的拥挤度信息。
  - 依据：`main.corr_vol10`、`main.corr_low_turn60`、`main.corr_ret5`、`main.corr_log_float_mv`、`main.causal_high_vol_ic`、`main.causal_low_vol_ic` · 适用范围：主项与候选风格因子的截面相关性及因果IC · 边界限制：相关性为截面统计，不能证明唯一机制；因果IC为负向，机制解释仅为竞争性假说。

### 竞争解释与反证分析

- **[c5]**（置信度：`medium`）反证项（120日窗口）平均IC为负且NW t统计量显著为负，语义判定为opposed，与主项负向结果一致，提示该信号方向与假设预期相反，而非仅由窗口选择造成。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`challenge.corr_vol10`、`challenge.corr_low_turn60` · 适用范围：反证项 neutral(rolling_mean(ts_rank(turn,120),20))，独立反证语义 · 边界限制：反证语义与历史7门禁参考严格分离；反证项同样为负向，不能单独区分是风格吸收还是方向性反转机制。

### 研究局限与风险边界

- **[c7]**（置信度：`high`）程序化裁决为rejects，历史7项门禁均未通过，因此不能声称该信号通过任何正向门禁或具备可交易独立Alpha。
  - 依据：`main.mean_ic`、`main.full_ic`、`bt.excess_1x`、`bt.excess_2x`、`main.implied_turnover` · 适用范围：E_T-1.0统一协议下的程序化裁决 · 边界限制：裁决基于当前样本与协议参数；结论限于动态中证500成分股与给定窗口，不外推至其他股票池或时期。

### 下一步可证伪检验建议

- **[c8]**（置信度：`low`）后续可在更长样本与不同股票池上检验时序换手分位与波动暴露的条件独立性，并测试反向信号（低时序换手分位）在成本后是否具备可交易性。
  - 依据：`main.corr_vol10`、`main.full_ic`、`bt.excess_1x`、`challenge.mean_ic` · 适用范围：未来研究设计建议 · 边界限制：仅为测试建议，不构成当前样本的实证结论。
