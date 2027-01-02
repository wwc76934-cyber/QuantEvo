# 中证500低换手×动量组合超额收益来源研究

## 核心结论
低换手（neg 60日平均换手）在动态中证500中具有强且稳健的横截面预测力（exp1: mean_ic={{exp1.mean_ic}}, NW t={{exp1.nw_t10}}），控制市值、行业、Beta 后仍显著（partial_ic={{exp1.partial_ic}}, t={{exp1.partial_t}}），进一步控制 size/industry/low_turn60/vol10/ret5 后仍保留独立信息（full_ic={{exp1.full_ic}}, t={{exp1.full_ctrl_t10}}）。12-1 动量单独几乎无效（exp2: mean_ic={{exp2.mean_ic}}, t={{exp2.nw_t10}}），但控制其他因子后出现增量（full_ic={{exp2.full_ic}}, t={{exp2.full_ctrl_t10}}），说明动量信息被低换手/波动/短期反转掩盖。交互组合（exp4）与低换手单因子 IC 完全等价（mean_ic={{exp4.mean_ic}}, t={{exp4.nw_t10}}），**交互假设被证伪**；加性组合（exp3: mean_ic={{exp3.mean_ic}}, t={{exp3.nw_t10}}）亦弱于低换手单独。最终选定 exp4 仅因其与 exp1 等价且含动量腿，实质有效信号来自低换手。其回测（exp5）1x 费率年化超额 {{exp5.excess_1x}}，IR {{exp5.ir}}，换手 {{exp5.turnover}}，Beta {{exp5.beta}}，2x 费率仍为正 {{exp5.excess_2x}}。

## 假设与经济机制
- 低换手：被忽视股票/流动性溢价、套利限制、信息扩散缓慢。
- 动量（230日跳过20日）：反应不足与趋势延续。
- 交互：低换手中的动量更少受流动性提供者反转污染；高换手动量易拥挤反转。
预注册证伪标准见 notes.md：残差化 IC t<2 则拒绝独立预测价值；交互不优于加性则拒绝交互假设；2x 费率超额≤0 则经济上不可行；IC 集中于单一子期则拒绝稳定性。

## 数据与范围
动态中证500，2009–2025；IC 为 5 日前瞻，2010–2025；子期 early/mid/late = 2010–16 / 2017–21 / 2022–25。回测为 TS-CSNet V2 双周 Top50，2017–25。因子严格因果，掩码至 in_csi500==1 & tradable==1。

## 因子公式
- legA: z(-mean(turn, 60d))
- legB: z(close[t-20]/close[t-230]-1)
- add: 0.5·zA + 0.5·zB
- interaction: 0.5·zA + 0.5·zB + 0.25·zA·zB

## 实验设计与匹配对照
| 角色 | ID | mean_ic | nw_t10 | partial_ic | partial_t | full_ic | full_ctrl_t10 | early | mid | late | turnover |
|---|---|---|---|---|---|---|---|---|---|---|---|
| legA | exp1 | {{exp1.mean_ic}} | {{exp1.nw_t10}} | {{exp1.partial_ic}} | {{exp1.partial_t}} | {{exp1.full_ic}} | {{exp1.full_ctrl_t10}} | {{exp1.early_ic}} | {{exp1.mid_ic}} | {{exp1.late_ic}} | {{exp1.implied_turnover}} |
| legB | exp2 | {{exp2.mean_ic}} | {{exp2.nw_t10}} | {{exp2.partial_ic}} | {{exp2.partial_t}} | {{exp2.full_ic}} | {{exp2.full_ctrl_t10}} | {{exp2.early_ic}} | {{exp2.mid_ic}} | {{exp2.late_ic}} | {{exp2.implied_turnover}} |
| add | exp3 | {{exp3.mean_ic}} | {{exp3.nw_t10}} | {{exp3.partial_ic}} | {{exp3.partial_t}} | {{exp3.full_ic}} | {{exp3.full_ctrl_t10}} | {{exp3.early_ic}} | {{exp3.mid_ic}} | {{exp3.late_ic}} | {{exp3.implied_turnover}} |
| interaction | exp4 | {{exp4.mean_ic}} | {{exp4.nw_t10}} | {{exp4.partial_ic}} | {{exp4.partial_t}} | {{exp4.full_ic}} | {{exp4.full_ctrl_t10}} | {{exp4.early_ic}} | {{exp4.mid_ic}} | {{exp4.late_ic}} | {{exp4.implied_turnover}} |

partial_ic 控制 size/industry/beta；full_ic 控制 size/industry/low_turn60/vol10/ret5（不含 beta）。这是因子残差化，**不等同于实际持仓风险中性**。

## 支持证据
1. 低换手独立预测力强且跨子期稳定（exp1 early {{exp1.early_ic}}, mid {{exp1.mid_ic}}, late {{exp1.late_ic}}）。
2. 控制后仍显著：exp1 full_ic={{exp1.full_ic}} (t={{exp1.full_ctrl_t10}})，exp4 full_ic={{exp4.full_ic}} (t={{exp4.full_ctrl_t10}})。
3. 组合回测正超额且通过成本压力：exp5 excess_0x={{exp5.excess_0x}}, excess_1x={{exp5.excess_1x}}, excess_2x={{exp5.excess_2x}}，IR {{exp5.ir}}，Beta {{exp5.beta}}，换手 {{exp5.turnover}}。

## 反对证据与证伪
1. 动量单独无效：exp2 mean_ic={{exp2.mean_ic}}, t={{exp2.nw_t10}}，early 为负 {{exp2.early_ic}}。
2. 交互项无增量：exp4 与 exp1 的 IC 指标完全相同（{{exp4.mean_ic}} vs {{exp1.mean_ic}}），交互假设被证伪；加性组合 exp3 亦略低于低换手单独（{{exp3.mean_ic}} vs {{exp1.mean_ic}}）。
3. 低换手与滚动 Beta 负相关（exp1 corr_rolling_beta60={{exp1.corr_rolling_beta60}}），组合 Beta 为 {{exp5.beta}}，超额部分可能来自低 Beta 暴露而非纯 alpha。
4. 换手仍高（exp5 turnover={{exp5.turnover}}），成本敏感；0x 到 2x 费率超额由 {{exp5.excess_0x}} 降至 {{exp5.excess_2x}}。

## 风险暴露、换手与成本
组合 Beta {{exp5.beta}}，IR {{exp5.ir}}，换手 {{exp5.turnover}}。0x/1x/2x 费率超额分别为 {{exp5.excess_0x}}/{{exp5.excess_1x}}/{{exp5.excess_2x}}，成本侵蚀明显但 2x 仍为正。

## 局限
- 因子残差化非持仓中性；未做行业/市值/Beta 约束优化。
- 回测仅 2017–25，样本外有限；未模拟冲击成本与涨跌停。
- 交互项证伪提示机制解释需谨慎；低换手效应可能混杂流动性/规模。
- 单一市场（中证500），结论外推需谨慎。

## 下一步
对低换手做持仓级风险中性（行业/市值/Beta 约束），拆分流动性与被忽视机制，检验更长样本与冲击成本模型。
