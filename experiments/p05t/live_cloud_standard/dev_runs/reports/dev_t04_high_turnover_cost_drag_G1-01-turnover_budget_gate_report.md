# 短周期换手激增信号的交易成本归因（开发集）（P05-T E_T-1.0 结构化研究报告）

> **研究问题**：在动态中证500成分股中，极短期换手率冲击（5日均换手/60日均换手）在 0x 毛超额与 1x/2x 双周实盘成本之间存在多大成本拖累？请检验平滑结构能否在保留信号的同时实质压降换手率。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`neutral(safe_div(rolling_mean(turn, 20), rolling_mean(turn, 120)))`
- **反证表达式**：`rank(safe_div(rolling_mean(turn, 20), rolling_mean(turn, 120)))`
- **回看窗口 / 最小截面 / 成员口径**：主 120 / 反证 120 / 联合 120 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | -2.53% |
| `bt.beta` | 1.01200 |
| `bt.excess_0x` | -2.79% |
| `bt.excess_1x` | -5.94% |
| `bt.excess_2x` | -8.99% |
| `bt.ir` | -0.59510 |
| `bt.sharpe` | -0.10820 |
| `bt.turnover` | 10.99860 |
| `challenge.causal_high_vol_ic` | -0.04826 |
| `challenge.causal_low_vol_ic` | -0.03144 |
| `challenge.corr_log_float_mv` | 0.06720 |
| `challenge.corr_low_turn60` | -0.07640 |
| `challenge.corr_mom_230_20` | -0.00680 |
| `challenge.corr_ret5` | 0.04680 |
| `challenge.corr_rolling_beta60` | -0.00310 |
| `challenge.corr_vol10` | 0.37970 |
| `challenge.coverage` | 0.96740 |
| `challenge.daily_rank_autocorr` | 0.99440 |
| `challenge.days` | 711.00000 |
| `challenge.implied_turnover` | 5.22000 |
| `challenge.mean_ic` | -0.03494 |
| `challenge.nw_t10` | -3.53030 |
| `main.causal_high_vol_ic` | -0.02661 |
| `main.causal_low_vol_ic` | -0.01972 |
| `main.corr_log_float_mv` | 0.05960 |
| `main.corr_low_turn60` | -0.07340 |
| `main.corr_mom_230_20` | -0.00240 |
| `main.corr_ret5` | 0.03800 |
| `main.corr_rolling_beta60` | -0.01610 |
| `main.corr_vol10` | 0.30360 |
| `main.coverage` | 0.96740 |
| `main.daily_rank_autocorr` | 0.99360 |
| `main.days` | 711.00000 |
| `main.full_ctrl_t10` | -1.85000 |
| `main.full_ic` | -0.00948 |
| `main.implied_turnover` | 5.58000 |
| `main.mean_ic` | -0.02115 |
| `main.nw_t10` | -3.89350 |
| `main.partial_ic` | -0.01996 |
| `main.partial_t` | -3.94900 |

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

- **[c1]**（置信度：`low`）将换手率冲击的分子分母窗口同时拉长至20日/120日并做行业中性化，可在保留方向性信息的同时降低组合换手与波动率风格暴露，从而收窄0x毛超额与1x/2x双周成本之间的成本拖累。
  - 依据：`main.mean_ic`、`main.full_ic`、`bt.turnover`、`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x` · 适用范围：动态中证500成分股，2020-01-16至2022-12-21验证窗口 · 边界限制：该假设在本轮检验中未获支持：主项IC为负且不显著，成本拖累未收窄；窗口拉长与行业中性化的独立贡献未做消融。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项（20日/120日换手比、行业中性化）的平均秩相关为负，NW t(10)为负且绝对值大于2，历史7项门禁全部未通过，程序化裁决为rejects；分期方向在2020-2021与2022两段均为负。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.days`、`main.coverage` · 适用范围：主项信号在验证窗口的截面预测方向 · 边界限制：仅反映验证窗口内方向；负IC可能受样本期市场状态影响，不能外推为长期无效。
- **[c3]**（置信度：`high`）在完整控制变量下，主项残差IC为负且其NW t(10)为负但绝对值小于2；部分控制残差IC为负且t值显著为负，说明控制波动率等风格后信号方向未转正。
  - 依据：`main.full_ic`、`main.full_ctrl_t10`、`main.partial_ic`、`main.partial_t` · 适用范围：主项信号在控制风格暴露后的增量信息 · 边界限制：控制变量集合固定，未检验其他未纳入风格（如流动性、规模交互）的残余影响。
- **[c4]**（置信度：`high`）回测层面，0x毛超额、1x与2x双周成本超额均为负，且随成本倍数上升而进一步恶化；组合年化换手率处于高位，成本拖累在0x到1x、1x到2x之间均表现为负向扩大。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`bt.ann_return`、`bt.ir`、`bt.sharpe` · 适用范围：主项组合在验证窗口的实盘成本敏感性 · 边界限制：换手率与成本拖累的数值依赖成本假设与再平衡频率，未做成本参数敏感性扫描。
- **[c6]**（置信度：`high`）主项与反证信号均与10日波动率呈正相关，且反证的相关性更高；与低换手60日、动量、滚动beta、流通市值等风格的相关性较弱。
  - 依据：`main.corr_vol10`、`challenge.corr_vol10`、`main.corr_low_turn60`、`main.corr_mom_230_20`、`main.corr_rolling_beta60`、`main.corr_log_float_mv`、`main.corr_ret5` · 适用范围：信号风格暴露结构 · 边界限制：相关系数为全样本静态统计，未检验时变性与条件相关性。

### 竞争解释与反证分析

- **[c5]**（置信度：`medium`）反证（rank形式、未行业中性化）的平均秩相关为负且NW t(10)显著为负，语义裁决为opposed；这表明信号方向与预期相反并非主项中性化或窗口拉长单独造成，原始换手冲击在样本期本身呈负向预测，竞争性解释是样本期换手冲击与未来收益负相关（可能反映反转或高换手拥挤），而非平滑结构失效。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`challenge.corr_vol10`、`main.corr_vol10`、`challenge.causal_high_vol_ic`、`main.causal_high_vol_ic` · 适用范围：反证与主项的方向一致性比较 · 边界限制：反证语义为robustness而非正向挑战，不能替代主项门禁；负向预测的机制归因属解释性推断，未做因果识别。

### 研究局限与风险边界

- **[c7]**（置信度：`high`）本轮检验中主项信号方向为负、门禁全部未通过，因此“平滑结构可在保留信号的同时实质压降换手率并收窄成本拖累”的核心假设未获验证；换手率虽较原始冲击有所下降，但绝对水平仍高，且成本拖累未收窄。
  - 依据：`bt.turnover`、`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`main.mean_ic`、`main.nw_t10` · 适用范围：对所选假设的整体裁决 · 边界限制：结论限于当前验证窗口与参数设定，不排除其他窗口、其他平滑参数或信号方向反转后的可行性。

### 下一步可证伪检验建议

- **[c8]**（置信度：`medium`）后续应在更长样本与滚动窗口上检验换手冲击方向是否稳定，并对20/120窗口与行业中性化做消融，以区分窗口拉长、中性化与样本期效应对换手率和成本拖累的各自贡献。
  - 依据：`main.days`、`main.coverage`、`main.implied_turnover`、`challenge.implied_turnover`、`main.daily_rank_autocorr` · 适用范围：后续稳健性检验设计 · 边界限制：未在本轮执行，属建议性检验。
