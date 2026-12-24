# 高低振幅波动与收盘对收盘波动率之比（日内噪声比）（P05-R E_R 结构化研究报告）

> **研究问题**：在动态中证500成分股中，个股基于最高价/最低价振幅衡量的日内波动幅度（log(high/low) 滚动均值）与传统收盘对收盘收益率标准差之比，是否刻画了日内无方向噪声摩擦并对未来五日收益具有独立于静态波动率的预测能力？请设计竞争反证并检验双周交易成本。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`rank(safe_div(rolling_mean(log(hfq_high) - log(hfq_low), 20), rolling_std(safe_div(hfq_close, hfq_open) - 1, 20)))`
- **反证表达式**：`rank(rolling_std(ret(hfq_close, 1), 20))`
- **回看窗口 / 最小截面 / 成员口径**：主 20 / 反证 21 / 联合 21 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 8.31% |
| `bt.beta` | 0.86010 |
| `bt.excess_0x` | 3.81% |
| `bt.excess_1x` | -0.84% |
| `bt.excess_2x` | -5.28% |
| `bt.ir` | -0.15330 |
| `bt.sharpe` | 0.42120 |
| `bt.turnover` | 17.66450 |
| `challenge.causal_high_vol_ic` | -0.01372 |
| `challenge.causal_low_vol_ic` | -0.07882 |
| `challenge.corr_log_float_mv` | 0.07220 |
| `challenge.corr_low_turn60` | -0.55700 |
| `challenge.corr_mom_230_20` | 0.09770 |
| `challenge.corr_ret5` | 0.00710 |
| `challenge.corr_rolling_beta60` | 0.52800 |
| `challenge.corr_vol10` | 0.85280 |
| `challenge.coverage` | 0.99990 |
| `challenge.daily_rank_autocorr` | 0.98100 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 5.19000 |
| `challenge.mean_ic` | -0.06275 |
| `challenge.nw_t10` | -3.61290 |
| `main.causal_high_vol_ic` | 0.01405 |
| `main.causal_low_vol_ic` | 0.02529 |
| `main.corr_log_float_mv` | 0.02340 |
| `main.corr_low_turn60` | 0.15900 |
| `main.corr_mom_230_20` | 0.06600 |
| `main.corr_ret5` | -0.03360 |
| `main.corr_rolling_beta60` | -0.23700 |
| `main.corr_vol10` | -0.38020 |
| `main.coverage` | 0.99990 |
| `main.daily_rank_autocorr` | 0.92950 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | 0.28700 |
| `main.full_ic` | 0.00102 |
| `main.implied_turnover` | 13.95000 |
| `main.mean_ic` | 0.02252 |
| `main.nw_t10` | 3.03230 |
| `main.partial_ic` | 0.01561 |
| `main.partial_t` | 4.46200 |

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

- **[c1]**（置信度：`medium`）个股日内振幅对数滚动均值与同日收盘对开盘日内收益波动之比，刻画单位方向性波动所承载的日内无方向噪声摩擦；该比值越高，未来5日收益越可能因噪声摩擦被过度定价而出现反转或低预期收益，且该信息独立于静态收盘波动率水平。
  - 依据：`main.mean_ic`、`main.partial_ic`、`main.full_ic` · 适用范围：动态中证500成分股，2023-01-09至2025-12-23评估窗口，20日滚动窗口 · 边界限制：该假设的机制解释尚未被直接识别，且完整控制残差证据不显著，独立于静态波动率的说法仅得到部分控制层面的支持。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项平均秩相关为正且Newey-West t(10)显著，分期方向一致为正；在部分控制下残差IC为正且t值显著，但在完整控制下残差IC接近零且t值不显著，程序化裁决为rejects。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：主项全样本与分期检验 · 边界限制：完整控制残差未通过显著性门槛，不能声称该信号在完整控制后仍具独立预测能力。
- **[c3]**（置信度：`high`）主项组合在零成本下超额为正，但在1x与2x交易成本下超额转为负值；换手负担较高，隐含换手显著高于对照项，且信息比率与夏普表现不支持成本后正超额。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`bt.ir`、`bt.sharpe`、`main.implied_turnover` · 适用范围：双周调仓回测，76次调仓 · 边界限制：成本后超额为负，策略在经济意义上不可行；换手估计依赖隐含换手口径。

### 竞争解释与反证分析

- **[c4]**（置信度：`medium`）对照项（静态收盘波动率）的平均秩相关为负且Newey-West t值显著，反证语义判定为aligned（预期负向竞争）；主项与对照项存在较强相关性，提示主项预测力可能部分与静态波动率水平重叠，而非完全独立的噪声摩擦度量。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`main.corr_vol10`、`challenge.corr_vol10` · 适用范围：竞争反证与相关性检验 · 边界限制：相关性为横截面秩相关，不能直接等同于因果替代；反证语义与旧七门参考严格分离。

### 研究局限与风险边界

- **[c5]**（置信度：`medium`）主项与低换手代理呈正相关，指向其更偏向低换手股票；与滚动贝塔、动量及短期收益的相关性较弱，但完整控制残差IC不显著且成本后超额为负，说明该信号在独立性与可交易性两方面均存在实质约束。
  - 依据：`main.corr_low_turn60`、`main.corr_rolling_beta60`、`main.corr_mom_230_20`、`main.corr_ret5`、`main.full_ic`、`bt.excess_1x` · 适用范围：横截面相关与门禁结果 · 边界限制：相关方向仅描述原始换手高低，不构成因果解释；样本为单一指数成分股与有限窗口。

### 下一步可证伪检验建议

- **[c6]**（置信度：`low`）后续应在完整控制框架下检验主项对静态波动率的增量信息，并采用换手惩罚或更长持有期设计评估成本后可行性，同时检验噪声摩擦机制的可识别代理变量。
  - 依据：`main.full_ic`、`main.full_ctrl_t10`、`bt.turnover`、`bt.excess_2x` · 适用范围：后续研究设计 · 边界限制：当前证据不足以支持机制识别，需独立样本外验证。
