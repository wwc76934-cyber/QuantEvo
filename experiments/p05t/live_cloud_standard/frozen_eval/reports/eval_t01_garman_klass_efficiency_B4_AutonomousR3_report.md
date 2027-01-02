# K线实体绝对涨跌幅占当日总振幅之比（日内趋势纯度）（P05-T E_T-1.0 结构化研究报告）

> **研究问题**：在动态中证500成分股中，个股中期日内收盘开盘实体绝对变动 |close-open| 与当日最高最低总振幅 (high-low) 之比（衡量价格运行是有序单边趋势还是上下影线剧烈震荡），在控制传统波动率与短期反转后，是否对未来五日超额收益具有独立预测能力？请设计竞争反证并评估双周真实交易成本。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`neutral(rolling_mean(safe_div(abs(hfq_close - hfq_open), hfq_high - hfq_low), 60))`
- **反证表达式**：`neutral(rolling_mean(safe_div(abs(hfq_close - hfq_open), hfq_high - hfq_low), 20))`
- **回看窗口 / 最小截面 / 成员口径**：主 60 / 反证 20 / 联合 60 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 5.73% |
| `bt.beta` | 1.06120 |
| `bt.excess_0x` | -0.72% |
| `bt.excess_1x` | -3.21% |
| `bt.excess_2x` | -5.63% |
| `bt.ir` | -0.41730 |
| `bt.sharpe` | 0.24250 |
| `bt.turnover` | 9.75220 |
| `challenge.causal_high_vol_ic` | 0.00659 |
| `challenge.causal_low_vol_ic` | -0.00966 |
| `challenge.corr_log_float_mv` | -0.08080 |
| `challenge.corr_low_turn60` | -0.09620 |
| `challenge.corr_mom_230_20` | -0.10920 |
| `challenge.corr_ret5` | -0.01280 |
| `challenge.corr_rolling_beta60` | 0.13940 |
| `challenge.corr_vol10` | 0.19820 |
| `challenge.coverage` | 0.98050 |
| `challenge.daily_rank_autocorr` | 0.94400 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 12.11000 |
| `challenge.mean_ic` | -0.00565 |
| `challenge.nw_t10` | -1.02560 |
| `main.causal_high_vol_ic` | 0.00808 |
| `main.causal_low_vol_ic` | -0.01562 |
| `main.corr_log_float_mv` | -0.12640 |
| `main.corr_low_turn60` | -0.15610 |
| `main.corr_mom_230_20` | -0.17990 |
| `main.corr_ret5` | -0.01440 |
| `main.corr_rolling_beta60` | 0.23720 |
| `main.corr_vol10` | 0.14200 |
| `main.coverage` | 0.98050 |
| `main.daily_rank_autocorr` | 0.98350 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | 0.28100 |
| `main.full_ic` | 0.00134 |
| `main.implied_turnover` | 3.67000 |
| `main.mean_ic` | -0.00977 |
| `main.nw_t10` | -1.29750 |
| `main.partial_ic` | -0.00078 |
| `main.partial_t` | -0.18000 |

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

- **[c1]**（置信度：`low`）个股中期（约60日）日内实体占振幅比例越高，代表价格运行更偏有序单边趋势而非上下影线震荡；该趋势有序性在控制传统波动率与短期反转后，对未来5日超额收益具有独立正向预测力，且延长平滑窗口与行业中性化可降低日度抖动与换手，使毛超额在双周真实交易成本下仍具留存。
  - 依据：`main.mean_ic`、`main.full_ic`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover` · 适用范围：动态中证500成分股，2023-01-09至2025-12-23评估窗口，60日平滑主项与20日挑战项 · 边界限制：该假设为研究起点，需由程序化门禁与反证结果检验；当前程序化裁决为rejects，假设未被证据支持。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项（60日平滑实体占振幅比例）平均秩相关为负且NW t(10)为负，未达到正向预测的门禁阈值；分期看2023-2024与2025两段方向不一致，2025段接近零。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.days` · 适用范围：主项全样本与分期子样本 · 边界限制：仅反映样本内秩相关统计，不构成因果结论；分期方向不一致削弱稳定性。
- **[c3]**（置信度：`high`）在部分控制与完整控制（波动率、短期反转等）后，主项残差IC与对应t值均未达到正向显著门槛，完整控制残差t值虽为正但幅度有限，说明控制后独立预测力证据不足。
  - 依据：`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：主项部分控制与完整控制残差检验 · 边界限制：残差检验依赖控制变量集合与中性化设定；结果不支持“独立正向预测力”的强表述。
- **[c4]**（置信度：`high`）回测层面，主项在0x、1x、2x交易成本下的超额收益均为负，且换手水平较高；延长平滑窗口后隐含换手低于挑战项，但成本后超额仍未转正。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`main.implied_turnover`、`challenge.implied_turnover` · 适用范围：双周调仓真实交易成本回测，76次调仓 · 边界限制：回测结果受执行边界与成本假设影响；负超额与高换手共同构成对“成本后留存”假设的反证。

### 竞争解释与反证分析

- **[c5]**（置信度：`medium`）挑战项（20日平滑）平均秩相关与NW t(10)均为负且不显著，反证语义裁决为unknown；同时主项与波动率、滚动beta、低换手、动量等传统因子存在相关，提示观测到的弱信号可能主要反映既有风险/风格暴露而非独立的趋势有序性机制。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`main.corr_vol10`、`main.corr_rolling_beta60`、`main.corr_low_turn60`、`main.corr_mom_230_20` · 适用范围：挑战项反证与主项因子相关性诊断 · 边界限制：相关性诊断不能单独确立替代机制；反证语义为unknown，不能据此断言唯一解释。

### 研究局限与风险边界

- **[c6]**（置信度：`high`）程序化门禁裁决为rejects，历史七项门禁均未通过；因此不能声称主项或挑战项在控制后具备独立正向预测力，也不能声称双周真实成本下超额留存。
  - 依据：`main.mean_ic`、`main.full_ic`、`bt.excess_1x`、`bt.excess_2x`、`challenge.mean_ic` · 适用范围：E_T-1.0统一协议程序化裁决 · 边界限制：裁决基于当前样本与设定；结论受评估窗口、中性化方式与控制变量集合约束。

### 下一步可证伪检验建议

- **[c7]**（置信度：`medium`）后续可在更长历史窗口与不同行业中性化/平滑窗口设定下，检验实体占振幅比例的条件预测力，并加入换手约束与分市场状态（高/低波动）分层，以区分趋势有序性机制与波动率/反转暴露。
  - 依据：`main.daily_rank_autocorr`、`challenge.daily_rank_autocorr`、`main.coverage`、`challenge.coverage` · 适用范围：后续研究设计建议 · 边界限制：属于未来检验方向，不改变当前rejects裁决。
