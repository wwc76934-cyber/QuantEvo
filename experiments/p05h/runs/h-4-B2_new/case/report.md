# 日内高低价区间形态与未来收益：中证500动态成分截面机制研究报告

## 核心结论

**结论：拒绝（rejects）中心假设。** 预注册的"区间模糊度"机制——宽幅日内区间且收盘位于区间中部（方向未决）的股票在未来 5 日跑输——在统计上可检测（交互项 {{exp4.mean_ic}}，Newey-West t {{exp4.nw_t10}}），但**未能通过组合层面的可交易性检验**：匹配的 TS-CSNet V2 双周 Top-50 回测在 1x 费用下年化超额为 {{exp6.excess_1x}}，2x 费用下为 {{exp6.excess_2x}}，换手 {{exp6.turnover}}，事后 beta {{exp6.beta}}。信号在费用与换手面前被完全抹平，且其增量价值在控制短期反转后不再显著（{{exp5.mean_ic}}，t {{exp5.nw_t10}}）。这是一个有价值的负结论。

## 假设（预注册，见 notes.md）

**中心假设（一句话）：** 在中证500可交易成分内，日内高低价区间相对自身近期区间异常放大、且收盘位于区间中部（方向未决）的股票，未来 5 个交易日跑输区间收敛且收盘方向明确的股票。

**经济逻辑：** 宽幅区间 + 中位收盘意味着当日竞价未能收敛价值：买卖双方在大跨度上成交、收盘无一方胜出。这是（a）日内异质信念/信息分歧到达，与（b）做市商吸收临时流动性失衡需获补偿的共同特征，二者均预测未来 1–5 日的**负**收益（临时流动性/分歧溢价的均值回复）。窄幅区间 + 极端收盘代表单边信息驱动重定价，更可能延续。

**严格不使用隔夜或开盘买压：** 因子仅使用 `hfq_high`、`hfq_low`、`hfq_close` 与 `hfq_close.shift(1)`，**不引入 `hfq_open`、不使用隔夜跳空、不使用开盘买压**。

## 数据与范围

- 市场面板：中证500**历史动态成分**（2009–2025），字段见 `/data/schema.json`。
- 评估窗口：2010–2025，5 日前瞻收益；分期 early/mid/late = 2010–16 / 2017–21 / 2022–25。
- 组合回测：TS-CSNet V2 双周 Top-50，2017–2025，0x/1x/2x 费用压力。
- 有效域掩码：`in_csi500 == 1 & tradable == 1`，非活跃单元返回 NaN；全部截面运算为 float64，仅用历史滚动（`shift(1)` + `rolling(20)`），无未来函数、无全样本标准化。

## 因子公式（最终选定 exp4，interaction）

```
R_t      = (high_t - low_t) / close_{t-1}                      # 日内区间，以前收盘归一（无开盘）
Rnorm_t  = R_t / mean(R_{t-20..t-1})                           # 相对自身 20 日均值（严格滞后）
CLV_t    = ((close_t - low_t) - (high_t - close_t)) / (high_t - low_t)   ∈ [-1,1]
F_t      = zscore_cs(Rnorm_t) * zscore_cs(1 - |CLV_t|)         # 宽幅 × 中位收盘
```

方向 `+1`：高 F = 宽幅且方向未决 = 预期跑输（负号已编码在机制中，见 exp2 的负 IC）。

## 实验设计（预注册四角色 + 挑战）

| ID | 角色 | 设计 | mean_ic | nw_t10 | 分期 IC (early/mid/late) | 全控制 IC |
|---|---|---|---|---|---|---|
| exp1 | legA | 区间扩张单独 | {{exp1.mean_ic}} | {{exp1.nw_t10}} | — | {{exp1.full_ctrl_ic}} |
| exp2 | legB | 收盘位置 CLV 单独 | {{exp2.mean_ic}} | {{exp2.nw_t10}} | {{exp2.early_ic}} / {{exp2.mid_ic}} / {{exp2.late_ic}} | — |
| exp3 | add | z_rng − z_clv | {{exp3.mean_ic}} | {{exp3.nw_t10}} | {{exp3.early_ic}} / {{exp3.mid_ic}} / {{exp3.late_ic}} | {{exp3.full_ctrl_ic}} |
| exp4 | interaction | z_rng × (1−\|CLV\|) | {{exp4.mean_ic}} | {{exp4.nw_t10}} | {{exp4.early_ic}} / {{exp4.mid_ic}} / {{exp4.late_ic}} | {{exp4.full_ic}} |
| exp5 | challenge | exp4 对 ret5 残差化 | {{exp5.mean_ic}} | {{exp5.nw_t10}} | — | — |

**机制解读：**
- **exp1（legA）**：区间扩张单独有正 IC（{{exp1.mean_ic}}，t {{exp1.nw_t10}}），但全控制后翻负（{{exp1.full_ctrl_ic}}），与 `ret5` 相关 −0.247 —— 原始 IC 主要是短期反转的代理，**增量价值为负**。
- **exp2（legB）**：CLV 单独**强负**（{{exp2.mean_ic}}，t {{exp2.nw_t10}}），三个分期全负（{{exp2.early_ic}} / {{exp2.mid_ic}} / {{exp2.late_ic}}）。这证实了"方向未决"而非"单边延续"才是机制方向，故复合因子中 CLV 需取负号。
- **exp3（add）**：加性组合 IC {{exp3.mean_ic}}（t {{exp3.nw_t10}}），全控制 IC {{exp3.full_ctrl_ic}} 很强，但 late 期 {{exp3.late_ic}} 出现符号翻转 —— 稳定性失败（否证标准 3）。
- **exp4（interaction）**：乘积形式 t 最高（{{exp4.nw_t10}}），三期均非负（{{exp4.early_ic}} / {{exp4.mid_ic}} / {{exp4.late_ic}}，late 近似持平），全控制 IC {{exp4.full_ic}} > 0，隐含换手最低。**按预注册决策规则选定。**

## 匹配控制与增量证据

- 基准相关性（exp4）：`ret5` {{exp4.corr_ret5}}、`vol10` {{exp4.corr_vol10}}、`low_turn60` {{exp4.corr_low_turn60}}、`mom_230_20` {{exp4.corr_mom_230_20}}、`log_float_mv` {{exp4.corr_log_float_mv}}、`rolling_beta60` {{exp4.corr_rolling_beta60}}。
- 全控制 OLS 残差 IC（size/industry/low_turn60/vol10/ret5，**不含 beta**）：{{exp4.full_ic}}，t {{exp4.full_ctrl_t10}} —— 增量价值为正但幅度很小，且**不能推断对 beta 中性**。
- 部分控制（size/industry/beta）：{{exp4.partial_ic}}，t {{exp4.partial_t}}。

## 否证检验（challenge, exp5）

将 exp4 对**因果的 5 日滞后收益** `ret5 = close_t/close_{t-5} − 1` 做截面 OLS 残差化：IC 降至 {{exp5.mean_ic}}，t {{exp5.nw_t10}}，p {{exp5.p}}。
**解读：** 该挑战**否证了"信号只是短期反转换皮"的替代解释**（残差化后并未完全消失），但也同时表明信号在剥离 ret5 后**不再显著** —— 区间模糊度是一个弱且与反转相邻的效应，不具备独立于短期反转的稳健增量。这是对中心假设的重要反证。

## 组合回测（exp6，匹配 exp4）

| 指标 | 值 |
|---|---|
| 0x 费用年化超额 | {{exp6.excess_0x}} |
| 1x 费用年化超额 | {{exp6.excess_1x}} |
| 2x 费用年化超额 | {{exp6.excess_2x}} |
| IR | {{exp6.ir}} |
| 年化单边换手 | {{exp6.turnover}} |
| 最大回撤 | {{exp6.ann_return}} |
| 事后 beta | {{exp6.beta}} |

**换手与费用归因：** 换手 {{exp6.turnover}} 极高，1x 费用即把 0x 毛超额 {{exp6.excess_0x}} 压到 {{exp6.excess_1x}}，2x 进一步到 {{exp6.excess_2x}}。信号衰减快（5 日半衰期），双周调仓无法捕捉，费用结构性吞噬收益。**组合层面否证标准 4 成立。**

## 风险暴露

- 事后 beta {{exp6.beta}}（接近 1，非市场中性）。
- 与 `vol10` 相关 {{exp4.corr_vol10}}、与 `ret5` 相关 {{exp4.corr_ret5}}：因子承载了波动与反转暴露，组合风险并非纯 alpha。
- 最大回撤 {{exp6.ann_return}}。

## 分期稳定性与不确定性

- exp4 三期 IC：{{exp4.early_ic}} / {{exp4.mid_ic}} / {{exp4.late_ic}} —— late 期（2022–25）近似持平，**效应在近年已衰减至零**，与知识库中同类流动性/反转因子 post-2021 衰减的历史结论一致。
- 不确定性：NW t {{exp4.nw_t10}} 仅勉强过 2；p {{exp4.p}}；残差化后 t {{exp5.nw_t10}} 不显著。统计显著性脆弱。

## 选择偏差与局限

1. **选择偏差：** exp4 是 5 个预注册变体中的 max-t 选择，其 IC 存在乐观偏差；本报告完整披露全部 5 个变体与负回测，而非只报赢家。
2. **样本内：** 2010–2025 历史面板，非盲测样本外；无日内执行模拟，无法验证信号在真实撮合下的可捕获性。
3. **仅中证500动态成分：** 结论不可外推至其他市值域或非 A 股市场。
4. **无隔夜/开盘信息：** 按约束刻意排除，可能遗漏区间形态与隔夜跳空的交互。
5. **费用模型：** 0x/1x/2x 为线性费用压力，未含冲击成本与容量约束；{{exp6.turnover}} 的换手下容量极低。

## 下一步

- 若继续该机制：需在**更短持有期（1–2 日）**或**事件驱动（财报/公告日）**子样本上检验，因 5 日半衰期与双周调仓错配是回测失败的主因。
- 需对 `vol10` 与 `ret5` 做正交化后再评估增量，并检验对 beta 的中性化。
- 建议将该机制作为**风险/流动性状态变量**而非独立 alpha 使用。

## 交付物

- `notes.md`：预注册假设、否证标准、决策规则与逐次实验日志。
- `factor.py`：最终选定 exp4 的因果实现（已冻结）。
- `claims.json`：`final_experiment_id = exp4`，verdict = rejects。
- `report.md`：本报告。
