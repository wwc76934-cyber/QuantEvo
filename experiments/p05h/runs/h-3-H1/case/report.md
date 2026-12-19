# 动态中证500：成交金额稳定性 × 短期反转 —— 能否相互增强？

## 核心结论
**否定“相互增强”假设。** 稳定性腿（exp5）与短期反转腿（exp2）各自具有显著 Rank IC，但二者高度重叠（稳定性 IC 与 ret5 相关 -0.11，组合与 ret5 相关 -0.82），交互项（exp4）并未提升预测力：交互 IC {{exp4.mean_ic}} 低于加法 {{exp3.mean_ic}}。加法组合（exp3）为最强资产，但其换手极高（{{exp6.turnover}}），1x 费率下超额收益为负（{{exp6.excess_1x}}），经济上不可行。故中心假设被推翻。

## 假设与经济机制
- **Leg A 稳定性**（exp5）：`stab = -std(amount_t/amount_{t-1}, 20)` 横截面 z 分数。机制：成交金额稳定→知情交易少、流动性供给稳定→风险溢价。
- **Leg B 短期反转**（exp2）：`rev = -ret5`。机制：短期过度反应/流动性冲击后的均值回复。
- **加法**（exp3）：`z(stab) + z(rev)`。
- **交互**（exp4）：`z(stab)+z(rev)+z(stab)*z(rev)`。机制假设：成交金额稳定时反转更可能是暂时性流动性偏离，故反转在稳定股票中更强。

## 数据与范围
动态中证500，2009-2025；IC 为 5 日远期，2010-2025；子期 2010-16 / 2017-21 / 2022-25。仅使用 `in_csi500==1 & tradable==1` 掩码，严格因果（无未来 shift、无全样本标准化）。

## 因子公式
```
ratio = amount_t / amount_{t-1}
stab  = -rolling_std(ratio, 20, min_periods=15)
rev   = -(close_t / close_{t-5} - 1)
factor = z(stab) + z(rev)   # 横截面 z 分数，float64
```

## 实验设计与匹配比较
| 角色 | ID | mean_ic | nw_t10 | full_ctrl_t | corr_ret5 |
|---|---|---|---|---|---|
| legA | exp5 | {{exp5.mean_ic}} | {{exp5.nw_t10}} | {{exp5.full_ctrl_t}} | {{exp5.corr_ret5}} |
| legB | exp2 | {{exp2.mean_ic}} | {{exp2.nw_t10}} | {{exp2.full_ctrl_t}} | {{exp2.corr_ret5}} |
| add | exp3 | {{exp3.mean_ic}} | {{exp3.nw_t10}} | {{exp3.full_ctrl_t}} | {{exp3.corr_ret5}} |
| interaction | exp4 | {{exp4.mean_ic}} | {{exp4.nw_t10}} | {{exp4.full_ctrl_t}} | {{exp4.corr_ret5}} |

交互项 IC 低于加法，且 full_ctrl_t 提升有限（{{exp4.full_ctrl_t}} vs {{exp3.full_ctrl_t}}），不构成“相互增强”证据。两腿相关性高（组合与 ret5 相关 {{exp3.corr_ret5}}），说明稳定性腿在很大程度上是反转的代理，而非独立信息。

## 风险暴露与增量证据
- partial_ic（控制规模/行业/Beta）：exp3 = {{exp3.partial_ic}}，t = {{exp3.partial_ic_t}}。
- full_ic（控制规模/行业/low_turn60/vol10/ret5，**不含 Beta**）：exp3 = {{exp3.full_ic}}，t = {{exp3.full_ctrl_t}}。注意 full_ic 未控制 Beta，不能推断 Beta 中性。
- 控制后 IC 仍显著，说明存在独立于规模/行业/流动性/波动的信息，但该信息与反转高度共线。

## 子期稳定性
| 子期 | exp3 IC |
|---|---|
| 2010-2016 | {{exp3.ic_2010_2016}} |
| 2017-2021 | {{exp3.ic_2017_2021}} |
| 2022-2025 | {{exp3.ic_2022_2025}} |

## 组合回测（TS-CSNet V2 双周 Top50，2017-25）
- 1x 费率超额：{{exp6.excess_1x}}
- 2x 费率超额：{{exp6.excess_2x}}
- 年化单边换手：{{exp6.turnover}}
- 事后 Beta：{{exp6.beta}}

换手极高（{{exp6.turnover}}），交易成本吞噬全部 alpha，1x/2x 费率下超额为负。这与 KB 中历史证伪（fk-p05a：流动性不稳定性因子 2021 后衰减、费用后失败）一致。

## 推翻标准与判定
1. 交互 IC 未高于加法 → **推翻“相互增强”**（exp4 {{exp4.mean_ic}} < exp3 {{exp3.mean_ic}}）。
2. 1x 费率超额 ≤ 0、换手 > 10x → 经济不可行（{{exp6.excess_1x}}，{{exp6.turnover}}）。
3. 稳定性腿与反转高度共线（corr_ret5 {{exp3.corr_ret5}}）→ 非独立机制。

**判定：rejects（中心假设被否定）。**

## 相反证据与限制
- 支持证据：两腿各自 IC 显著（exp5 {{exp5.mean_ic}}，exp2 {{exp2.mean_ic}}），控制后仍显著。
- 相反证据：交互无增益（exp4），换手过高导致净收益为负（exp6）。
- 限制：仅历史 CSI500 面板，非盲测；无日内执行模拟；full_ic 未控制 Beta；稳定性与反转共线，难以分离独立信息；选择偏差——在 4 个变体中事后选择加法，存在多重比较风险。

## 下一步
- 对稳定性腿做正交化（对 ret5 残差化）以检验独立信息。
- 降低换手（更长窗口、缓冲带、行业中性化）后再评估费用后可行性。
- 引入 Beta 控制与更严格的样本外检验。
