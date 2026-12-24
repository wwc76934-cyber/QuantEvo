# 收盘价在当日高低区间的相对位置（CLV）中期偏移（P05-R E_R 结构化研究报告）

> **研究问题**：在动态中证500成分股中，个股收盘价在当日最高价与最低价区间内的相对位置（Close Location Value = (2*close - high - low)/(high - low) 的中期均值或变化），是否反映尾盘资金承接或出货压力并对未来五日收益具有独立预测价值？请设计方向或竞争反证并检验换手与成本。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`neutral(-0.5 * rolling_mean(safe_div(2 * hfq_close - hfq_high - hfq_low, hfq_high - hfq_low), 20) - 0.5 * rolling_mean(safe_div(2 * hfq_close - hfq_high - hfq_low, hfq_high - hfq_low), 60))`
- **反证表达式**：`rank(-rolling_mean(safe_div(2 * hfq_close - hfq_high - hfq_low, hfq_high - hfq_low), 20))`
- **回看窗口 / 最小截面 / 成员口径**：主 60 / 反证 20 / 联合 60 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 11.62% |
| `bt.beta` | 1.13570 |
| `bt.excess_0x` | 5.77% |
| `bt.excess_1x` | 2.19% |
| `bt.excess_2x` | -1.26% |
| `bt.ir` | 0.37360 |
| `bt.sharpe` | 0.45490 |
| `bt.turnover` | 13.26300 |
| `challenge.causal_high_vol_ic` | 0.01823 |
| `challenge.causal_low_vol_ic` | -0.01019 |
| `challenge.corr_log_float_mv` | -0.09500 |
| `challenge.corr_low_turn60` | -0.14470 |
| `challenge.corr_mom_230_20` | -0.01560 |
| `challenge.corr_ret5` | -0.27790 |
| `challenge.corr_rolling_beta60` | 0.19870 |
| `challenge.corr_vol10` | 0.05750 |
| `challenge.coverage` | 0.98050 |
| `challenge.daily_rank_autocorr` | 0.94990 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 11.43000 |
| `challenge.mean_ic` | -0.00317 |
| `challenge.nw_t10` | -0.27820 |
| `main.causal_high_vol_ic` | 0.01069 |
| `main.causal_low_vol_ic` | -0.01298 |
| `main.corr_log_float_mv` | -0.11650 |
| `main.corr_low_turn60` | -0.11830 |
| `main.corr_mom_230_20` | -0.08530 |
| `main.corr_ret5` | -0.20100 |
| `main.corr_rolling_beta60` | 0.18670 |
| `main.corr_vol10` | 0.05090 |
| `main.coverage` | 0.98050 |
| `main.daily_rank_autocorr` | 0.96720 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | -0.52800 |
| `main.full_ic` | -0.00340 |
| `main.implied_turnover` | 7.57000 |
| `main.mean_ic` | -0.00714 |
| `main.nw_t10` | -0.79200 |
| `main.partial_ic` | -0.00210 |
| `main.partial_t` | -0.33700 |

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

- **[c1]**（置信度：`medium`）收盘价在日内高低区间相对位置（CLV）的中期均值反映尾盘承接/出货压力，方向为负：高CLV后五日收益偏低；采用20日与60日双窗均值替代单窗，并施加行业中性化，可在保留信号强度的同时压降换手，且不应显著削弱完整控制残差IC。
  - 依据：`main.mean_ic`、`main.full_ic`、`main.implied_turnover` · 适用范围：动态中证500成分股，2023-01-09至2025-12-23评估窗口，20/60日双窗均值CLV行业中性化信号 · 边界限制：该假设在当前样本中未获统计支持，方向与显著性均未达门禁要求。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项平均秩相关为负且绝对值低于主项IC门限，NW t(10)为负且绝对值低于显著性门限，未通过主项IC与显著性门禁；分期看早期子期为负、近期子期转为正，方向不一致。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.days` · 适用范围：主项信号全样本及分期 · 边界限制：仅描述统计显著性，不构成因果推断。
- **[c3]**（置信度：`high`）部分控制残差IC与完整控制残差IC均为负且t值未达2，完整控制后残差IC仍为负，说明在控制规模、动量、波动、换手、Beta等因子后信号未呈现正向独立预测力。
  - 依据：`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：主项信号在部分控制与完整控制回归下的残差IC · 边界限制：残差IC为负不代表已识别具体竞争因子机制。
- **[c4]**（置信度：`high`）回测层面零成本超额为正，1x成本下超额收窄但仍为正，2x成本下超额转为负；换手负担较高，隐含换手与实现换手均处于较高水平，成本敏感性构成主要拖累。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`main.implied_turnover` · 适用范围：主项信号回测，76次再平衡 · 边界限制：超额为正仅存在于零成本与1x成本情景，2x成本下为负，不能声称成本后稳健。

### 竞争解释与反证分析

- **[c5]**（置信度：`medium`）反证语义为竞争检验且期望方向为正，但观测到的反证平均秩相关为负、NW t(10)为负且不显著，语义裁决为unknown；同时主项与短期收益、低换手等因子存在中等相关，信号可能部分承载短期反转或换手暴露而非独立的尾盘承接压力。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`main.corr_ret5`、`main.corr_low_turn60`、`challenge.corr_ret5`、`challenge.corr_low_turn60` · 适用范围：反证信号与主项因子相关性诊断 · 边界限制：相关性为负指向更高原始换手与更强短期反转暴露，但相关不等于因果，无法据此唯一归因。

### 研究局限与风险边界

- **[c6]**（置信度：`high`）程序化门禁裁决为rejects，历史七项门禁均未通过；主项与反证在2023-2024与2025分期方向相反，样本期稳定性不足，且覆盖度与日度秩自相关显示信号变化缓慢、换手负担偏高。
  - 依据：`main.coverage`、`main.daily_rank_autocorr`、`challenge.coverage`、`challenge.daily_rank_autocorr`、`main.days` · 适用范围：全样本门禁与稳定性诊断 · 边界限制：裁决为rejects，不可声称任一正向门禁通过。

### 下一步可证伪检验建议

- **[c7]**（置信度：`low`）后续可在更长样本与不同指数域上检验CLV双窗均值的方向稳定性，并构造剥离短期反转与换手暴露的正交化版本，检验残差IC是否转正及2x成本下超额能否维持。
  - 依据：`main.full_ic`、`main.corr_ret5`、`main.corr_low_turn60`、`bt.excess_2x` · 适用范围：后续研究设计 · 边界限制：属待检验设想，当前证据不支持其成立。
