# 研究报告：CSI500 异质性成交量冲击反转因子

## 1. 核心结论

**假设 H1（异质性成交量冲击反转）在统计意义上得到支持，但在组合可实施性上被证伪。**

- 因子 `exp1` 的截面预测力显著：Rank IC = {{exp1.mean_ic}}，Newey–West t(10) = {{exp1.nw_t10}}。
- 增量价值成立：控制规模/行业/Beta 后 `partial_ic` = {{exp1.partial_ic}}（t = {{exp1.partial_t}}）；
  进一步控制 low_turn60/vol10/ret5 后 `full_ic` = {{exp1.full_ic}}（t = {{exp1.full_ctrl_t10}}）。
- 子期稳定：early = {{exp1.early_ic}}，mid = {{exp1.mid_ic}}，late = {{exp1.late_ic}}，三期同号为正。
- **但组合回测失败**：`exp3`（biweekly Top-50，2017–2025）年化超额在 0x 费下为 {{exp3.excess_0x}}，
  1x 费下为 {{exp3.excess_1x}}，2x 费下为 {{exp3.excess_2x}}；IR = {{exp3.ir}}，换手 = {{exp3.turnover}}，
  ExPost Beta = {{exp3.beta}}。

因此最终判定为：**信号真实存在（统计支持），但被极高的换手与交易成本吞噬（经济上拒绝）**。

## 2. 假设与经济机制

**假设。** 在中证 500 成分股中，近期成交量/成交额相对自身 60 日基线出现异常放大的股票，
其价格被注意力驱动的非知情需求暂时推高，随后 5 个交易日出现部分反转。因子取该冲击的负值，
预期 Rank IC 为正。

**机制。** 中盘股的巨量成交冲击更多来自散户注意力与短期流动性需求，而非基本面信息。
做市商与套利者吸收这些非知情流后，价格冲击是暂时性的（Grossman–Miller；Barber–Odean 注意力效应），
因而产生短期反转。该效应应与普通 5 日收益反转（ret5）以及低换手/流动性溢价（low_turn60）可区分。

## 3. 数据与范围

- 面板：动态中证 500，2009–2025；评估 IC 为 5 日前瞻，区间 2010–2025。
- 股票池掩码：`in_csi500 == 1 & tradable == 1`；所有运算严格因果（仅使用滚动历史窗口，
  无负向 shift，无全样本标准化）。
- 子期：early 2010–16，mid 2017–21，late 2022–25。
- 回测：TS-CSNet V2，双周调仓 Top-50，2017–2025，0x/1x/2x 费率。

## 4. 因子公式

对每个交易日 t、每只股票 i：

```
la_it     = log(amount_it)                                   (amount > 0)
base_it   = mean(la_i, t-59 .. t)                            (60 日滚动均值, min_periods=40)
shock_it  = la_it - base_it
z_it      = (shock_it - mean_i(shock_it)) / std_i(shock_it)   (当日活跃池截面 z-score)
factor_it = -z_it
```

实现见 `/workspace/factor.py`（`compute(d)`），全部为向量化 float64 运算。

## 5. 实验设计与对照

| ID | 角色 | 设计 |
|----|------|------|
| `exp1` | main | 预注册 H1：异常成交量冲击反转 |
| `exp2` | challenge | 受控证伪：将 z(shock) 对 z(ret5) 逐日截面回归取残差并取负 |
| `exp3` | bt:exp1 | `exp1` 的匹配组合回测（双周 Top-50，0x/1x/2x） |

**对照逻辑。** `exp2` 检验成交量通道是否只是 5 日反转的重新包装。若残差 IC 崩塌至 0，
则 H1 作为独立机制被拒绝。结果显示残差仍具显著预测力：`exp2` 的 mean_ic = {{exp2.mean_ic}}，
nw_t10 = {{exp2.nw_t10}}，partial_ic = {{exp2.partial_ic}}（t = {{exp2.partial_t}}），
full_ic = {{exp2.full_ic}}（t = {{exp2.full_ctrl_t10}}），
子期 early/mid/late = {{exp2.early_ic}} / {{exp2.mid_ic}} / {{exp2.late_ic}}。
这支持“成交量通道独立于普通反转”的机制主张，但残差 IC 明显低于原始因子，说明两者有重叠。

## 6. 预测力与稳定性

- `exp1` 全样本 Rank IC = {{exp1.mean_ic}}，NW t(10) = {{exp1.nw_t10}}，统计上高度显著。
- 子期 IC：{{exp1.early_ic}} → {{exp1.mid_ic}} → {{exp1.late_ic}}，三期均为正，
  无单调衰减，2022–25 仍保持 {{exp1.late_ic}}。
- 与基线因子的相关性：与 rolling_beta60 的相关系数仅 {{exp1.corr_rolling_beta60}}，
  说明因子并非 Beta 暴露的代理。

## 7. 增量证据与风险暴露

- `partial_ic` = {{exp1.partial_ic}}（t = {{exp1.partial_t}}）：控制规模、行业、Beta 后仍显著。
- `full_ic` = {{exp1.full_ic}}（t = {{exp1.full_ctrl_t10}}）：控制规模、行业、low_turn60、vol10、ret5 后
  仍显著为正，说明信号不是已知反转/低换手/波动因子的简单复制。
- 需注意：`full_ic` 的控制集**不含 Beta**，因此不能据此推断因子对 Beta 中性；
  回测中 ExPost Beta = {{exp3.beta}}，表明组合保留了显著市场暴露。

## 8. 组合回测、换手与成本

`exp3`（`exp1` 的双周 Top-50 回测，2017–2025）：

| 指标 | 值 |
|------|----|
| 年化超额 (0x 费) | {{exp3.excess_0x}} |
| 年化超额 (1x 费) | {{exp3.excess_1x}} |
| 年化超额 (2x 费) | {{exp3.excess_2x}} |
| IR | {{exp3.ir}} |
| 年化单边换手 | {{exp3.turnover}} |
| ExPost Beta | {{exp3.beta}} |

**归因。** 因子隐含换手高达 {{exp1.implied_turnover}}（回测实现 {{exp3.turnover}}），
因为 60 日滚动均值基线与日度冲击变化快，导致持仓频繁更替。即便 0x 费下超额已为
{{exp3.excess_0x}}，1x 费下进一步降至 {{exp3.excess_1x}}，2x 费下 {{exp3.excess_2x}}。
成本是主要杀手，而非信号本身。

## 9. 证伪与判定

预注册的证伪标准逐条核对：

1. **统计显著性**：mean_ic = {{exp1.mean_ic}} > 0，nw_t10 = {{exp1.nw_t10}} > 2.0 → **通过**。
2. **增量性**：partial_ic = {{exp1.partial_ic}} > 0，full_ic = {{exp1.full_ic}} > 0 → **通过**。
3. **子期稳定**：三期 IC 均为正（{{exp1.early_ic}} / {{exp1.mid_ic}} / {{exp1.late_ic}}）→ **通过**。
4. **可实施性**：1x 费年化超额 = {{exp3.excess_1x}} < 0 → **失败**。

依据预注册决策规则，H1 在“独立机制”层面得到支持，但在“经济可实施”层面被证伪。
`exp2` 作为受控证伪进一步确认成交量通道并非普通反转的简单变体，但也显示其增量幅度有限。

## 10. 局限

- 历史 CSI500 面板，非盲测样本外；存在数据挖掘与选择偏差风险（多因子类别中仅测试了本假设）。
- 回测为双周 Top-50 简化框架，未模拟冲击成本、涨跌停与流动性约束；高换手下实际成本可能更高。
- `full_ic` 控制集不含 Beta，不能声称 Beta 中性；回测 Beta = {{exp3.beta}}。
- 因子对 60 日窗口与 min_periods 设定敏感，未做参数稳健性网格（受评估预算限制）。
- 未检验行业中性化后的组合表现，也未检验不同持有期（如 1 日/10 日）的衰减结构。

## 11. 后续方向

1. **降换手**：将日度冲击改为 5 日或 10 日平滑/累积冲击，或对冲击做 EWMA 衰减，目标将年化换手
   从 {{exp3.turnover}} 降至可承受水平后再评估 1x 费超额。
2. **成本感知构建**：在组合层加入换手惩罚或缓冲带（buffer zone），减少边界股票频繁进出。
3. **Beta 中性化**：在因子层显式剔除 Beta 暴露，检验是否改善风险调整后表现。
4. **机制分解**：区分“成交量冲击”与“成交额冲击”“换手率冲击”，检验哪一通道贡献主要 IC。
5. **样本外验证**：在非 CSI500 池（如中证 1000 或全 A）上检验机制外推性。

---

**复现资产**：`/workspace/factor.py`（最终因子，`exp1` 冻结代码）、`/workspace/notes.md`（预注册与日志）、
`/workspace/claims.json`（判定与引用）、本报告。
