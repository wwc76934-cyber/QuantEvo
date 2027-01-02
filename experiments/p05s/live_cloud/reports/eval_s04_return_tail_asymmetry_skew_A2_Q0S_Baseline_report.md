# 中期日收益率上行极值与下行极值的不对称偏度（P05-R E_R 结构化研究报告）

> **研究问题**：在动态中证500成分股中，个股过去一段交易日内最大单日涨幅与最大单日跌幅（或正收益幅度与负收益幅度均值）的不对称性（彩票型右偏偏好代理），在剥离传统短期反转与波动率风格后，是否对未来五日超额收益具有可交易的预测价值？请设计明确金融语义的反证并评估换手与成本。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`rank(safe_div(rolling_mean(positive(ret(hfq_close, 1)), 20) - rolling_mean(negative(ret(hfq_close, 1)), 20), rolling_std(ret(hfq_close, 1), 20)) - ret(hfq_close, 5))`
- **反证表达式**：`rank(safe_div(rolling_mean(positive(ret(hfq_close, 1)), 60) - rolling_mean(negative(ret(hfq_close, 1)), 60), rolling_std(ret(hfq_close, 1), 60)))`
- **回看窗口 / 最小截面 / 成员口径**：主 21 / 反证 61 / 联合 61 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 3.42% |
| `bt.beta` | 0.86380 |
| `bt.excess_0x` | -0.93% |
| `bt.excess_1x` | -5.32% |
| `bt.excess_2x` | -9.51% |
| `bt.ir` | -0.45020 |
| `bt.sharpe` | 0.15680 |
| `bt.turnover` | 17.38930 |
| `challenge.causal_high_vol_ic` | -0.05720 |
| `challenge.causal_low_vol_ic` | -0.00999 |
| `challenge.corr_log_float_mv` | 0.27920 |
| `challenge.corr_low_turn60` | -0.12430 |
| `challenge.corr_mom_230_20` | 0.30290 |
| `challenge.corr_ret5` | 0.24040 |
| `challenge.corr_rolling_beta60` | 0.00110 |
| `challenge.corr_vol10` | 0.23230 |
| `challenge.coverage` | 0.99980 |
| `challenge.daily_rank_autocorr` | 0.97510 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 5.39000 |
| `challenge.mean_ic` | -0.02164 |
| `challenge.nw_t10` | -1.48270 |
| `main.causal_high_vol_ic` | -0.04852 |
| `main.causal_low_vol_ic` | -0.00313 |
| `main.corr_log_float_mv` | 0.15420 |
| `main.corr_low_turn60` | -0.01280 |
| `main.corr_mom_230_20` | 0.01600 |
| `main.corr_ret5` | 0.22500 |
| `main.corr_rolling_beta60` | -0.01670 |
| `main.corr_vol10` | 0.18890 |
| `main.coverage` | 0.99980 |
| `main.daily_rank_autocorr` | 0.93160 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | 0.05600 |
| `main.full_ic` | 0.00039 |
| `main.implied_turnover` | 15.06000 |
| `main.mean_ic` | -0.01434 |
| `main.nw_t10` | -1.23480 |
| `main.partial_ic` | -0.00688 |
| `main.partial_t` | -0.89600 |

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

- **[c1]**（置信度：`medium`）在动态中证500成分股中，过去20个交易日正收益幅度均值与负收益幅度均值之差经同期波动率归一化后，若剥离5日短期反转与波动率风格，其横截面排名应对未来5日超额收益具有负向预测价值（右偏越强、未来收益越低）；若残差IC不显著或方向不稳定，则该不对称性仅为波动率与反转风格的复合代理，应被证伪。
  - 依据：`main.mean_ic`、`main.full_ic`、`main.partial_ic` · 适用范围：动态中证500成分股，20日窗口，未来5日超额收益横截面预测 · 边界限制：该假设为待检验命题，其成立与否取决于残差IC的符号、显著性与分期稳定性，当前证据尚不足以支持接受。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项平均秩相关为负且未达到正向显著性门槛，NW t(10)亦为负且绝对值低于2；分期看2023-2024与2025两段主项IC均为负，方向一致但均不显著。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.days` · 适用范围：主项全样本与分期IC检验 · 边界限制：主项IC为负，与假设预期的负向预测方向一致，但显著性不足，不能据此确认可交易预测力。
- **[c3]**（置信度：`high`）部分控制残差IC为负且t值为负、不显著；完整控制残差IC接近零且t值远低于2，说明在剥离短期反转与波动率风格后，该不对称性没有留下显著的正向残差预测力。
  - 依据：`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：部分控制与完整控制残差IC检验 · 边界限制：残差IC接近零且不显著，既不能支持正向预测价值，也不能排除微弱负向效应；控制变量设定会影响残差结果。
- **[c4]**（置信度：`high`）回测在0x、1x、2x交易成本下的超额收益均为负，且随成本上升而恶化；换手水平较高，隐含换手与实现换手均处于高位，成本负担显著。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`main.implied_turnover` · 适用范围：主项策略回测与换手成本评估 · 边界限制：回测结果受样本区间、再平衡频率与成本假设影响；高换手意味着成本敏感性较强。

### 竞争解释与反证分析

- **[c5]**（置信度：`medium`）反证语义检验的预期方向为正，但观测到的平均IC为负且NW t(10)为负、不显著，语义裁决为unknown；因此不能把主项负向IC简单归因于稳健的独立机制，反向结果也可能来自与波动率、反转或换手相关的风格暴露而非真实不对称性效应。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`main.corr_vol10`、`main.corr_ret5`、`main.corr_low_turn60` · 适用范围：反证语义与风格暴露的竞争性解释 · 边界限制：反证语义裁决为unknown，方向与预期相反且不显著，无法区分机制失效与检验设计/样本区间差异；相关性仅反映线性关联，不能确立因果。

### 研究局限与风险边界

- **[c6]**（置信度：`medium`）主项与反证窗口的换手相关性符号相反，指向不同窗口下原始换手特征存在差异；同时主项与波动率、5日收益的相关性为正，说明该代理与波动率及短期反转风格存在明显共线，残差化后信号进一步衰减，且样本仅覆盖单一指数与有限区间，结论外推受限。
  - 依据：`main.corr_low_turn60`、`challenge.corr_low_turn60`、`main.corr_vol10`、`main.corr_ret5`、`main.days` · 适用范围：风格共线性、窗口敏感性与样本外推限制 · 边界限制：相关性为横截面线性度量，不能完全刻画非线性风格暴露；样本区间与指数范围限制结论的普适性。

### 下一步可证伪检验建议

- **[c7]**（置信度：`low`）后续可在更长样本与不同指数域上，采用非线性风格中性化与分行业/分市值分层检验，并设置方向明确的安慰剂与负对照，以区分真实不对称性效应与波动率/反转复合代理。
  - 依据：`main.full_ic`、`challenge.mean_ic`、`main.corr_log_float_mv` · 适用范围：后续验证设计 · 边界限制：属于研究建议，尚未执行，不能作为当前结论的证据。
