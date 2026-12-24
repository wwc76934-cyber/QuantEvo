# Amihud 单位成交额价格冲击的相对变化趋势（P05-R E_R 结构化研究报告）

> **研究问题**：在动态中证500成分股中，个股单位成交金额引发的价格波动幅度（|日收益率|/成交金额，Amihud 非流动性代理）相对自身中长期水平的变化趋势，是否对未来五日超额收益具有独立预测能力？请明确控制规模、换手率与波动率风格，设计有辨别力的反证，并评估真实交易成本下的可实施性。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`rank(safe_div(rolling_mean(safe_div(abs(hfq_close / hfq_open - 1), amount), 20), rolling_mean(safe_div(abs(hfq_close / hfq_open - 1), amount), 60)) - 1)`
- **反证表达式**：`rank(safe_div(rolling_mean(amount, 20), rolling_mean(amount, 60)) - 1)`
- **回看窗口 / 最小截面 / 成员口径**：主 60 / 反证 60 / 联合 60 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 5.98% |
| `bt.beta` | 0.96440 |
| `bt.excess_0x` | 0.89% |
| `bt.excess_1x` | -2.97% |
| `bt.excess_2x` | -6.68% |
| `bt.ir` | -0.32410 |
| `bt.sharpe` | 0.26710 |
| `bt.turnover` | 14.98920 |
| `challenge.causal_high_vol_ic` | -0.06045 |
| `challenge.causal_low_vol_ic` | -0.02245 |
| `challenge.corr_log_float_mv` | 0.07260 |
| `challenge.corr_low_turn60` | 0.04430 |
| `challenge.corr_mom_230_20` | -0.00980 |
| `challenge.corr_ret5` | 0.06250 |
| `challenge.corr_rolling_beta60` | -0.03490 |
| `challenge.corr_vol10` | 0.27660 |
| `challenge.coverage` | 0.99340 |
| `challenge.daily_rank_autocorr` | 0.99010 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 8.69000 |
| `challenge.mean_ic` | -0.03183 |
| `challenge.nw_t10` | -2.75110 |
| `main.causal_high_vol_ic` | 0.03206 |
| `main.causal_low_vol_ic` | 0.01156 |
| `main.corr_log_float_mv` | -0.07130 |
| `main.corr_low_turn60` | 0.02530 |
| `main.corr_mom_230_20` | -0.05060 |
| `main.corr_ret5` | -0.01800 |
| `main.corr_rolling_beta60` | 0.00450 |
| `main.corr_vol10` | -0.02930 |
| `main.coverage` | 0.99340 |
| `main.daily_rank_autocorr` | 0.97000 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | 1.52300 |
| `main.full_ic` | 0.00724 |
| `main.implied_turnover` | 10.06000 |
| `main.mean_ic` | 0.01662 |
| `main.nw_t10` | 1.71990 |
| `main.partial_ic` | 0.00803 |
| `main.partial_t` | 1.63700 |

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

- **[c1]**（置信度：`medium`）Amihud非流动性代理（|日内收益|/成交金额）相对自身60日水平的上升，反映单位成交金额引发的价格冲击加剧、流动性恶化，未来5日应伴随更高的流动性溢价补偿；该预测能力需在控制规模、换手率与波动率风格后仍独立存在。
  - 依据：`main.mean_ic`、`main.full_ic`、`main.partial_ic` · 适用范围：动态中证500成分股，样本外2023-01-09至2025-12-23 · 边界限制：该假设的独立预测能力尚未通过完整控制残差显著性检验，仅作为待验证机制假设。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项平均秩相关为正，但NW t(10)未达到常规显著性门槛；分期方向一致为正但2025年显著性更弱。部分控制残差IC与完整控制残差IC均为正，但对应t值均未达到显著性门槛，说明在控制规模、换手率与波动率风格后，独立预测能力在统计上不稳健。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：主项因子全样本与分期统计 · 边界限制：主项IC为正但未达显著性门槛，不能据此断言存在稳健独立预测能力。
- **[c3]**（置信度：`high`）回测层面，零成本超额为正，但在1x与2x交易成本下超额均转为负值，且换手负担较高（隐含换手与回测换手均处于较高水平），表明真实交易成本下该策略不具备可实施的正超额收益。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`main.implied_turnover`、`bt.ir`、`bt.sharpe` · 适用范围：回测边界内76次调仓、2023-01-16至2025-12-22执行 · 边界限制：成本假设为1x/2x线性外推，未考虑冲击成本的时变结构；但方向性结论明确。

### 竞争解释与反证分析

- **[c4]**（置信度：`medium`）纯成交金额变化反证（20日/60日成交金额比）的观测平均IC为负且NW t(10)显著为负，与竞争检验预期的正方向相反（semantic_verdict=opposed）。这说明纯成交金额萎缩并不能解释主项的正向IC，主项信号并非单纯由成交金额变化驱动；但该反证方向与预期相反也提示成交金额维度存在反向信息，需谨慎解读。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`challenge.corr_vol10`、`challenge.corr_low_turn60` · 适用范围：反证因子全样本竞争检验 · 边界限制：反证语义为opposed，仅表明纯成交金额变化不是主项正IC的竞争解释，不构成主项机制成立的证明。

### 研究局限与风险边界

- **[c5]**（置信度：`high`）主项与反证因子的日度秩自相关均处于高位，隐含换手较高；同时主项与波动率、规模、换手率等风格存在一定相关性，且完整控制后残差IC显著性不足，因此独立性与可实施性均受限。
  - 依据：`main.daily_rank_autocorr`、`challenge.daily_rank_autocorr`、`main.corr_vol10`、`main.corr_log_float_mv`、`main.corr_low_turn60`、`main.implied_turnover` · 适用范围：因子结构与风格暴露诊断 · 边界限制：相关性为线性秩相关，未刻画非线性风格暴露；换手估计基于秩自相关近似。

### 下一步可证伪检验建议

- **[c6]**（置信度：`low`）后续可在更严格的中性化框架下检验主项残差IC的稳健性，并引入非线性风格控制与分市场状态（高/低波动区间）的条件检验，以判断主项信号是否在特定流动性环境下才具备独立预测力。
  - 依据：`main.causal_high_vol_ic`、`main.causal_low_vol_ic`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：后续研究设计建议 · 边界限制：当前样本外窗口内主项未通过显著性门槛，后续检验需扩展样本与市场状态划分。
