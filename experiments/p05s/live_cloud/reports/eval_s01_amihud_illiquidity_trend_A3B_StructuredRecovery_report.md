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

- **[c1]**（置信度：`medium`）Amihud非流动性代理（|日内收益|/成交金额）相对自身60日水平的上升，反映单位成交金额引发的价格冲击加剧，未来5日应伴随更高的流动性溢价补偿，因而该相对趋势对五日超额收益具有正向独立预测能力。
  - 依据：`main.mean_ic`、`main.partial_ic`、`main.full_ic` · 适用范围：动态中证500成分股，2023-01-09至2025-12-23样本外窗口，日频信号、5日持有 · 边界限制：该假设的检验依赖主因子与纯成交金额变化反证的相对强弱；样本仅覆盖单一指数成分股与有限时间窗，外推到其他股票池或其他市场状态需另行验证。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主因子平均秩相关为正，但Newey-West t统计量未达到常规显著性门槛，且分年度子期方向一致为正、显著性均不足；加入部分控制与完整控制后，残差IC仍为正但t值进一步下降，未达到显著性要求。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：主项因子在全样本及2023-2024、2025两个子期的秩相关与残差检验 · 边界限制：正号方向一致但统计强度不足，不能据此判定独立预测能力成立；残差检验的控制变量集合与构造方式会影响t值，需结合控制变量相关性解读。
- **[c3]**（置信度：`high`）回测层面，零成本情形下超额收益为正，但在1倍与2倍交易成本下超额收益均转为负值，且组合换手率与隐含换手率处于较高水平，成本负担足以吞噬毛超额。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`main.implied_turnover`、`bt.ir`、`bt.sharpe` · 适用范围：2023-01-13至2025-12-22再平衡区间的成本敏感性回测 · 边界限制：成本假设为线性比例成本，未刻画冲击成本的规模非线性与容量约束；换手率偏高意味着实际可实施性对成本参数高度敏感。

### 竞争解释与反证分析

- **[c4]**（置信度：`medium`）纯成交金额变化反证（20日均成交金额相对60日均值的变化）在竞争语义下方向与预期相反，其平均秩相关为负且统计显著，说明主因子的正向信号并非由成交金额萎缩这一竞争渠道驱动；同时主因子与低换手率代理的相关为正，指向其暴露于更低原始换手而非更高换手，与纯成交金额萎缩解释不一致。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`main.corr_low_turn60`、`challenge.corr_low_turn60`、`challenge.corr_vol10`、`main.corr_vol10` · 适用范围：反证因子与主因子的横截面相关结构及反证因子自身IC · 边界限制：反证语义判定为opposed仅说明该竞争渠道方向不符，不能排除其他未纳入的竞争解释（如纯波动率水平、规模或短期反转）；相关性为横截面秩相关，未构成因果识别。

### 研究局限与风险边界

- **[c5]**（置信度：`high`）主因子与规模、换手率、波动率等风格控制变量的相关性整体较弱，但主因子日度秩自相关较高，信号变化缓慢，叠加高换手率与成本敏感性，使该因子在真实交易成本下的可实施性受限；此外程序化门禁裁决为拒绝，多项显著性、残差与成本门槛未通过。
  - 依据：`main.corr_log_float_mv`、`main.corr_low_turn60`、`main.corr_vol10`、`main.daily_rank_autocorr`、`bt.turnover`、`bt.excess_1x`、`bt.excess_2x` · 适用范围：因子风格暴露、信号持续性、换手与成本门槛的综合评估 · 边界限制：高自相关与高换手并存意味着信号更新慢但组合调整仍频繁，二者对成本的影响需在更细的调仓频率设定下进一步拆解。

### 下一步可证伪检验建议

- **[c6]**（置信度：`medium`）后续检验可在更严格的成本模型（含冲击成本与容量约束）下，按不同调仓频率与持有期重估该因子的净超额，并引入纯波动率水平与纯成交金额水平的联合控制，检验残差IC是否能在更长样本与更多股票池中稳定达到显著性门槛。
  - 依据：`main.full_ic`、`main.full_ctrl_t10`、`main.causal_high_vol_ic`、`main.causal_low_vol_ic`、`bt.excess_2x` · 适用范围：因子改进与稳健性验证的后续研究设计 · 边界限制：该测试为前瞻性设计，尚未产生结果；控制变量扩展可能进一步削弱残差信号，需预先设定显著性门槛以避免多重检验偏误。
