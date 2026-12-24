# 高换手滞涨摩擦（单位绝对收益所消耗的换手率）（P05-R E_R 结构化研究报告）

> **研究问题**：在动态中证500成分股中，个股中期累计换手率与绝对价格变动幅度之比（衡量单位价格波动消耗了多少筹码换手，识别高换手滞涨派发 vs 低换手轻松推动），在控制静态换手率与波动率暴露后，是否对未来五日超额收益具有独立预测价值？请设计竞争反证并严格检验费后表现。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`neutral(-rolling_mean(safe_div(rolling_sum(turn, 60), emax(abs(ret(hfq_close, 60)), 0.02)), 20))`
- **反证表达式**：`neutral(-safe_div(rolling_sum(turn, 60), emax(abs(ret(hfq_close, 60)), 0.02)))`
- **回看窗口 / 最小截面 / 成员口径**：主 80 / 反证 61 / 联合 80 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 10.99% |
| `bt.beta` | 1.08860 |
| `bt.excess_0x` | 4.08% |
| `bt.excess_1x` | 1.61% |
| `bt.excess_2x` | -0.79% |
| `bt.ir` | 0.29000 |
| `bt.sharpe` | 0.44780 |
| `bt.turnover` | 9.21110 |
| `challenge.causal_high_vol_ic` | -0.00575 |
| `challenge.causal_low_vol_ic` | 0.00774 |
| `challenge.corr_log_float_mv` | 0.07350 |
| `challenge.corr_low_turn60` | 0.22470 |
| `challenge.corr_mom_230_20` | -0.00970 |
| `challenge.corr_ret5` | 0.01550 |
| `challenge.corr_rolling_beta60` | 0.01290 |
| `challenge.corr_vol10` | 0.05780 |
| `challenge.coverage` | 0.99150 |
| `challenge.daily_rank_autocorr` | 0.88420 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 11.55000 |
| `challenge.mean_ic` | 0.00441 |
| `challenge.nw_t10` | 0.90520 |
| `main.causal_high_vol_ic` | -0.00769 |
| `main.causal_low_vol_ic` | 0.01922 |
| `main.corr_log_float_mv` | 0.08530 |
| `main.corr_low_turn60` | 0.32230 |
| `main.corr_mom_230_20` | -0.01330 |
| `main.corr_ret5` | 0.01480 |
| `main.corr_rolling_beta60` | -0.02020 |
| `main.corr_vol10` | 0.03140 |
| `main.coverage` | 0.99150 |
| `main.daily_rank_autocorr` | 0.99580 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | 1.44300 |
| `main.full_ic` | 0.00684 |
| `main.implied_turnover` | 4.45000 |
| `main.mean_ic` | 0.01257 |
| `main.nw_t10` | 2.42130 |
| `main.partial_ic` | 0.01092 |
| `main.partial_t` | 2.50200 |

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

- **[c1]**（置信度：`medium`）在动态中证500成分股中，经行业中性化与更长平滑窗口处理的中期累计换手率与绝对价格变动幅度之比，在控制静态换手率与波动率暴露后，仍可能保留筹码消耗效率的独立信息：单位价格波动消耗换手越少（低换手轻松推动）的股票未来五日超额收益更高。
  - 依据：`main.mean_ic`、`main.partial_ic`、`main.full_ic` · 适用范围：动态中证500成分股，2023-01-09至2025-12-23评估窗口，主项平滑构造 · 边界限制：该假设的独立预测价值在完整控制残差与费后层面未获充分支持，需结合后续实证事实审慎解读。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项平均秩相关为正且NW t(10)超过2，部分控制残差IC为正且t超过2；但完整控制残差IC虽为正，其t(10)低于2，未达到显著性门槛。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：主项全样本评估窗口 · 边界限制：完整控制残差IC的显著性不足，不能据此断言存在独立于静态换手率与波动率的稳定预测价值。
- **[c3]**（置信度：`high`）主项在零成本下超额为正，1x成本下超额仍为正但明显收窄，2x成本下超额转为负；同时组合换手率处于较高水平，换手负担对费后表现构成实质拖累。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`main.implied_turnover` · 适用范围：主项回测窗口，含1x与2x交易成本情景 · 边界限制：2x成本下超额为负，且高换手率意味着费后超额对成本假设高度敏感。
- **[c4]**（置信度：`high`）主项与低换手率因子的相关性为正，指向主项更偏向低原始换手股票；主项与波动率、流通市值等暴露的相关性较弱，但并非为零。
  - 依据：`main.corr_low_turn60`、`main.corr_vol10`、`main.corr_log_float_mv`、`main.corr_rolling_beta60`、`main.corr_mom_230_20`、`main.corr_ret5` · 适用范围：主项全样本暴露相关性 · 边界限制：相关性为正仅说明主项与低换手方向一致，不能等同于独立信息；静态换手率暴露可能吸收部分预测力。

### 竞争解释与反证分析

- **[c5]**（置信度：`medium`）主项预测力可能部分源于静态低换手率或波动率暴露的残余，而非筹码消耗效率的独立信息；反证构造（未平滑版本）的平均秩相关为正但NW t(10)低于2，反证语义判定为unknown，未能提供稳健性支持。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`challenge.corr_low_turn60`、`challenge.corr_vol10`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：反证构造与主项完整控制残差对比 · 边界限制：反证语义为unknown而非明确否定，竞争解释尚未被完全排除，需更长样本或更严格正交化检验。

### 研究局限与风险边界

- **[c6]**（置信度：`high`）程序化门禁裁决为rejects：完整控制残差IC未达显著性门槛、1x与2x成本下超额未同时为正，且历史第7项对照参考未通过；因此不能声称全部检验通过。
  - 依据：`main.full_ctrl_t10`、`bt.excess_1x`、`bt.excess_2x`、`challenge.nw_t10` · 适用范围：程序化门禁裁决与历史七项检验 · 边界限制：裁决为rejects，结论应限定为存在初步信号但未通过严格门禁，费后与独立预测价值均未获确认。

### 下一步可证伪检验建议

- **[c7]**（置信度：`medium`）后续可测试更长平滑窗口或行业中性化变体能否降低换手率并改善2x成本下超额，同时在完整控制残差上重新检验显著性，并考察2025年子期信号衰减是否持续。
  - 依据：`main.daily_rank_autocorr`、`main.implied_turnover`、`main.full_ctrl_t10`、`bt.excess_2x` · 适用范围：主项构造变体与子期稳健性 · 边界限制：子期样本较短，2025年信号衰减可能受样本量限制，需谨慎外推。
