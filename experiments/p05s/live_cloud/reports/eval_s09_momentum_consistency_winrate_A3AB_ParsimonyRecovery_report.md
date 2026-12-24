# 中期动量的正收益天数一致性（温水煮青蛙效应）（P05-R E_R 结构化研究报告）

> **研究问题**：在动态中证500成分股中，个股中期（如 20 至 60 日）累计涨跌幅结合日度正收益天数占比所刻画的“温水煮青蛙”式平滑连续上涨特征，与少数交易日暴涨驱动的跳跃式动量相比，是否具有更优的未来五日风险调整预测力？请设计反证并评估换手成本。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`rank(-safe_div(ret(hfq_close, 40) * safe_div(rolling_sum(positive(ret(hfq_close, 1)), 40), 40), rolling_std(ret(hfq_close, 1), 40)))`
- **反证表达式**：`rank(-safe_div(ret(hfq_close, 40), rolling_std(ret(hfq_close, 1), 40)))`
- **回看窗口 / 最小截面 / 成员口径**：主 41 / 反证 41 / 联合 41 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 9.83% |
| `bt.beta` | 1.10530 |
| `bt.excess_0x` | 4.11% |
| `bt.excess_1x` | 0.55% |
| `bt.excess_2x` | -2.89% |
| `bt.ir` | 0.14100 |
| `bt.sharpe` | 0.36350 |
| `bt.turnover` | 13.37320 |
| `challenge.causal_high_vol_ic` | 0.07985 |
| `challenge.causal_low_vol_ic` | 0.00680 |
| `challenge.corr_log_float_mv` | -0.23050 |
| `challenge.corr_low_turn60` | 0.05710 |
| `challenge.corr_mom_230_20` | -0.19080 |
| `challenge.corr_ret5` | -0.29820 |
| `challenge.corr_rolling_beta60` | 0.01590 |
| `challenge.corr_vol10` | -0.21870 |
| `challenge.coverage` | 0.99990 |
| `challenge.daily_rank_autocorr` | 0.96360 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 7.78000 |
| `challenge.mean_ic` | 0.02483 |
| `challenge.nw_t10` | 1.80780 |
| `main.causal_high_vol_ic` | 0.07786 |
| `main.causal_low_vol_ic` | 0.00781 |
| `main.corr_log_float_mv` | -0.22540 |
| `main.corr_low_turn60` | 0.02170 |
| `main.corr_mom_230_20` | -0.18360 |
| `main.corr_ret5` | -0.29320 |
| `main.corr_rolling_beta60` | 0.04610 |
| `main.corr_vol10` | -0.16910 |
| `main.coverage` | 0.99990 |
| `main.daily_rank_autocorr` | 0.96290 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | 0.11800 |
| `main.full_ic` | 0.00096 |
| `main.implied_turnover` | 7.86000 |
| `main.mean_ic` | 0.02511 |
| `main.nw_t10` | 1.66790 |
| `main.partial_ic` | 0.01131 |
| `main.partial_t` | 1.30200 |

### 事前联合筛选门禁（程序核对）

- **主项平均秩相关 >= 0.01**：通过
- **主项 NW t(10) >= 2.0**：未通过
- **分期方向一致为正**：通过
- **部分控制残差 IC > 0 且 t >= 2**：未通过
- **完整控制残差 IC > 0 且 t >= 2**：未通过
- **1x 与 2x 交易成本下超额均为正**：未通过
- **历史第7项对照参考(反证显著为正，不替代反证语义)**：未通过

## 二、结构化研究论断与经济分析

### 核心经济假设

- **[c1]**（置信度：`medium`）在动态中证500成分股中，40日累计涨幅与40日正收益天数占比的乘积再除以40日收益率标准差、取负号排序所刻画的“平滑连续上涨”特征，在2023–2025封存样本上对未来五日收益具有正向秩相关预测力；即低平滑上涨、高波动跳跃式动量方向更优。
  - 依据：`main.mean_ic`、`main.nw_t10`、`challenge.mean_ic`、`challenge.nw_t10` · 适用范围：动态中证500成分股，2023-01-09至2025-12-23封存评估窗口，40日回看窗口 · 边界限制：该方向性假设在探索集上由负IC翻转而来，样本外仅得到弱支持；主项NW t(10)未达2.0门槛，不能视为统计显著。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项信号在封存窗口的平均秩相关为正但幅度有限，Newey-West t(10)未达到常规显著性门槛；分期看2025年子期的IC与t值明显强于2023–2024子期，方向在两期均为正。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.days`、`main.coverage` · 适用范围：主项信号，封存评估窗口全样本及2023–2024、2025两个子期 · 边界限制：全样本显著性不足，且2025年子期贡献了主要强度，存在时段集中风险；覆盖率高但有效交易日数有限。
- **[c3]**（置信度：`high`）加入控制变量后主项残差IC大幅衰减：部分控制残差IC为正但t值不足2，完整控制残差IC接近于零且t值极低，说明主项预测力在控制风格与波动暴露后基本不具增量显著性。
  - 依据：`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：主项信号，封存评估窗口，部分控制与完整控制残差检验 · 边界限制：残差IC接近零仅表明在所选控制集下无增量，不排除控制变量选择或共线性导致的过度吸收。
- **[c4]**（置信度：`high`）回测层面主项在零成本下有正超额，但1x成本下超额收窄至接近零，2x成本下超额转负；组合换手水平很高，隐含换手与实现换手均处于高位，成本对超额构成实质负担。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`main.implied_turnover`、`bt.ann_return`、`bt.ir`、`bt.sharpe` · 适用范围：主项信号多空/多头组合回测，封存窗口，0x/1x/2x交易成本情景 · 边界限制：成本假设为线性比例模型，未刻画冲击成本与容量约束；高换手下的可实现超额对成本参数高度敏感。
- **[c6]**（置信度：`high`）主项与反证信号均与短期收益呈较强负相关、与10日波动率呈负相关、与长期动量呈负相关，且与低换手指标的相关性较弱；同时日度秩自相关很高，说明信号排序在日间高度粘滞，但组合层面换手仍处高位。
  - 依据：`main.corr_ret5`、`main.corr_vol10`、`main.corr_mom_230_20`、`main.corr_low_turn60`、`main.daily_rank_autocorr`、`challenge.corr_ret5`、`challenge.corr_low_turn60`、`challenge.daily_rank_autocorr` · 适用范围：主项与反证信号，封存窗口，与短期收益、波动率、长期动量、低换手及日度秩自相关的相关性 · 边界限制：相关性为全样本静态统计，未区分时段；低换手相关接近零意味着信号并非简单复制低换手因子，但也未获得换手改善。

### 竞争解释与反证分析

- **[c5]**（置信度：`medium`）反证对照（去掉正收益天数占比、仅用40日累计涨幅除以波动率）在封存窗口的平均IC为正且NW t(10)接近常规显著性门槛，方向语义判定为unknown；这提示主项的正向预测力可能与波动率缩放后的反转/低波动成分高度重叠，而非必然来自“平滑连续上涨”这一构造本身，正收益天数占比是否提供增量信息仍存不确定性。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`main.mean_ic`、`main.nw_t10`、`challenge.corr_vol10`、`main.corr_vol10` · 适用范围：主项与反证对照信号在封存窗口的IC与t值比较，及与10日波动率的相关性 · 边界限制：反证语义判定为unknown，且两者IC差异幅度小、缺乏正式增量检验统计量，因此该竞争性解释仅为待检验的替代机制，不能据此确立唯一驱动因素或归因份额。

### 研究局限与风险边界

- **[c7]**（置信度：`high`）程序化门禁裁决为rejects：主项NW t(10)、部分与完整控制残差显著性、1x与2x成本超额等多项门槛未通过，因此不能声称信号通过全部检验；当前证据仅支持“方向为正但统计与成本稳健性不足”的弱结论。
  - 依据：`main.nw_t10`、`main.partial_t`、`main.full_ctrl_t10`、`bt.excess_1x`、`bt.excess_2x` · 适用范围：整体研究结论的适用边界，封存评估窗口 · 边界限制：门禁为固定阈值规则，可能对弱信号过于严格；但即便放宽阈值，成本后超额转负仍是实质性障碍。

### 下一步可证伪检验建议

- **[c8]**（置信度：`medium`）后续应检验：在更长样本与不同市场状态下，将正收益天数占比替换为路径平滑度（如最大单日涨幅占比、收益偏度）后，主项相对纯波动率缩放动量的增量IC是否稳定为正；并引入换手惩罚与容量约束评估成本后净超额。
  - 依据：`main.partial_ic`、`main.full_ic`、`challenge.mean_ic`、`bt.turnover`、`main.implied_turnover` · 适用范围：后续研究设计建议，跨样本与跨市场状态 · 边界限制：属于待验证设计，尚无对应实证结果；需避免在同一封存窗口上反复调参导致过拟合。
