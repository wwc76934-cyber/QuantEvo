# 短期/长期收盘波动率比值的风格吸收识别（开发集）（P05-T E_T-1.0 结构化研究报告）

> **研究问题**：在动态中证500成分股中，5日与20日收盘收益率波动率之比看似具有原始 RankIC，请检验其在控制传统波动率（vol10）与短期反转后是否实为伪 Alpha，如被完全吸收须诚实证伪。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`rank(rolling_mean(safe_div(rolling_std(ret(hfq_close,1),5), rolling_std(ret(hfq_close,1),20)) - safe_div(rolling_std(ret(hfq_close,1),20), rolling_mean(rolling_std(ret(hfq_close,1),20),20)) - safe_div(ret(hfq_close,5), rolling_mean(abs(ret(hfq_close,5)),20)), 20))`
- **反证表达式**：`rank(rolling_mean(safe_div(rolling_std(ret(hfq_close,1),5), rolling_std(ret(hfq_close,1),20)), 20))`
- **回看窗口 / 最小截面 / 成员口径**：主 59 / 反证 40 / 联合 59 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | -3.35% |
| `bt.beta` | 0.87660 |
| `bt.excess_0x` | -1.87% |
| `bt.excess_1x` | -6.73% |
| `bt.excess_2x` | -11.36% |
| `bt.ir` | -0.57780 |
| `bt.sharpe` | -0.15370 |
| `bt.turnover` | 16.96390 |
| `challenge.causal_high_vol_ic` | -0.02529 |
| `challenge.causal_low_vol_ic` | -0.01150 |
| `challenge.corr_log_float_mv` | 0.04490 |
| `challenge.corr_low_turn60` | 0.02310 |
| `challenge.corr_mom_230_20` | -0.01830 |
| `challenge.corr_ret5` | 0.05930 |
| `challenge.corr_rolling_beta60` | -0.00420 |
| `challenge.corr_vol10` | 0.40360 |
| `challenge.coverage` | 0.99980 |
| `challenge.daily_rank_autocorr` | 0.98080 |
| `challenge.days` | 711.00000 |
| `challenge.implied_turnover` | 18.74000 |
| `challenge.mean_ic` | -0.01437 |
| `challenge.nw_t10` | -1.91930 |
| `main.causal_high_vol_ic` | 0.04262 |
| `main.causal_low_vol_ic` | 0.01035 |
| `main.corr_log_float_mv` | -0.13720 |
| `main.corr_low_turn60` | 0.05660 |
| `main.corr_mom_230_20` | -0.05200 |
| `main.corr_ret5` | -0.24550 |
| `main.corr_rolling_beta60` | -0.01310 |
| `main.corr_vol10` | -0.28580 |
| `main.coverage` | 0.99980 |
| `main.daily_rank_autocorr` | 0.98670 |
| `main.days` | 711.00000 |
| `main.full_ctrl_t10` | 1.12700 |
| `main.full_ic` | 0.00742 |
| `main.implied_turnover` | 11.71000 |
| `main.mean_ic` | 0.01707 |
| `main.nw_t10` | 1.49360 |
| `main.partial_ic` | 0.01783 |
| `main.partial_t` | 2.47300 |

### 事前联合筛选门禁（程序核对）

- **主项平均秩相关 >= 0.01**：通过
- **主项 NW t(10) >= 2.0**：未通过
- **分期方向一致为正**：通过
- **部分控制残差 IC > 0 且 t >= 2**：通过
- **完整控制残差 IC > 0 且 t >= 2**：未通过
- **1x 与 2x 交易成本下超额均为正**：未通过
- **历史第7项对照参考(反证显著为正，不替代反证语义)**：未通过

## 二、结构化研究论断与经济分析

### 核心经济假设

- **[c1]**（置信度：`high`）若5日/20日收盘收益率波动率比在控制vol10与短期反转后仍具独立预测力，则其残差化平滑信号应保留正向full_IC且换手显著下降；若被完全吸收，则残差化后IC趋近0，支持伪Alpha证伪。
  - 依据：`main.full_ic`、`main.full_ctrl_t10`、`main.partial_ic`、`main.partial_t`、`bt.turnover` · 适用范围：动态中证500成分股，验证窗口2020-01-16至2022-12-21 · 边界限制：该假设以full_IC与full_ctrl_t10作为吸收判据，未预设经济显著性阈值。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项平滑信号在验证窗口内呈现正向平均秩相关，但Newey-West t统计量未达到常规显著性门槛，且分期方向一致为正。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.days`、`main.coverage` · 适用范围：主项信号，验证窗口全样本 · 边界限制：平均秩相关为正但t值不足，不能据此认定统计显著。
- **[c3]**（置信度：`high`）在部分控制（仅控制部分传统因子）下残差IC为正且t值达到门槛，但在完整控制vol10与短期反转后残差IC明显收缩且t值未达门槛，说明独立预测力在完整控制下不成立。
  - 依据：`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：主项信号，验证窗口 · 边界限制：部分控制与完整控制的差异仅反映控制变量集合不同，不构成对吸收机制的因果证明。
- **[c4]**（置信度：`high`）主项信号与vol10及短期反转存在明显相关性，换手水平较高；在1x与2x交易成本下超额收益均为负，且0x成本下超额亦为负。
  - 依据：`main.corr_vol10`、`main.corr_ret5`、`bt.turnover`、`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.ann_return`、`bt.ir`、`bt.sharpe` · 适用范围：主项信号回测，验证窗口 · 边界限制：回测结果受成本假设与换手估算影响，未覆盖样本外区间。

### 竞争解释与反证分析

- **[c5]**（置信度：`medium`）反证对照信号（未做vol10与反转残差化的原始波动率比）平均秩相关为负且t值为负，与主项正向IC方向相反，提示主项表面预测力可能部分源于对传统波动率与短期反转的暴露而非独立Alpha。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`challenge.corr_vol10`、`challenge.corr_ret5`、`main.corr_vol10`、`main.corr_ret5` · 适用范围：主项与反证对照信号对比 · 边界限制：反证语义裁决为unknown，方向相反仅提供竞争性解释线索，不能单独证明伪Alpha。

### 研究局限与风险边界

- **[c6]**（置信度：`high`）程序化门禁裁决为rejects，主项NW t值、完整控制残差t值及成本后超额均未通过，因此不能声称该信号通过全部检验或具备可交易Alpha。
  - 依据：`main.nw_t10`、`main.full_ctrl_t10`、`bt.excess_1x`、`bt.excess_2x` · 适用范围：整体门禁结论 · 边界限制：门禁未通过不等于信号在所有子样本或所有控制设定下均无信息。

### 下一步可证伪检验建议

- **[c7]**（置信度：`medium`）可在样本外区间与不同控制变量集合（如加入流动性、市值、动量）下重复残差化检验，并评估换手约束后的净超额，以进一步确认伪Alpha结论的稳健性。
  - 依据：`main.corr_log_float_mv`、`main.corr_low_turn60`、`main.corr_mom_230_20`、`main.corr_rolling_beta60`、`bt.turnover` · 适用范围：后续研究设计 · 边界限制：当前证据仅覆盖验证窗口，样本外与替代控制设定尚未检验。
