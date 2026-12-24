# 短期/长期收盘波动率比值的风格吸收识别（开发集）（P05-T E_T-1.0 结构化研究报告）

> **研究问题**：在动态中证500成分股中，5日与20日收盘收益率波动率之比看似具有原始 RankIC，请检验其在控制传统波动率（vol10）与短期反转后是否实为伪 Alpha，如被完全吸收须诚实证伪。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`neutral(rolling_mean(safe_div(rolling_std(ret(hfq_close, 1), 5), rolling_std(ret(hfq_close, 1), 20)), 20))`
- **反证表达式**：`neutral(rolling_mean(safe_div(rolling_std(ret(hfq_close, 1), 10), rolling_std(ret(hfq_close, 1), 40)), 20))`
- **回看窗口 / 最小截面 / 成员口径**：主 40 / 反证 60 / 联合 60 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 0.64% |
| `bt.beta` | 0.95690 |
| `bt.excess_0x` | 3.00% |
| `bt.excess_1x` | -2.89% |
| `bt.excess_2x` | -8.45% |
| `bt.ir` | -0.37070 |
| `bt.sharpe` | 0.02950 |
| `bt.turnover` | 19.62550 |
| `challenge.causal_high_vol_ic` | 0.00221 |
| `challenge.causal_low_vol_ic` | -0.01152 |
| `challenge.corr_log_float_mv` | 0.03280 |
| `challenge.corr_low_turn60` | 0.02760 |
| `challenge.corr_mom_230_20` | -0.02010 |
| `challenge.corr_ret5` | 0.01360 |
| `challenge.corr_rolling_beta60` | -0.01650 |
| `challenge.corr_vol10` | 0.28560 |
| `challenge.coverage` | 0.99980 |
| `challenge.daily_rank_autocorr` | 0.99170 |
| `challenge.days` | 711.00000 |
| `challenge.implied_turnover` | 12.67000 |
| `challenge.mean_ic` | -0.00866 |
| `challenge.nw_t10` | -1.79420 |
| `main.causal_high_vol_ic` | -0.01794 |
| `main.causal_low_vol_ic` | -0.00639 |
| `main.corr_log_float_mv` | 0.03460 |
| `main.corr_low_turn60` | 0.03050 |
| `main.corr_mom_230_20` | -0.02260 |
| `main.corr_ret5` | 0.05120 |
| `main.corr_rolling_beta60` | -0.01490 |
| `main.corr_vol10` | 0.33960 |
| `main.coverage` | 0.99980 |
| `main.daily_rank_autocorr` | 0.97980 |
| `main.days` | 711.00000 |
| `main.full_ctrl_t10` | 1.13300 |
| `main.full_ic` | 0.00412 |
| `main.implied_turnover` | 19.01000 |
| `main.mean_ic` | -0.00879 |
| `main.nw_t10` | -1.99440 |
| `main.partial_ic` | -0.00744 |
| `main.partial_t` | -1.82200 |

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

- **[c1]**（置信度：`medium`）5日与20日收盘收益率波动率比在动态中证500成分股上的原始 RankIC 可能只是短期波动率水平（vol10）与短期反转的代理；若该假设成立，则20日平滑并行业中性化后，全控制残差 IC 应显著衰减至接近0且毛超额无法转正。
  - 依据：`main.mean_ic`、`main.full_ic`、`main.corr_vol10`、`main.corr_ret5` · 适用范围：动态中证500成分股，验证窗口2020-01-16至2022-12-21 · 边界限制：该假设以主项与挑战项表达式及控制变量集合为条件，未覆盖其他未纳入控制变量的风格暴露。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项（5/20日收盘收益率波动率比，20日平滑并行业中性化）的原始平均秩相关为负且未达到正向显著性门槛，NW t(10) 亦为负；分期看两个子区间方向均为负，2020-2021子区间负向更强，2022子区间接近零。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.days`、`main.coverage` · 适用范围：动态中证500成分股，验证窗口2020-01-16至2022-12-21 · 边界限制：原始 IC 为负且不显著，因此“看似具有原始 RankIC”的正向前提在本样本中未获支持；结论仅限该样本与表达式定义。
- **[c3]**（置信度：`high`）主项与 vol10 的截面相关性明显高于与其他风格因子（如短期反转、动量、低换手、市值、滚动贝塔）的相关性，表明该比值与短期波动率水平高度共线。
  - 依据：`main.corr_vol10`、`main.corr_ret5`、`main.corr_mom_230_20`、`main.corr_low_turn60`、`main.corr_log_float_mv`、`main.corr_rolling_beta60` · 适用范围：动态中证500成分股，验证窗口 · 边界限制：截面相关仅反映线性共线程度，不能单独确定因果吸收关系。
- **[c4]**（置信度：`high`）在控制传统波动率与短期反转后，主项部分控制残差 IC 为负且未达正向显著门槛；完整控制残差 IC 虽为正但 t 值未达显著门槛，残差方向与原始负向 IC 不一致，说明控制后信号未呈现稳定正向增量。
  - 依据：`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：动态中证500成分股，验证窗口 · 边界限制：残差 IC 符号翻转可能源于控制变量共线性与样本噪声，不能据此断言存在独立正向成分。
- **[c5]**（置信度：`high`）主项组合在0x成本下毛超额为正，但在1x与2x交易成本下超额均为负，且换手水平较高，信息比率与夏普为负；程序化门禁裁决为 rejects，历史七项门禁均未通过。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`bt.ir`、`bt.sharpe`、`bt.ann_return`、`bt.beta` · 适用范围：动态中证500成分股，验证窗口，76次调仓 · 边界限制：成本假设与调仓频率设定影响超额符号；毛超额为正但不足以覆盖交易成本。

### 竞争解释与反证分析

- **[c6]**（置信度：`medium`）反证项（10/40日波动率比，20日平滑并行业中性化）作为负向对照，其平均秩相关与 NW t 值均为负且未显著，语义裁决为 unknown；这提示主项与挑战项共享的波动率结构可能主导两者表现，而非某一特定窗口比值携带独立 Alpha。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`challenge.corr_vol10`、`challenge.corr_ret5`、`challenge.causal_high_vol_ic`、`challenge.causal_low_vol_ic` · 适用范围：动态中证500成分股，验证窗口 · 边界限制：反证语义裁决为 unknown，不能将其解读为对主项假设的确定性证伪或确认；反证项与主项窗口长度不同。

### 研究局限与风险边界

- **[c7]**（置信度：`medium`）本检验仅覆盖单一验证窗口与动态中证500成分股样本，控制变量集合限于 vol10、短期反转等传统因子，且未纳入交易成本以外的冲击成本与容量约束；残差 IC 的符号翻转与低显著性使结论对样本期与因子定义敏感。
  - 依据：`main.days`、`main.coverage`、`main.full_ic`、`main.partial_ic`、`bt.turnover` · 适用范围：动态中证500成分股，验证窗口2020-01-16至2022-12-21 · 边界限制：样本期较短且仅一个市场板块，外推到其他指数或更长周期需谨慎。

### 下一步可证伪检验建议

- **[c8]**（置信度：`low`）建议在扩展样本期与其他宽基指数上，采用更严格的因子正交化与分行业、分市值分层检验，并引入交易成本敏感性分析，以确认波动率比是否存在未被 vol10 与短期反转吸收的独立成分。
  - 依据：`main.full_ic`、`main.full_ctrl_t10`、`bt.excess_1x`、`bt.excess_2x`、`challenge.mean_ic` · 适用范围：后续研究设计建议 · 边界限制：该测试为前瞻性建议，当前证据不足以支持其预期结果。
