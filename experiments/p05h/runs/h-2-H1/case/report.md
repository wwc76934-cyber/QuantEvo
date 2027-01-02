# 中证500 截面预测研究报告：路径形态质量因子（H2）

## 核心结论
预注册假设 H1（现金流支撑的盈利质量漂移）被**证伪**：RankIC = {{exp3.mean_ic}}，NW t(10) = {{exp3.nw_t10}}，
子区间符号翻转（early {{exp3.early_ic}} / mid {{exp3.mid_ic}} / late {{exp3.late_ic}}）。
转向 H2「路径形态质量」后，因子在统计上显著：RankIC = {{exp11.mean_ic}}，NW t(10) = {{exp11.nw_t10}}，
partial_ic = {{exp11.partial_ic}}（t = {{exp11.partial_t}}），full_ic = {{exp11.full_ic}}（t = {{exp11.full_ctrl_t10}}）。
但计入换手与交易成本后**无法实施**：匹配回测 1x 费率年化超额 = {{exp12.excess_1x}}，
2x 费率 = {{exp12.excess_2x}}，0x 费率 = {{exp12.excess_0x}}，年化单边换手 = {{exp12.turnover}}，
Beta = {{exp12.beta}}，IR = {{exp12.ir}}，年化收益 = {{exp12.ann_return}}。
最终判定 **inconclusive**：信号真实存在，但成本门槛将其否决。

## 假设与经济机制
**H2.** 过去 20 日对数价格趋势的「干净程度」（趋势斜率绝对值 / 残差噪声）、成交量稳定性
与日内效率高的股票，未来 5 日收益更高。
**机制.** 知情交易者为降低冲击成本分多日缓慢建仓，形成低噪声的单边漂移；噪声交易者的
高频换手制造高噪声、随后均值回复的路径。因此路径形状（而非水平）携带信息。

## 数据与范围
动态中证500 面板（2009-2025），仅使用 `hfq_close/hfq_high/hfq_low/volume`，严格因果
（20 日滚动窗口，无未来位移、无全样本标准化），掩码至 `in_csi500==1 & tradable==1`。
IC 为 5 日前瞻，样本 2010-2025（{{exp11.days}} 个交易日，覆盖率 {{exp11.coverage}}）；
子区间 2010-16 / 2017-21 / 2022-25。

## 因子公式
每个交易日、每只股票（20 日窗口，`t` 为去均值时间索引）：
- `slope = Σ t·log(P) / Σ t²`，`noise = std(log P)`，`SNR = |slope| / noise`，`signed_snr = sign(slope)·SNR`
- `quiet = -std(log volume)`
- `eff = mean(|r| / ((high-low)/close))`
- 因子 = 三者截面 z-score（截尾 ±4）等权平均，掩码至有效可交易域。

## 实验设计与匹配对照
- **exp3 (main, H1)**：基本面质量复合因子 → 证伪（IC {{exp3.mean_ic}}，t {{exp3.nw_t10}}）。
- **exp6 (main, H2)**：路径形态复合因子 → 通过标准 1-3（IC {{exp6.mean_ic}}，t {{exp6.nw_t10}}）。
- **exp7 (legA, 纯 20 日趋势)**：IC {{exp7.mean_ic}}，t {{exp7.nw_t10}} → 中证500 短期趋势是**反转**。
- **exp8 (legB, 纯低波)**：IC {{exp8.mean_ic}}，t {{exp8.nw_t10}}，但 full_ic 仅 {{exp8.full_ic}}（t {{exp8.full_ctrl_t10}}）→ 被标准控制变量完全吸收，非增量。
- **exp9 (add, 无符号 SNR)**：IC {{exp9.mean_ic}}，t {{exp9.nw_t10}} → 无方向的「形态」本身无效，方向是关键。
- **exp10 / exp11 (challenge)**：signed SNR 与完整复合因子，IC {{exp11.mean_ic}}，t {{exp11.nw_t10}}。

## 增量证据与风险暴露
partial_ic（控制 size/industry/beta）= {{exp11.partial_ic}}（t = {{exp11.partial_t}}）；
full_ic（控制 size/industry/low_turn60/vol10/ret5，**不含 beta**）= {{exp11.full_ic}}（t = {{exp11.full_ctrl_t10}}）。
与基线相关性温和：ret5 {{exp11.corr_ret5}}、vol10 {{exp11.corr_vol10}}、low_turn60 {{exp11.corr_low_turn60}}、
mom_230_20 {{exp11.corr_mom_230_20}}、log_float_mv {{exp11.corr_log_float_mv}}、rolling_beta60 {{exp11.corr_rolling_beta60}}。
注意 full_ic 未控制 beta，不能推断对 beta 中性。

## 期间稳定性与不确定性
子区间 IC：2010-16 = {{exp11.early_ic}}，2017-21 = {{exp11.mid_ic}}，2022-25 = {{exp11.late_ic}}，
均为正但中段显著衰减。因果波动率分层：低波区间 IC {{exp11.causal_low_vol_ic}} vs 高波区间 {{exp11.causal_high_vol_ic}}，
效应集中于平静市场。前缀因果检验通过（最大差异 {{exp11.prefix_max_abs_diff}}，NA 不匹配 {{exp11.prefix_na_mismatch_cells}}）。

## 组合回测、换手与成本
TS-CSNet V2 双周 Top50（2017-2025）：0x 费率超额 {{exp12.excess_0x}}，1x 费率 {{exp12.excess_1x}}，
2x 费率 {{exp12.excess_2x}}；年化收益 {{exp12.ann_return}}，IR {{exp12.ir}}，Sharpe {{exp12.sharpe}}，
Beta {{exp12.beta}}，年化单边换手 {{exp12.turnover}}。
**成本归因**：0x 到 1x 的超额损失约 5 个百分点，完全由 {{exp12.turnover}} 的年换手解释；信号强度不足以覆盖成本。

## 证伪与结论
- H1 证伪：IC 近零、子区间符号翻转（标准 1、3 不通过）。
- H2 统计上成立但**经济上被证伪**（标准 4：1x 费率超额 < 0）。
- 匹配对照显示：低波（legB）非增量、纯趋势（legA）为负、无符号形态（add）为零，
  说明 H2 的边际信息来自「方向 × 干净度」的交互，而非任何单一已知风格。

## 局限与下一步
单一市场（中证500）、仅 5 日持有期、无日内执行模拟；{{exp12.turnover}} 的换手远超可行预算。
下一步：延长窗口/信号平滑以降低换手，或在更宽股票池检验；本预算内未及测试。
