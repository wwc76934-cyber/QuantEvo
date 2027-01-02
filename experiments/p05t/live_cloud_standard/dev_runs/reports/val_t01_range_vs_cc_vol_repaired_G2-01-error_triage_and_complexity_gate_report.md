# 高低振幅与收盘对收盘波动率之比（修正口径验证）（P05-T E_T-1.0 结构化研究报告）

> **研究问题**：在动态中证500成分股中，个股基于最高价/最低价振幅衡量的日内波动幅度（log(high/low) 滚动均值）与传统收盘对收盘收益率标准差之比，在控制静态波动率后是否具备独立预测价值？
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`neutral(safe_div(rolling_mean(log(hfq_high) - log(hfq_low), 60), rolling_std(ret(hfq_close, 1), 60)))`
- **反证表达式**：`neutral(safe_div(rolling_mean(log(hfq_high) - log(hfq_low), 20), rolling_std(ret(hfq_close, 1), 20)))`
- **回看窗口 / 最小截面 / 成员口径**：主 61 / 反证 21 / 联合 61 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 1.35% |
| `bt.beta` | 0.87060 |
| `bt.excess_0x` | 0.67% |
| `bt.excess_1x` | -2.20% |
| `bt.excess_2x` | -4.99% |
| `bt.ir` | -0.30470 |
| `bt.sharpe` | 0.06790 |
| `bt.turnover` | 9.72260 |
| `challenge.causal_high_vol_ic` | 0.00509 |
| `challenge.causal_low_vol_ic` | 0.01246 |
| `challenge.corr_log_float_mv` | 0.03050 |
| `challenge.corr_low_turn60` | 0.11530 |
| `challenge.corr_mom_230_20` | 0.06200 |
| `challenge.corr_ret5` | -0.03210 |
| `challenge.corr_rolling_beta60` | -0.15190 |
| `challenge.corr_vol10` | -0.32250 |
| `challenge.coverage` | 0.99980 |
| `challenge.daily_rank_autocorr` | 0.93030 |
| `challenge.days` | 711.00000 |
| `challenge.implied_turnover` | 14.06000 |
| `challenge.mean_ic` | 0.01092 |
| `challenge.nw_t10` | 2.53000 |
| `main.causal_high_vol_ic` | 0.00935 |
| `main.causal_low_vol_ic` | 0.01663 |
| `main.corr_log_float_mv` | 0.08440 |
| `main.corr_low_turn60` | 0.19890 |
| `main.corr_mom_230_20` | 0.12070 |
| `main.corr_ret5` | -0.01110 |
| `main.corr_rolling_beta60` | -0.22340 |
| `main.corr_vol10` | -0.17190 |
| `main.coverage` | 0.99980 |
| `main.daily_rank_autocorr` | 0.97840 |
| `main.days` | 711.00000 |
| `main.full_ctrl_t10` | 0.68300 |
| `main.full_ic` | 0.00358 |
| `main.implied_turnover` | 4.90000 |
| `main.mean_ic` | 0.01512 |
| `main.nw_t10` | 2.68290 |
| `main.partial_ic` | 0.01275 |
| `main.partial_t` | 2.35400 |

### 事前联合筛选门禁（程序核对）

- **主项平均秩相关 >= 0.01**：通过
- **主项 NW t(10) >= 2.0**：通过
- **分期方向一致为正**：通过
- **部分控制残差 IC > 0 且 t >= 2**：通过
- **完整控制残差 IC > 0 且 t >= 2**：未通过
- **1x 与 2x 交易成本下超额均为正**：未通过
- **历史第7项对照参考(反证显著为正，不替代反证语义)**：通过

## 二、结构化研究论断与经济分析

### 核心经济假设

- **[c1]**（置信度：`high`）日内振幅（log(high/low)）60 日滚动均值与收盘对收盘 60 日波动率之比，在行业中性化后若与未来 5 日收益正相关且在全控制残差中仍保持显著，则说明该比值包含独立于静态波动率的信息；若 full_IC 接近 0，则该比值只是静态波动率的单调代理，应被证伪。
  - 依据：`main.mean_ic`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：动态中证500成分股，验证窗口 2020-01-16 至 2022-12-21，60 日滚动窗口 · 边界限制：假设的可证伪性依赖全控制残差检验与成本后超额，二者均未通过，故该假设在当前证据下被证伪。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项（60 日窗口）行业中性化后的平均秩相关为正且 NW t(10) 达到门槛，分期方向一致为正；但在加入完整控制变量后，残差 IC 虽为正，其 t 值未达到门槛。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.full_ic`、`main.full_ctrl_t10`、`main.partial_ic`、`main.partial_t` · 适用范围：主项 60 日窗口，验证窗口内 711 个交易日，覆盖度接近满覆盖 · 边界限制：仅反映秩相关统计，不构成因果推断；完整控制残差检验未通过，说明独立信息量有限。
- **[c3]**（置信度：`high`）回测层面，主项在零成本下超额为正，但在 1x 与 2x 交易成本下超额均为负，且换手率处于较高水平，IR 与 Sharpe 均为负或接近零。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`bt.ir`、`bt.sharpe`、`bt.ann_return`、`bt.beta` · 适用范围：主项 60 日窗口，76 次调仓，验证窗口内回测 · 边界限制：成本后超额为负，表明该信号在可交易层面不具备经济价值；回测边界受物理截断约束。

### 竞争解释与反证分析

- **[c4]**（置信度：`medium`）反证项（20 日窗口）的平均秩相关与 NW t(10) 亦为正且显著，方向与主项一致而非预期的负向；结合主项与静态波动率等控制变量的相关性，该比值更可能主要是静态波动率与短期波动的单调代理，而非独立的日内价格发现效率溢价。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`main.corr_vol10`、`challenge.corr_vol10`、`main.corr_low_turn60`、`challenge.corr_low_turn60`、`main.corr_rolling_beta60`、`challenge.corr_rolling_beta60` · 适用范围：主项与反证项对比，验证窗口内 · 边界限制：反证语义裁决为 unknown，不能据此断言唯一机制；相关性为负向且量级有限，代理解释仍需更严格的控制检验。

### 研究局限与风险边界

- **[c5]**（置信度：`high`）程序化门禁裁决为 rejects：完整控制残差检验与 1x/2x 成本后超额检验均未通过，因此不能声称该比值具备独立预测价值或全部检验通过；此外 2022 子期主项与反证项的 NW t(10) 均明显走弱。
  - 依据：`main.full_ctrl_t10`、`bt.excess_1x`、`bt.excess_2x`、`main.nw_t10`、`challenge.nw_t10` · 适用范围：验证窗口整体及 2022 子期 · 边界限制：子期样本较短，统计功效有限；结论受样本区间与成本假设约束。

### 下一步可证伪检验建议

- **[c6]**（置信度：`medium`）后续可在更长样本与不同波动率控制设定下，检验该比值在剔除静态波动率后的增量信息，并评估降低换手后的成本后表现，以区分独立信息与静态波动率代理两种解释。
  - 依据：`main.full_ic`、`main.full_ctrl_t10`、`bt.turnover`、`main.implied_turnover`、`challenge.implied_turnover` · 适用范围：未来扩展验证 · 边界限制：需避免在验证窗口内重复调参，且应保持因果前缀约束。
