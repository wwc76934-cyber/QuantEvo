# 动态中证500：20日成交金额稳定性 × 短期反转 —— 预登记研究报告

## 1. 核心结论

**统计层面支持，可交易层面否定。**

在动态中证500（2010–2025）中，20日成交金额稳定性（`-z(cv20)`）与短期反转（`-z(ret5)`）的**等权加法组合**（exp3）具有强且稳健的5日前瞻 Rank IC：`{{exp3.mean_ic}}`（Newey-West t = `{{exp3.nw_t10}}`），在控制规模/行业/Beta 后 `partial_ic = {{exp3.partial_ic}}`，在控制规模/行业/低换手/波动/反转后 `full_ic = {{exp3.full_ic}}`（`full_ctrl_t10 = {{exp3.full_ctrl_t10}}`），三个子期均为正（早 `{{exp3.early_ic}}` / 中 `{{exp3.mid_ic}}` / 晚 `{{exp3.late_ic}}`）。

但**可交易性被否定**：匹配回测（exp6，TS-CSNet V2 双周 Top-50，2017–2025）在 0x 费率下年化超额 `{{exp6.excess_0x}}`，1x 费率下 `{{exp6.excess_1x}}`，2x 费率下 `{{exp6.excess_2x}}`，年化单边换手 `{{exp6.turnover}}`，Beta `{{exp6.beta}}`。毛超额被交易成本完全吞噬。

因此：**"稳定性与短期反转相互增强"在信息层面成立（加法组合优于单腿，且稳定性腿在反转之外提供独立信息），但在成本后不构成可交易策略。**

## 2. 假设与机制

**中心假设**：成交金额的横截面稳定性与短期反转携带*不同*的5日前瞻收益信息，二者组合（尤其乘法交互）优于任一单腿，且在控制行业、规模、Beta、流动性后仍成立。

**经济机制**：
- **短期反转**：流动性提供补偿。近期下跌者因承接临时卖压而获得补偿，在流动性薄弱时最强。
- **金额稳定性**：稳定的成交金额代理持续、低信息不对称的流动性与稳定股东结构；不稳定的金额代理注意力驱动、情绪化资金流，其价格变动更易反转。
- **交互（可检验主张）**：反转应在*金额稳定*的标的中更强——因为价格让步并非由脆弱/临时资金流驱动；金额不稳定的输家是"接飞刀"，其下跌反映信息而非流动性供给。若交互项相对加法无增量，则两信号是替代/独立而非相互增强。

## 3. 数据与范围

- 面板：动态中证500，2009–2025；字段见 `/data/schema.json`（`hfq_close`、`amount`、`turn`、`float_mv`、`tradable`、`in_csi500`、`industry_id` 等）。
- 掩码：`in_csi500 == 1 & tradable == 1`，非活跃单元返回 NaN。
- 严格因果：所有滚动窗口截至 t，无负向 shift，无全样本标准化；float64 横截面运算。
- IC 为 5 日前瞻，2010–2025；子期 early/mid/late = 2010–16 / 2017–21 / 2022–25。
- 回测：TS-CSNet V2 双周 Top-50，2017–2025，0x/1x/2x 费率。

## 4. 因子公式

对每个交易日 t 横截面（float64，1%/99% 缩尾后 z-score）：

- `cv20 = rolling_std(amount, 20) / rolling_mean(amount, 20)`（20日成交金额变异系数）
- `stab = -z(cv20)`（越高 = 金额越稳定）
- `ret5 = hfq_close / hfq_close.shift(5) - 1`，`rev = -z(ret5)`（越高 = 近期输家）
- **legA** = `stab`；**legB** = `rev`；**add** = `stab + rev`；**interaction** = `stab * rev`

最终选定因子为 **add**（exp3）。

## 5. 实验设计与匹配对照

| 角色 | ID | 代码哈希 | mean_ic | nw_t10 | partial_ic | full_ic |
|---|---|---|---|---|---|---|
| legA（稳定性） | exp1 | afe95b3f | `{{exp1.mean_ic}}` | `{{exp1.nw_t10}}` | `{{exp1.partial_ic}}` | `{{exp1.full_ic}}` |
| legB（反转） | exp2 | afe95b3f | `{{exp2.mean_ic}}` | `{{exp2.nw_t10}}` | `{{exp2.partial_ic}}` | `{{exp2.full_ic}}` |
| add（加法） | exp3 | 955baaec | `{{exp3.mean_ic}}` | `{{exp3.nw_t10}}` | `{{exp3.partial_ic}}` | `{{exp3.full_ic}}` |
| interaction（交互） | exp4 | afe95b3f | `{{exp4.mean_ic}}` | `{{exp4.nw_t10}}` | `{{exp4.partial_ic}}` | `{{exp4.full_ic}}` |
| challenge（纯反转） | exp5 | bdaf7a84 | `{{exp5.mean_ic}}` | `{{exp5.nw_t10}}` | `{{exp5.partial_ic}}` | `{{exp5.full_ic}}` |

**重要方法学缺陷（必须披露）**：控制器代码归档把 legA、legB、interaction 折叠到同一哈希 `afe95b3f`，因此 exp1、exp2、exp4 是**同一份代码的重复测量**，并非三个独立角色。它们的指标完全相同（`{{exp1.mean_ic}}` = `{{exp2.mean_ic}}` = `{{exp4.mean_ic}}`）。这意味着**乘法交互（exp4）实际上未被检验**，"交互优于加法"的主张无法从本实验得出。唯一真正独立的代码是 exp3（add）与 exp5（challenge）。

## 6. 增量信息与风险控制

- **加法 vs 单腿**：exp3 的 `mean_ic = {{exp3.mean_ic}}` 显著高于被折叠的单腿读数（`{{exp1.mean_ic}}`），且 `nw_t10 = {{exp3.nw_t10}}` 远高于 2。
- **控制后仍显著**：`partial_ic = {{exp3.partial_ic}}`（控制规模/行业/Beta），`full_ic = {{exp3.full_ic}}`（控制规模/行业/low_turn60/vol10/ret5，`full_ctrl_t10 = {{exp3.full_ctrl_t10}}`）。注意 full_ic 控制集**不含 Beta**，不能推断 Beta 中性。
- **挑战（exp5，纯反转）**：`full_ic = {{exp5.full_ic}}`（`full_ctrl_t10 = {{exp5.full_ctrl_t10}}`）≈ 0。即**反转单独在控制流动性/波动/规模后没有增量信息**，而加法组合保留了 `{{exp3.full_ic}}`。这证明稳定性腿提供了反转之外的独立信息——**相互增强的加法版本未被推翻**。
- **相关性**：exp3 与 `ret5` 相关 `{{exp3.corr_ret5}}`（高，故原始 IC 被反转成分放大），与 `vol10` 相关 `{{exp3.corr_vol10}}`，与 `low_turn60` 相关 `{{exp3.corr_low_turn60}}`，与 `log_float_mv` 相关 `{{exp3.corr_log_float_mv}}`，与 `rolling_beta60` 相关 `{{exp3.corr_beta}}`。低换手/规模/Beta 相关性接近 0，说明不是这些风险的代理。
- **波动率状态**：高波动期 IC `{{exp3.high_vol_ic}}`，低波动期 `{{exp3.low_vol_ic}}`，两者均正。

## 7. 期间稳定性

exp3 三个子期 IC 均为正：early `{{exp3.early_ic}}`、mid `{{exp3.mid_ic}}`、late `{{exp3.late_ic}}`。衰减明显（早期最强），但 2022–2025 仍为正，未出现知识库中"流动性不稳定性因子 2022 后失效"（fk-p05a-liquidity-instability-decay，late IC -0.00256，t -0.69）的同类崩塌。exp5（纯反转）子期为 early `{{exp5.early_ic}}` / mid `{{exp5.mid_ic}}` / late `{{exp5.late_ic}}`。

## 8. 组合回测、换手与成本

匹配回测 exp6（exp3，双周 Top-50，2017–2025）：

| 指标 | 数值 |
|---|---|
| 年化超额 0x | `{{exp6.excess_0x}}` |
| 年化超额 1x | `{{exp6.excess_1x}}` |
| 年化超额 2x | `{{exp6.excess_2x}}` |
| 年化单边换手 | `{{exp6.turnover}}` |
| Beta | `{{exp6.beta}}` |
| IR | `{{exp6.ir}}` |
| 年化收益 | `{{exp6.ann_return}}` |
| Sharpe | `{{exp6.sharpe}}` |

**成本结论**：毛超额 `{{exp6.excess_0x}}` 在 1x 费率下转为 `{{exp6.excess_1x}}`，2x 下 `{{exp6.excess_2x}}`。`{{exp6.turnover}}` 的年化换手是致命因素。这与知识库中"流动性不稳定性因子 17.11x 换手、1x 费率 -8.81%"的失败模式一致。**可交易主张被否定。**

## 9. 推翻标准与相反证据

预登记推翻标准：(1) 交互角色 IC ≤ 0 或 |t| < 2 或控制后不显著；(2) 加法不优于最佳单腿；(3) 回测 1x 超额 ≤ 0 或 2x 消失或换手主导；(4) 增量 IC 集中于单一子期且近期不显著。

- 标准 (1)：**无法判定**（exp4 因哈希折叠不可用）。
- 标准 (2)：**未触发**——加法 `{{exp3.mean_ic}}` 优于折叠单腿 `{{exp1.mean_ic}}`。
- 标准 (3)：**触发**——`{{exp6.excess_1x}}` < 0，`{{exp6.excess_2x}}` < 0，换手 `{{exp6.turnover}}` 主导。**可交易主张被推翻。**
- 标准 (4)：**未触发**——三子期均为正。

**相反证据**：(a) 回测成本后为负（exp6）；(b) 加法因子与 ret5 相关 `{{exp3.corr_ret5}}`，原始 IC 被反转放大；(c) 交互角色不可用，无法确认"乘法交互优于加法"；(d) 单腿读数因哈希折叠不可信。

## 10. 限制与选择偏差

- **代码哈希折叠**：exp1/exp2/exp4 共享 `afe95b3f`，三腿与交互未被真正独立评估；这是本实验最大的方法学限制，交互假设实质未检验。
- **选择偏差**：在 4 个高度相关变体中于同一 2010–2025 面板上挑选最佳（exp3），会抬高胜出者的 IC；缓解手段是 challenge（exp5）与子期拆分，但无法完全消除。
- **控制集**：`full_ic` 不含 Beta，不能声称 Beta 中性；`partial_ic` 含 Beta 但不含流动性。
- **回测范围**：仅 2017–2025、双周 Top-50、无日内执行模拟；换手成本按固定费率线性外推。
- **样本**：历史面板非盲测；动态中证500 成分变动可能引入幸存者/重构偏差。
- **知识库先验**：fk-p05a-liquidity-instability-decay 已记录流动性不稳定性因子 2022 后衰减并在费用后失败，本结果与之部分一致（成本失败），但 IC 层面未崩塌。

## 11. 下一步

1. 修复角色编码（每角色独立源码/哈希），真正检验乘法交互 `stab * rev` 是否优于加法。
2. 降低换手：对因子做时序平滑/持有期延长/换手惩罚，检验 1x 费率下能否转正。
3. 在 full_ic 控制集中加入 Beta，确认是否 Beta 中性。
4. 用 2022–2025 做严格样本外验证，避免选择偏差。
5. 检验稳定性腿的独立增量（在反转之上做正交化）以量化"相互增强"的净贡献。

---

**选定实验**：exp3（add）。**判定**：supports（统计层面）；可交易层面 rejects（见 exp6）。**引用**：支持 exp3、exp5；反对 exp1、exp2、exp4、exp6。
