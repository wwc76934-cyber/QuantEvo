# 换手率时序分位（ts_rank(turn)）相对静态低换手风格的剥离检验（P05-T E_T-1.0 结构化研究报告）

> **研究问题**：在动态中证500成分股中，个股当日换手率在其过去中期窗口内的时序百分位（ts_rank(turn, N)），在控制静态低换手因子（low_turn60）与市值后，是否仍具独立于静态流动性风格的预测能力？若被风格完全吸收请诚实判定为伪 Alpha。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`neutral(rolling_mean(ts_rank(turn, 120), 20))`
- **反证表达式**：`neutral(rolling_mean(ts_rank(turn, 60), 20))`
- **回看窗口 / 最小截面 / 成员口径**：主 139 / 反证 79 / 联合 139 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 8.63% |
| `bt.beta` | 1.07240 |
| `bt.excess_0x` | 2.43% |
| `bt.excess_1x` | -0.55% |
| `bt.excess_2x` | -3.43% |
| `bt.ir` | 0.00110 |
| `bt.sharpe` | 0.36100 |
| `bt.turnover` | 11.39320 |
| `challenge.causal_high_vol_ic` | -0.03052 |
| `challenge.causal_low_vol_ic` | -0.01400 |
| `challenge.corr_log_float_mv` | 0.02230 |
| `challenge.corr_low_turn60` | 0.02340 |
| `challenge.corr_mom_230_20` | -0.03520 |
| `challenge.corr_ret5` | 0.03810 |
| `challenge.corr_rolling_beta60` | -0.03350 |
| `challenge.corr_vol10` | 0.21190 |
| `challenge.coverage` | 0.98530 |
| `challenge.daily_rank_autocorr` | 0.99130 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 7.84000 |
| `challenge.mean_ic` | -0.01808 |
| `challenge.nw_t10` | -2.98200 |
| `main.causal_high_vol_ic` | -0.02596 |
| `main.causal_low_vol_ic` | -0.01848 |
| `main.corr_log_float_mv` | 0.03330 |
| `main.corr_low_turn60` | -0.07690 |
| `main.corr_mom_230_20` | -0.00080 |
| `main.corr_ret5` | 0.02460 |
| `main.corr_rolling_beta60` | -0.00220 |
| `main.corr_vol10` | 0.23190 |
| `main.coverage` | 0.98530 |
| `main.daily_rank_autocorr` | 0.99400 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | -0.69000 |
| `main.full_ic` | -0.00365 |
| `main.implied_turnover` | 5.47000 |
| `main.mean_ic` | -0.02032 |
| `main.nw_t10` | -3.13200 |
| `main.partial_ic` | -0.01753 |
| `main.partial_t` | -3.08900 |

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

- **[c1]**（置信度：`medium`）主项（120日窗口、20日平滑的换手时序百分位）被设想为刻画中期流动性状态而非短期交易噪声，并预期在控制静态低换手与市值后仍保留独立截面预测力，同时换手显著低于60日原始版本。
  - 依据：`main.mean_ic`、`main.full_ic`、`main.implied_turnover`、`challenge.implied_turnover` · 适用范围：动态中证500成分股，sealed_holdout评估窗口 · 边界限制：该设想在本样本中未获方向性支持，仅作为待检验命题保留。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项平均秩相关为负且绝对值未达历史门禁阈值，NW t(10)亦为负且未达阈值，分期方向一致为负；程序化裁决为rejects。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.days` · 适用范围：主项全样本与分期 · 边界限制：仅反映本评估窗口与当前样本切分，不构成对更长历史或其它市场的推断。
- **[c3]**（置信度：`high`）部分控制残差IC与完整控制残差IC均为负，完整控制残差t统计量未达显著正阈值；控制静态低换手与市值后未出现正向独立预测力。
  - 依据：`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：主项残差化检验 · 边界限制：残差检验依赖线性控制设定，未覆盖非线性风格暴露。
- **[c4]**（置信度：`high`）回测在零成本下超额为正，但在1x与2x交易成本下超额均为负，且换手水平较高；成本调整后策略不具经济可行性。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`main.implied_turnover` · 适用范围：主项回测边界内 · 边界限制：成本假设为固定倍数，未建模冲击成本随规模变化。

### 竞争解释与反证分析

- **[c5]**（置信度：`medium`）反证对照（60日窗口版本）的平均秩相关为负且NW t(10)显著为负，语义裁决为opposed，与主项方向一致；这支持“该信号方向与预期相反、并非被静态流动性风格吸收的伪Alpha”这一竞争性解释，而非“慢变流动性时序位置保留正向独立预测力”。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`main.mean_ic`、`main.nw_t10` · 适用范围：主项与反证对照的联合语义 · 边界限制：反证语义与历史7门禁参考严格分离，不能替代正向门禁判定。

### 研究局限与风险边界

- **[c6]**（置信度：`medium`）主项与静态低换手、波动率等风格存在可观测相关性，且日度秩自相关较高，说明信号慢变但风格暴露不可忽略；同时评估窗口有限、仅覆盖单一指数成分动态池。
  - 依据：`main.corr_low_turn60`、`main.corr_vol10`、`main.daily_rank_autocorr`、`main.coverage` · 适用范围：风格暴露与样本覆盖 · 边界限制：相关性为线性度量，未刻画条件风格暴露。

### 下一步可证伪检验建议

- **[c7]**（置信度：`low`）后续可在更长历史与不同指数池上检验该时序百分位信号的方向稳定性，并测试非线性风格中性化与成本敏感度，以区分方向反转与风格吸收两种解释。
  - 依据：`main.mean_ic`、`main.full_ic`、`bt.excess_1x` · 适用范围：后续研究设计 · 边界限制：属建议性检验，不改变当前裁决。
