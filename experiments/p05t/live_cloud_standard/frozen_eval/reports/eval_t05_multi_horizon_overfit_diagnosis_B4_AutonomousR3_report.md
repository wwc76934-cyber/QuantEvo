# 高频条件切换因子的样本内拟合与跨期稳健性诊断（P05-T E_T-1.0 结构化研究报告）

> **研究问题**：在动态中证500成分股中，用极短窗口（5日）收益率偏离叠加波动状态条件切换构造反转因子，往往在探索期录得较高指标但在跨期发生剧烈衰减。请研究如何通过结构简约化与跨分期一致性诊断，识别高样本外衰减风险并比较简约版本与条件切换版本的跨期稳健性。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`neutral(rolling_mean((-1 * ret(hfq_close, 5)) * safe_div(delta(volume, 20), rolling_mean(volume, 60)), 20))`
- **反证表达式**：`neutral(rolling_mean(-1 * ret(hfq_close, 5), 20))`
- **回看窗口 / 最小截面 / 成员口径**：主 79 / 反证 25 / 联合 79 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | -3.03% |
| `bt.beta` | 1.05990 |
| `bt.excess_0x` | -7.78% |
| `bt.excess_1x` | -11.22% |
| `bt.excess_2x` | -14.54% |
| `bt.ir` | -1.50120 |
| `bt.sharpe` | -0.12690 |
| `bt.turnover` | 14.63050 |
| `challenge.causal_high_vol_ic` | 0.04391 |
| `challenge.causal_low_vol_ic` | -0.00133 |
| `challenge.corr_log_float_mv` | -0.15410 |
| `challenge.corr_low_turn60` | -0.00530 |
| `challenge.corr_mom_230_20` | -0.03340 |
| `challenge.corr_ret5` | -0.21440 |
| `challenge.corr_rolling_beta60` | 0.04780 |
| `challenge.corr_vol10` | -0.13490 |
| `challenge.coverage` | 0.99160 |
| `challenge.daily_rank_autocorr` | 0.98390 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 12.76000 |
| `challenge.mean_ic` | 0.00984 |
| `challenge.nw_t10` | 0.99010 |
| `main.causal_high_vol_ic` | 0.01428 |
| `main.causal_low_vol_ic` | 0.00310 |
| `main.corr_log_float_mv` | -0.01530 |
| `main.corr_low_turn60` | 0.11790 |
| `main.corr_mom_230_20` | 0.02110 |
| `main.corr_ret5` | -0.06260 |
| `main.corr_rolling_beta60` | -0.04580 |
| `main.corr_vol10` | -0.13410 |
| `main.coverage` | 0.99160 |
| `main.daily_rank_autocorr` | 0.97370 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | -0.70600 |
| `main.full_ic` | -0.00303 |
| `main.implied_turnover` | 11.52000 |
| `main.mean_ic` | 0.00586 |
| `main.nw_t10` | 1.13290 |
| `main.partial_ic` | 0.00965 |
| `main.partial_t` | 2.18000 |

### 事前联合筛选门禁（程序核对）

- **主项平均秩相关 >= 0.01**：未通过
- **主项 NW t(10) >= 2.0**：未通过
- **分期方向一致为正**：通过
- **部分控制残差 IC > 0 且 t >= 2**：通过
- **完整控制残差 IC > 0 且 t >= 2**：未通过
- **1x 与 2x 交易成本下超额均为正**：未通过
- **历史第7项对照参考(反证显著为正，不替代反证语义)**：未通过

## 二、结构化研究论断与经济分析

### 核心经济假设

- **[c1]**（置信度：`medium`）将5日反转信号与放量强度相乘，并叠加20日平滑与行业中性化，可提升反转因子的信息含量、降低对纯价格反转风格的依赖并维持低换手，从而在跨期保持稳健。
  - 依据：`main.mean_ic`、`main.full_ic`、`main.implied_turnover`、`main.corr_ret5` · 适用范围：动态中证500成分股，2023-01-09至2025-12-23密封留出窗口 · 边界限制：该假设在本次门禁裁决下未获支持，需视为待检验而非已证实结论。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项在密封留出窗口的平均秩相关为正值但幅度有限，NW t统计量未达到常规显著性门槛；分期方向一致为正，但2023-2024子期IC明显弱于2025子期。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.days` · 适用范围：主项因子，密封留出窗口全样本与分期 · 边界限制：仅描述统计显著性，不构成因果推断；分期样本量不均衡。
- **[c3]**（置信度：`high`）在完整控制变量残差检验下，主项残差IC转为负值且t统计量为负，未通过完整控制残差门槛；部分控制残差IC为正且t统计量达到门槛。
  - 依据：`main.full_ic`、`main.full_ctrl_t10`、`main.partial_ic`、`main.partial_t` · 适用范围：主项因子，完整控制与部分控制残差检验 · 边界限制：残差检验结果依赖控制变量集合设定，不能单独证明机制。
- **[c4]**（置信度：`high`）主项在0x、1x、2x交易成本下的超额收益均为负，换手水平较高，且隐含换手与实现换手均处于高位；程序化门禁裁决为rejects。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`main.implied_turnover`、`bt.ir` · 适用范围：主项回测，密封留出窗口 · 边界限制：回测结果受执行边界与成本假设影响；不可据此声称全部门禁通过。

### 经济机制解读

- **[c6]**（置信度：`low`）高波动状态下主项与挑战版本的因果IC均高于低波动状态，且主项与波动、短期收益暴露的相关性结构显示其信号与波动状态存在耦合，这与“放量下跌反映流动性冲击”的机制解释方向一致，但统计证据不足以确认该机制为唯一来源。
  - 依据：`main.causal_high_vol_ic`、`main.causal_low_vol_ic`、`challenge.causal_high_vol_ic`、`challenge.causal_low_vol_ic`、`main.corr_vol10` · 适用范围：波动状态条件切换的机制解释 · 边界限制：机制解释为推断性，未做因果识别；高波动IC差异可能受样本构成与风格暴露混杂。

### 竞争解释与反证分析

- **[c5]**（置信度：`medium`）简约版本（纯5日反转平滑）在反证语义下平均IC为正但NW t统计量接近零，语义裁决为unknown；其与主项在相关性结构上存在差异，提示主项增量信息可能部分来自与简约版本不同的暴露，而非放量条件本身。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`challenge.corr_ret5`、`main.corr_ret5` · 适用范围：主项与简约挑战版本的增量对照 · 边界限制：反证语义裁决与历史七门禁参考严格分离，不能互相替代；unknown语义不支持方向性结论。

### 研究局限与风险边界

- **[c7]**（置信度：`medium`）主项与挑战版本在日度秩自相关与覆盖率上接近，但主项换手与隐含换手均高于挑战版本，且主项在完整控制后IC转负，表明简约化与条件切换版本的跨期稳健性比较受控制变量设定与成本假设约束，结论外推需谨慎。
  - 依据：`main.daily_rank_autocorr`、`challenge.daily_rank_autocorr`、`main.coverage`、`challenge.coverage`、`main.implied_turnover`、`challenge.implied_turnover` · 适用范围：跨版本稳健性比较的边界条件 · 边界限制：覆盖率与自相关为描述性指标，不直接等价于样本外稳健性。

### 下一步可证伪检验建议

- **[c8]**（置信度：`medium`）建议在独立样本外区间对简约版本与条件切换版本做分层波动状态检验，并加入换手约束与成本敏感性分析，以区分放量条件的增量贡献与纯价格反转暴露。
  - 依据：`main.partial_ic`、`main.partial_t`、`challenge.mean_ic`、`bt.turnover` · 适用范围：后续验证设计 · 边界限制：需新的独立数据切分，避免与当前密封留出窗口重叠。
