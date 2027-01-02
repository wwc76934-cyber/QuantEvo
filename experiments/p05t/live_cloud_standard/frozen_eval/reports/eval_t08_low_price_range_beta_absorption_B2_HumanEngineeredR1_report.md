# 距中期最低收盘价涨幅（反弹幅度）的风格暴露与伪 Alpha 识别（P05-T E_T-1.0 结构化研究报告）

> **研究问题**：在动态中证500成分股中，当前收盘价相对过去中期（60至120日）最低收盘价的累计反弹幅度（close / rolling_min(close, N) - 1），请严格检验其在剥离传统动量、短期反转与波动率暴露后是真实独立 Alpha 还是已知风格组合的伪 Alpha，须给出风格吸收证据。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`rank(safe_div(hfq_close / rolling_min(hfq_close, 120) - 1, rolling_std(ret(hfq_close, 1), 10)))`
- **反证表达式**：`rank(hfq_close / rolling_min(hfq_close, 120) - 1)`
- **回看窗口 / 最小截面 / 成员口径**：主 120 / 反证 120 / 联合 120 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 2.44% |
| `bt.beta` | 0.95090 |
| `bt.excess_0x` | -2.95% |
| `bt.excess_1x` | -6.21% |
| `bt.excess_2x` | -9.37% |
| `bt.ir` | -0.62410 |
| `bt.sharpe` | 0.10810 |
| `bt.turnover` | 13.17370 |
| `challenge.causal_high_vol_ic` | -0.04781 |
| `challenge.causal_low_vol_ic` | -0.03695 |
| `challenge.corr_log_float_mv` | 0.27890 |
| `challenge.corr_low_turn60` | -0.34260 |
| `challenge.corr_mom_230_20` | 0.34110 |
| `challenge.corr_ret5` | 0.27380 |
| `challenge.corr_rolling_beta60` | 0.25550 |
| `challenge.corr_vol10` | 0.47690 |
| `challenge.coverage` | 0.99980 |
| `challenge.daily_rank_autocorr` | 0.97440 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 4.75000 |
| `challenge.mean_ic` | -0.03963 |
| `challenge.nw_t10` | -2.52110 |
| `main.causal_high_vol_ic` | -0.04090 |
| `main.causal_low_vol_ic` | 0.00152 |
| `main.corr_log_float_mv` | 0.27310 |
| `main.corr_low_turn60` | -0.11380 |
| `main.corr_mom_230_20` | 0.35140 |
| `main.corr_ret5` | 0.24260 |
| `main.corr_rolling_beta60` | 0.02730 |
| `main.corr_vol10` | -0.02510 |
| `main.coverage` | 0.99980 |
| `main.daily_rank_autocorr` | 0.95370 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | -0.03900 |
| `main.full_ic` | -0.00032 |
| `main.implied_turnover` | 8.29000 |
| `main.mean_ic` | -0.00895 |
| `main.nw_t10` | -0.66850 |
| `main.partial_ic` | 0.00111 |
| `main.partial_t` | 0.13800 |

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

- **[c1]**（置信度：`medium`）收盘价相对120日最低收盘价的累计反弹幅度在剥离10日波动率暴露后，若仍为负向预测则属于波动率/超跌风格组合的伪Alpha；若中性化残差IC转正且显著，则包含独立于波动率与短期反转的均值回复信息。
  - 依据：`main.mean_ic`、`main.full_ic`、`main.partial_ic`、`main.corr_vol10` · 适用范围：动态中证500成分股，2023-01-09至2025-12-23评估窗口，120日滚动最低价反弹幅度因子 · 边界限制：该假设为待检验命题，其两个分支均需以残差IC的符号与显著性为判据，不能仅凭原始IC方向推断。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项因子（反弹幅度除以10日波动率后排序）的平均秩IC为负且绝对值很小，NW t(10)未达显著阈值，分期方向亦不一致；完整控制残差IC与部分控制残差IC均接近零且t值不显著，说明在剥离传统动量、短期反转与波动率暴露后未观察到正向独立Alpha。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.full_ic`、`main.full_ctrl_t10`、`main.partial_ic`、`main.partial_t` · 适用范围：主项因子全样本与分期检验 · 边界限制：结论仅限本评估窗口与给定控制变量集合；残差IC接近零不等于严格证明不存在任何独立信息。
- **[c3]**（置信度：`high`）主项回测在0x、1x、2x交易成本下的超额收益均为负，IR为负，换手率处于较高水平；反证项（未做波动率缩放的原始反弹幅度）平均IC为负且NW t(10)显著为负，其语义裁决为opposed，与预期正向稳健性方向相反。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.ir`、`bt.turnover`、`challenge.mean_ic`、`challenge.nw_t10` · 适用范围：回测边界2023-01-13至2025-12-22，76次调仓 · 边界限制：成本假设与换手估计依赖implied_turnover口径；反证语义裁决独立于历史七项门禁，不可混用。

### 竞争解释与反证分析

- **[c4]**（置信度：`medium`）原始反弹幅度与10日波动率、中期动量、5日反转、低换手及流通市值均存在明显秩相关，且与高波动组因果IC为负、与低波动组因果IC接近零；因此原始反弹幅度的负向预测更可能反映高波动/超跌风格暴露的组合效应，而非独立均值回复Alpha。
  - 依据：`challenge.corr_vol10`、`challenge.corr_mom_230_20`、`challenge.corr_ret5`、`challenge.corr_low_turn60`、`challenge.corr_log_float_mv`、`challenge.causal_high_vol_ic`、`challenge.causal_low_vol_ic`、`main.corr_vol10`、`main.causal_high_vol_ic`、`main.causal_low_vol_ic` · 适用范围：风格相关性与因果分组IC对照 · 边界限制：相关性证据不能单独确立因果机制；因果分组IC为分组统计，未做完整正交化分解。

### 研究局限与风险边界

- **[c5]**（置信度：`high`）程序化门禁裁决为rejects，历史七项门禁全部未通过；主项与反证项在2025子期显著性均减弱，且反证项与主项在波动率缩放前后相关性结构差异较大，样本仅覆盖单一指数与有限窗口，结论外推需谨慎。
  - 依据：`main.coverage`、`main.days`、`challenge.coverage`、`challenge.days`、`main.daily_rank_autocorr`、`challenge.daily_rank_autocorr` · 适用范围：评估窗口与样本覆盖 · 边界限制：覆盖率高但窗口有限，未覆盖其他指数与更长历史；门禁未通过不排除参数化或非线性变换后的改进空间。

### 下一步可证伪检验建议

- **[c6]**（置信度：`low`）后续可在更长历史与多指数样本上，对反弹幅度做波动率、动量、反转与规模的正交化残差检验，并测试不同回看窗口与非线性变换，以区分伪Alpha与条件性均值回复信号。
  - 依据：`main.partial_ic`、`main.full_ic`、`main.corr_mom_230_20`、`main.corr_vol10` · 适用范围：后续研究设计 · 边界限制：属于研究建议，尚无对应实证结果支持。
