# 筹码换手摩擦比值的换手率与费后衰减检验（P05-T E_T-1.0 结构化研究报告）

> **研究问题**：在动态中证500成分股中，中期累计换手率与绝对价格变动幅度之比在不同平滑窗口下的换手率与费后净超额变化如何？请明确量化 0x→1x 成本拖累并检验是否可覆盖交易成本。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`neutral(safe_div(rolling_sum(turn, 60), rolling_sum(abs(ret(hfq_close, 1)), 60)))`
- **反证表达式**：`neutral(safe_div(rolling_sum(turn, 20), rolling_sum(abs(ret(hfq_close, 1)), 20)))`
- **回看窗口 / 最小截面 / 成员口径**：主 61 / 反证 21 / 联合 61 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | -8.26% |
| `bt.beta` | 1.10110 |
| `bt.excess_0x` | -10.49% |
| `bt.excess_1x` | -11.47% |
| `bt.excess_2x` | -12.44% |
| `bt.ir` | -1.33780 |
| `bt.sharpe` | -0.33510 |
| `bt.turnover` | 3.73860 |
| `challenge.causal_high_vol_ic` | -0.01809 |
| `challenge.causal_low_vol_ic` | -0.02808 |
| `challenge.corr_log_float_mv` | -0.23830 |
| `challenge.corr_low_turn60` | -0.68160 |
| `challenge.corr_mom_230_20` | 0.01860 |
| `challenge.corr_ret5` | -0.02110 |
| `challenge.corr_rolling_beta60` | 0.19960 |
| `challenge.corr_vol10` | 0.13020 |
| `challenge.coverage` | 0.98310 |
| `challenge.daily_rank_autocorr` | 0.99440 |
| `challenge.days` | 711.00000 |
| `challenge.implied_turnover` | 1.65000 |
| `challenge.mean_ic` | -0.02600 |
| `challenge.nw_t10` | -4.43710 |
| `main.causal_high_vol_ic` | -0.01639 |
| `main.causal_low_vol_ic` | -0.02690 |
| `main.corr_log_float_mv` | -0.25050 |
| `main.corr_low_turn60` | -0.72320 |
| `main.corr_mom_230_20` | 0.02350 |
| `main.corr_ret5` | -0.02190 |
| `main.corr_rolling_beta60` | 0.22020 |
| `main.corr_vol10` | 0.14650 |
| `main.coverage` | 0.98310 |
| `main.daily_rank_autocorr` | 0.99900 |
| `main.days` | 711.00000 |
| `main.full_ctrl_t10` | -0.10600 |
| `main.full_ic` | -0.00047 |
| `main.implied_turnover` | 0.37000 |
| `main.mean_ic` | -0.02471 |
| `main.nw_t10` | -4.18370 |
| `main.partial_ic` | -0.02427 |
| `main.partial_t` | -4.72200 |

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

- **[c1]**（置信度：`medium`）中期（60日）累计换手率与同期累计绝对价格变动幅度之比，经行业中性化后，若取值越高代表未来5日收益越低（负向），则反转方向取负号后应能获得正向残差IC并覆盖1x交易成本。
  - 依据：`main.mean_ic`、`main.full_ic`、`bt.excess_1x` · 适用范围：动态中证500成分股，验证窗口2020-01-16至2022-12-21 · 边界限制：该假设的方向性前提（比值与未来收益负相关）在本样本中未获支持，需重新审视符号约定与机制。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项（60日平滑窗口）的平均秩相关为负且NW t(10)显著为负，分期（2020-2021与2022）方向一致为负；按假设取负号后的反转方向并未产生正向IC。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.days` · 适用范围：主项60日窗口，全样本验证期 · 边界限制：仅反映秩相关方向，不构成对机制的唯一解释；反证语义判定为opposed。
- **[c3]**（置信度：`high`）在部分控制与完整控制下，主项残差IC均为负且完整控制残差t统计量不显著，说明剥离低换手等风格暴露后信号未转为正向。
  - 依据：`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：主项60日窗口，部分/完整控制残差检验 · 边界限制：残差IC接近零且t不显著，无法区分是信号被风格吸收还是本身无预测力。
- **[c4]**（置信度：`high`）回测中0x、1x、2x成本下的费后超额均为负，且换手率较高；0x到1x的成本拖累使超额进一步下降，1x与2x下均未覆盖交易成本。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`bt.ann_return`、`bt.ir` · 适用范围：主项策略回测，76次调仓，验证期 · 边界限制：超额为负主要源于信号方向与假设相反，成本拖累是在负超额基础上的叠加，不能单独归因于成本。

### 竞争解释与反证分析

- **[c5]**（置信度：`medium`）反证语义判定为opposed：观测到的平均IC与NW t均为负，与假设期望的正向方向相反；同时主项与低换手60日因子的相关性很强，提示该比值可能主要承载低换手/规模风格暴露而非独立的筹码堆积反转信号。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.corr_low_turn60`、`main.corr_log_float_mv`、`challenge.corr_low_turn60` · 适用范围：主项与20日挑战项，风格相关性诊断 · 边界限制：相关性为全样本静态诊断，不能直接证明因果吸收；需增量回归进一步验证。

### 研究局限与风险边界

- **[c6]**（置信度：`high`）程序化门禁裁决为rejects，历史7项门禁均未通过；主项与挑战项（20日窗口）方向一致为负，说明结论不依赖于平滑窗口选择，但也意味着原假设的符号设定需要修正。
  - 依据：`main.mean_ic`、`challenge.mean_ic`、`main.nw_t10`、`challenge.nw_t10` · 适用范围：主项60日与挑战项20日窗口对比 · 边界限制：仅覆盖两个平滑窗口，未穷举其他窗口；样本期为单一验证区间。

### 下一步可证伪检验建议

- **[c7]**（置信度：`medium`）后续应检验将符号反转（取正号而非负号）后的残差IC与费后超额，并在更宽平滑窗口网格及样本外区间复核其是否稳定覆盖1x成本。
  - 依据：`main.mean_ic`、`main.full_ic`、`bt.excess_1x`、`challenge.mean_ic` · 适用范围：后续研究方向 · 边界限制：属于待验证设想，当前证据不支持其有效性。
