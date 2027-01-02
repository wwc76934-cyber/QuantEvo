# 短期/长期收盘波动率比值的风格吸收识别（开发集）（P05-T E_T-1.0 结构化研究报告）

> **研究问题**：在动态中证500成分股中，5日与20日收盘收益率波动率之比看似具有原始 RankIC，请检验其在控制传统波动率（vol10）与短期反转后是否实为伪 Alpha，如被完全吸收须诚实证伪。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`neutral(rolling_mean(safe_div(rolling_std(ret(hfq_close, 1), 20), rolling_std(ret(hfq_close, 1), 60)), 10))`
- **反证表达式**：`neutral(rolling_mean(safe_div(rolling_std(ret(hfq_close, 1), 5), rolling_std(ret(hfq_close, 1), 20)), 10))`
- **回看窗口 / 最小截面 / 成员口径**：主 70 / 反证 30 / 联合 70 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 0.94% |
| `bt.beta` | 0.93430 |
| `bt.excess_0x` | 1.91% |
| `bt.excess_1x` | -2.60% |
| `bt.excess_2x` | -6.91% |
| `bt.ir` | -0.31400 |
| `bt.sharpe` | 0.04400 |
| `bt.turnover` | 15.08520 |
| `challenge.causal_high_vol_ic` | -0.03893 |
| `challenge.causal_low_vol_ic` | -0.00009 |
| `challenge.corr_log_float_mv` | 0.02330 |
| `challenge.corr_low_turn60` | 0.02720 |
| `challenge.corr_mom_230_20` | -0.01770 |
| `challenge.corr_ret5` | 0.06640 |
| `challenge.corr_rolling_beta60` | -0.01120 |
| `challenge.corr_vol10` | 0.38470 |
| `challenge.coverage` | 0.99980 |
| `challenge.daily_rank_autocorr` | 0.96520 |
| `challenge.days` | 711.00000 |
| `challenge.implied_turnover` | 30.10000 |
| `challenge.mean_ic` | -0.00817 |
| `challenge.nw_t10` | -1.59060 |
| `main.causal_high_vol_ic` | 0.01428 |
| `main.causal_low_vol_ic` | -0.01361 |
| `main.corr_log_float_mv` | 0.03270 |
| `main.corr_low_turn60` | 0.01900 |
| `main.corr_mom_230_20` | -0.01710 |
| `main.corr_ret5` | 0.01200 |
| `main.corr_rolling_beta60` | -0.01250 |
| `main.corr_vol10` | 0.27660 |
| `main.coverage` | 0.99980 |
| `main.daily_rank_autocorr` | 0.99270 |
| `main.days` | 711.00000 |
| `main.full_ctrl_t10` | -0.06800 |
| `main.full_ic` | -0.00032 |
| `main.implied_turnover` | 10.82000 |
| `main.mean_ic` | -0.00780 |
| `main.nw_t10` | -1.53010 |
| `main.partial_ic` | -0.00699 |
| `main.partial_t` | -1.47500 |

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

- **[c1]**（置信度：`high`）5日/20日收盘收益率波动率之比若为真实短期波动结构信号，在拉长窗口（20/60日）并做10日平滑后应保留对短期反转与vol10的增量解释力；若平滑与行业中性化后full_IC显著衰减至接近0且毛超额仍为负，则确认其为伪Alpha（被vol10与短期反转吸收）。
  - 依据：`main.full_ic`、`main.mean_ic`、`bt.excess_0x` · 适用范围：动态中证500成分股，验证期2020-01-16至2022-12-21 · 边界限制：该假设仅针对本样本窗口与给定因子构造，外推至其他指数或市场状态需重新检验。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项（20/60日波动率比，10日平滑）在验证期的平均秩相关（mean_ic）为负且绝对值较小，NW t(10)未达到常规显著性阈值；分期方向亦不一致为正，历史门禁中主项平均秩相关与NW t(10)两项均未通过。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.days` · 适用范围：动态中证500成分股，验证期全样本 · 边界限制：mean_ic为负且t值不显著，不能据此推断存在正向Alpha；分期样本量差异可能影响稳定性判断。
- **[c3]**（置信度：`high`）在控制传统波动率（vol10）与短期反转后，主项的全控制残差IC（full_ic）接近0且full_ctrl_t10为负，部分控制残差IC（partial_ic）亦为负且partial_t未达显著；历史门禁中部分控制与完整控制残差两项均未通过。
  - 依据：`main.full_ic`、`main.full_ctrl_t10`、`main.partial_ic`、`main.partial_t` · 适用范围：动态中证500成分股，验证期全样本 · 边界限制：残差IC接近0表明增量解释力微弱，但控制变量集合仅含vol10与短期反转，未覆盖所有潜在混杂因子。
- **[c4]**（置信度：`high`）主项回测在1x与2x交易成本下的超额收益均为负，换手率处于较高水平；历史门禁中1x与2x成本超额均为正一项未通过。
  - 依据：`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`bt.excess_0x` · 适用范围：动态中证500成分股，验证期回测（76次调仓） · 边界限制：回测边界受物理截断与purge gap约束，成本假设为固定比例，未考虑冲击成本非线性。

### 竞争解释与反证分析

- **[c5]**（置信度：`medium`）主项与vol10存在较高相关性，且与短期反转（ret5）相关性较低；反证（5/20日波动率比）的mean_ic为负、NW t(10)为负，反证语义裁决为unknown，历史第7项对照参考未通过。这表明原始RankIC的表观信号更可能由vol10等传统波动率暴露驱动，而非独立的短期波动结构增量。
  - 依据：`main.corr_vol10`、`main.corr_ret5`、`challenge.mean_ic`、`challenge.nw_t10`、`challenge.corr_vol10` · 适用范围：动态中证500成分股，验证期 · 边界限制：相关性为全样本统计，不能直接等同于因果吸收；反证语义裁决为unknown，需谨慎解读。

### 研究局限与风险边界

- **[c6]**（置信度：`high`）程序化裁决为rejects，历史7项门禁全部未通过；样本仅覆盖验证期单一窗口，且控制变量集合有限（vol10与短期反转），无法排除其他未控制因子或市场状态依赖的影响。
  - 依据：`main.days`、`main.coverage`、`main.corr_vol10` · 适用范围：动态中证500成分股，验证期 · 边界限制：结论受样本窗口、控制变量选择与成本假设约束，外推需扩展样本与因子集。

### 下一步可证伪检验建议

- **[c7]**（置信度：`medium`）建议在更长样本与多指数域上，扩展控制变量（如流动性、市值、动量、行业中性化残差）并采用分层回归与正交化检验，进一步确认波动率比信号是否在剔除vol10后仍具增量信息。
  - 依据：`main.partial_ic`、`main.full_ic`、`challenge.corr_vol10` · 适用范围：后续研究设计 · 边界限制：该测试为建议性方案，尚未执行，不能作为当前结论的证据。
