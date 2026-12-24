# 修复正收益天数占比的错误公式实现（开发集）（P05-T E_T-1.0 结构化研究报告）

> **研究问题**：在动态中证500成分股中，历史实验误用 `rolling_sum(positive(ret(hfq_close, 1)), 20) / 20` 衡量正收益天数占比（实际计算的是截断涨幅均值而非 I(ret>0) 胜率）。请修复为严格的正收益天数占比指标，并检验其在控制风格与交易成本后的独立价值。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`neutral(rolling_mean(safe_div(rolling_sum(positive(sign(ret(hfq_close, 1))), 60), 60), 20))`
- **反证表达式**：`neutral(rolling_mean(safe_div(rolling_sum(where(ret(hfq_close, 1) > 0, 1, 0), 60), 60), 20))`
- **回看窗口 / 最小截面 / 成员口径**：主 80 / 反证 80 / 联合 80 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 6.37% |
| `bt.beta` | 1.00610 |
| `bt.excess_0x` | 4.81% |
| `bt.excess_1x` | 2.65% |
| `bt.excess_2x` | 0.52% |
| `bt.ir` | 0.38510 |
| `bt.sharpe` | 0.28250 |
| `bt.turnover` | 7.03130 |
| `challenge.causal_high_vol_ic` | -0.00961 |
| `challenge.causal_low_vol_ic` | -0.00995 |
| `challenge.corr_log_float_mv` | 0.18810 |
| `challenge.corr_low_turn60` | -0.12690 |
| `challenge.corr_mom_230_20` | 0.29170 |
| `challenge.corr_ret5` | 0.01140 |
| `challenge.corr_rolling_beta60` | 0.06770 |
| `challenge.corr_vol10` | 0.16870 |
| `challenge.coverage` | 0.99980 |
| `challenge.daily_rank_autocorr` | 0.99880 |
| `challenge.days` | 711.00000 |
| `challenge.implied_turnover` | 1.91000 |
| `challenge.mean_ic` | -0.00988 |
| `challenge.nw_t10` | -1.23760 |
| `main.causal_high_vol_ic` | -0.00961 |
| `main.causal_low_vol_ic` | -0.00995 |
| `main.corr_log_float_mv` | 0.18810 |
| `main.corr_low_turn60` | -0.12690 |
| `main.corr_mom_230_20` | 0.29170 |
| `main.corr_ret5` | 0.01140 |
| `main.corr_rolling_beta60` | 0.06770 |
| `main.corr_vol10` | 0.16870 |
| `main.coverage` | 0.99980 |
| `main.daily_rank_autocorr` | 0.99880 |
| `main.days` | 711.00000 |
| `main.full_ctrl_t10` | -0.13500 |
| `main.full_ic` | -0.00079 |
| `main.implied_turnover` | 1.91000 |
| `main.mean_ic` | -0.00988 |
| `main.nw_t10` | -1.23760 |
| `main.partial_ic` | -0.00624 |
| `main.partial_t` | -1.06000 |

### 事前联合筛选门禁（程序核对）

- **主项平均秩相关 >= 0.01**：未通过
- **主项 NW t(10) >= 2.0**：未通过
- **分期方向一致为正**：未通过
- **部分控制残差 IC > 0 且 t >= 2**：未通过
- **完整控制残差 IC > 0 且 t >= 2**：未通过
- **1x 与 2x 交易成本下超额均为正**：通过
- **历史第7项对照参考(反证显著为正，不替代反证语义)**：未通过

## 二、结构化研究论断与经济分析

### 核心经济假设

- **[c1]**（置信度：`medium`）严格正收益天数占比（I(ret>0) 胜率）在 60 日窗口经 20 日平滑后刻画中期上涨频率而非短期涨幅截断均值；若其具有独立价值，则行业中性化并控制风格后全控制残差 IC 应转正且换手显著低于历史误用版本。
  - 依据：`main.mean_ic`、`main.full_ic`、`main.full_ctrl_t10`、`bt.turnover` · 适用范围：动态中证500成分股，验证窗口 2020-01-16 至 2022-12-21，60日窗口/20日平滑，行业中性化 · 边界限制：该假设为待检验命题，当前程序化裁决为 rejects，不能视为已被支持。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）修复后的严格胜率指标主项平均秩相关为负且未达到显著性门槛，NW t(10) 亦为负；分期方向在 2020-2021 与 2022 两个子区间均为负，未呈现方向一致性。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.days` · 适用范围：验证窗口全样本及两个子区间 · 边界限制：仅反映本验证窗口与当前样本切分，不构成对更长历史或其它股票池的推断。
- **[c3]**（置信度：`high`）部分控制残差 IC 与全控制残差 IC 均为负且对应 t 值未达显著门槛，说明在控制风格与行业暴露后未观察到正的独立残差信息。
  - 依据：`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：验证窗口，行业中性化加风格控制后的残差检验 · 边界限制：残差 IC 为负不等于证明指标无信息，仅表明在本控制集与窗口下未检出正向独立贡献。
- **[c4]**（置信度：`high`）回测在 0x、1x、2x 交易成本下超额收益均为正，且换手水平明显低于历史误用版本所参照的 14x 量级；但超额随成本上升而收窄，2x 成本下已接近盈亏平衡。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`main.implied_turnover` · 适用范围：验证窗口回测，76 次调仓，purge gap 已遵守 · 边界限制：正超额与低换手不能替代 IC 显著性证据，且高成本下超额缓冲有限。

### 竞争解释与反证分析

- **[c5]**（置信度：`medium`）反证对照的观测平均 IC 与 NW t 均为负，语义裁决为 unknown，未提供支持性反证；同时主项与挑战项的相关结构显示指标与中期动量、波动及市值暴露存在较强关联，因此观测到的负 IC 可能部分源于风格暴露方向而非胜率频率本身的信息缺失。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`main.corr_mom_230_20`、`main.corr_vol10`、`main.corr_log_float_mv`、`main.corr_ret5` · 适用范围：验证窗口，反证语义与相关性诊断 · 边界限制：相关性为同期秩相关，不能单独确立因果或排除其他竞争解释。

### 研究局限与风险边界

- **[c6]**（置信度：`high`）程序化裁决为 rejects，历史七项门禁中仅成本项通过，主项 IC、显著性、分期一致性、部分与全控制残差均未通过；因此不能声称该指标已通过全部检验或具备独立价值。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.partial_t`、`main.full_ctrl_t10`、`bt.excess_1x`、`bt.excess_2x` · 适用范围：E_T-1.0 统一协议下的验证窗口裁决 · 边界限制：裁决基于单一验证窗口与既定控制集，结论外推需新样本与预注册检验。

### 下一步可证伪检验建议

- **[c7]**（置信度：`medium`）后续可在更长样本与滚动样本外窗口上，对严格胜率指标做预注册的分期检验，并引入与中期动量、波动、市值正交化的分层测试，以区分风格暴露与胜率频率的独立贡献。
  - 依据：`main.corr_mom_230_20`、`main.corr_vol10`、`main.corr_log_float_mv`、`main.daily_rank_autocorr` · 适用范围：后续研究设计建议 · 边界限制：属于研究建议，尚未执行，不构成对当前结论的修正。
