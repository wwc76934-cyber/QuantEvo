# 当前收盘价距离中期阶段高点的相对接近度（高点锚定）（P05-R E_R 结构化研究报告）

> **研究问题**：在动态中证500成分股中，个股当前收盘价与其过去中期（如 60 至 120 个交易日）最高收盘价的比值（投资者高点锚定效应代理），在剥离传统动量与短期反转风格后，是否仍对未来五日超额收益具有独立预测能力？请设计距低点接近度等反证并评估双周交易成本。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`neutral(safe_div(hfq_close, rolling_min(hfq_close, 60)) - 1 - ret(hfq_close, 60) - ret(hfq_close, 5))`
- **反证表达式**：`neutral(safe_div(hfq_close, rolling_max(hfq_close, 120)) - 1 - ret(hfq_close, 120) - ret(hfq_close, 5))`
- **回看窗口 / 最小截面 / 成员口径**：主 61 / 反证 121 / 联合 121 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | -3.38% |
| `bt.beta` | 1.14850 |
| `bt.excess_0x` | -8.37% |
| `bt.excess_1x` | -11.54% |
| `bt.excess_2x` | -14.60% |
| `bt.ir` | -1.12910 |
| `bt.sharpe` | -0.12850 |
| `bt.turnover` | 13.55740 |
| `challenge.causal_high_vol_ic` | 0.03131 |
| `challenge.causal_low_vol_ic` | 0.00617 |
| `challenge.corr_log_float_mv` | -0.27360 |
| `challenge.corr_low_turn60` | 0.14270 |
| `challenge.corr_mom_230_20` | -0.36930 |
| `challenge.corr_ret5` | -0.22810 |
| `challenge.corr_rolling_beta60` | 0.01150 |
| `challenge.corr_vol10` | -0.19470 |
| `challenge.coverage` | 0.99980 |
| `challenge.daily_rank_autocorr` | 0.96060 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 5.80000 |
| `challenge.mean_ic` | 0.01237 |
| `challenge.nw_t10` | 1.36540 |
| `main.causal_high_vol_ic` | 0.02037 |
| `main.causal_low_vol_ic` | -0.02135 |
| `main.corr_log_float_mv` | -0.17610 |
| `main.corr_low_turn60` | -0.12050 |
| `main.corr_mom_230_20` | -0.18730 |
| `main.corr_ret5` | -0.35440 |
| `main.corr_rolling_beta60` | 0.19420 |
| `main.corr_vol10` | 0.09800 |
| `main.coverage` | 0.99980 |
| `main.daily_rank_autocorr` | 0.90500 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | -1.05200 |
| `main.full_ic` | -0.00751 |
| `main.implied_turnover` | 11.88000 |
| `main.mean_ic` | -0.01105 |
| `main.nw_t10` | -1.00420 |
| `main.partial_ic` | -0.00416 |
| `main.partial_t` | -0.54000 |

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

- **[c1]**（置信度：`medium`）若投资者高点锚定效应真实存在，则价格接近过去60日最低收盘价（距低点接近度低）的股票应因锚定低估而获得更高未来五日超额收益；该效应在剥离60日中期动量与5日短期反转后仍应独立存在，且与120日高点锚定版本方向一致。
  - 依据：`main.mean_ic`、`main.full_ic`、`challenge.mean_ic` · 适用范围：动态中证500成分股，2023-01-09至2025-12-23评估窗口，五日持有期 · 边界限制：该假设为待检验命题，其方向性预测与主项及反证项的实际符号需分别对照；假设本身不构成证据。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项（距低点接近度代理）平均秩相关为负且绝对值未达传统门槛，NW t(10) 为负且不显著；分期方向不一致（2023-2024为负、2025转正），部分控制残差IC与完整控制残差IC均为负且t统计量不显著，说明在剥离中期动量与短期反转后未观察到正向独立预测能力。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：主项全样本与分期，动态中证500成分股 · 边界限制：分期符号翻转提示效应不稳定；残差IC为负且不显著，不能据此断言存在反向可交易信号。
- **[c3]**（置信度：`high`）回测层面主项在0x、1x、2x交易成本下超额收益均为负，年化收益与夏普比率亦为负，换手率与隐含换手均处于较高水平，双周调仓的成本负担进一步侵蚀本已为负的超额。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.ann_return`、`bt.sharpe`、`bt.turnover`、`main.implied_turnover` · 适用范围：主项双周调仓回测，76次调仓，2023-01至2025-12 · 边界限制：成本档位为程序设定的0x/1x/2x情景，未覆盖冲击成本与容量约束；换手高企与信号日频自相关偏低相关。

### 竞争解释与反证分析

- **[c4]**（置信度：`medium`）反证项（120日高点锚定版本）平均秩相关为正但NW t(10)未达显著，其语义裁决为unknown而非显著正向；主项与反证项方向相反且两者均未通过显著性门槛，因此不能把主项结果归因于锚定效应，更可能是风格暴露与噪声共同作用，或高点与低点锚定代理捕捉了不同方向的风险溢价。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`main.mean_ic`、`main.nw_t10`、`main.corr_mom_230_20`、`main.corr_ret5` · 适用范围：主项与反证项对照，全样本 · 边界限制：反证语义裁决为unknown，不能作为强反证或强支持；两版本构造差异（60日低点vs120日高点）本身可能引入不同风格暴露。

### 研究局限与风险边界

- **[c5]**（置信度：`high`）主项与短期反转、中期动量及规模因子存在明显秩相关，且日频秩自相关偏低、隐含换手高，表明信号在剥离传统风格后剩余信息有限；同时历史七项门禁全部未通过、程序裁决为rejects，故不能声称任何门禁通过或效应成立。
  - 依据：`main.corr_ret5`、`main.corr_mom_230_20`、`main.corr_log_float_mv`、`main.daily_rank_autocorr`、`main.implied_turnover`、`main.corr_low_turn60` · 适用范围：主项全样本诊断 · 边界限制：相关性为秩相关，不能直接等同于线性暴露；低换手相关为负指向更高原始换手，需结合换手口径解读。

### 下一步可证伪检验建议

- **[c6]**（置信度：`low`）后续可在更严格的中性化框架下分别检验低点锚定与高点锚定代理的增量信息，并引入行业与波动率分层、不同持有期（如10日、20日）以及容量约束下的换手惩罚回测，以区分锚定机制与风格暴露。
  - 依据：`main.causal_high_vol_ic`、`main.causal_low_vol_ic`、`challenge.causal_high_vol_ic`、`challenge.causal_low_vol_ic`、`main.corr_vol10`、`main.corr_rolling_beta60` · 适用范围：研究设计建议，非当前证据结论 · 边界限制：仅为待检验方向，未提供实证支持；波动率分层IC差异本身也可能反映风险溢价而非锚定。
