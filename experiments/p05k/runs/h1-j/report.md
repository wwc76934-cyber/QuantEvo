# 动态中证500：日内实体长度相对振幅的五日预测与交易联合检验

## 结论
联合命题被拒绝。主因子（exp1）的均值 Rank IC 未达到预注册门槛，NW t(10) 也未达到门槛，且中段与后段区间 IC 为负，交易回测在 0x/1x/2x 成本下超额均为负。虽然 partial、full 控制后 IC 为正且显著，挑战残差（exp3）也通过了附加门槛，但七项门槛中多项未过，按预注册规则整体拒绝。这是“未过门槛”，不是对总体零假设的统计拒绝。

## 机制与公式
经济假设：日内实体占振幅比例高（收盘接近最高、开盘接近最低）代表持续的日内买盘/知情吸筹；长影线短实体代表犹豫或吸收。预期近期平均实体占比高者未来五日收益更高，方向为正。

- body_t = |hfq_close_t − hfq_open_t|，range_t = hfq_high_t − hfq_low_t，ratio_t = body_t / range_t（range_t > 0，否则缺失）。
- 主因子 = ratio 的 5 日滚动均值（min_periods=5），信号在 t 日使用 t−4..t（含当日）的 ratio，无前视。预注册笔记中曾写 shift(1)，但实际提交并冻结的 exp1/exp3 代码未执行 shift，仅用当日及之前信息；报告以实际代码为准。
- ret5 = 复权收盘 / 5 日前复权收盘 − 1。
- 共同掩码：in_csi500=1 且 tradable=1，主因子有限且 ret5 有限，且当日至少 30 只。主因子与挑战变体使用完全相同的掩码与日期。
- 主变体（exp1）返回原始带符号主因子，不剔除 ret5 影响。
- 挑战变体（exp3）在共同掩码上对 [1, ret5] 做截面 OLS（含截距），返回残差。

## 样本与窗口
IC 样本 2010–2025，早/中/晚 = 2010–2016 / 2017–2021 / 2022–2025。目标为 t+1 复权开盘到 t+6 复权开盘的收益，可交易端点。回测为 TS-CSNet V2，2017–2025，双周 Top50，0x/1x/2x 成本。

## 七项门槛逐项核对
1. 主因子均值 Rank IC：未达门槛（exp1）。
2. 主因子 NW t(10)：未达门槛（exp1）。
3. 三段区间 IC 均为正：未通过——早段为正，中段与晚段为负（exp1）。
4. partial（size、industry、beta）IC 为正且 t≥2：通过（exp1）。
5. full（size、industry、low_turn60、vol10、ret5，不含 beta）IC 为正且 t≥2：通过（exp1）。
6. 1x 与 2x 年化超额均严格为正：未通过——0x、1x、2x 超额均为负（exp4）。
7. 挑战残差 mean_ic>0 且 NW t(10)≥2：通过（exp3）。

## 证据两面
有利证据：控制后 IC 显著为正（exp1 的 partial/full），挑战残差 IC 与 t 均过门槛（exp3），说明在剥离 ret5 线性影响后信号仍有一定截面预测力；早段 IC 强正。不利证据：主因子整体 IC 与 t 未过门槛，中晚段转负，回测毛超额（0x）已为负，费用并非负超额的唯一解释；换手极高（实际与隐含换手均高），成本进一步放大亏损。主因子与 vol10 正相关、与 low_turn60 负相关（即与高换手相关），与 ret5 相关性接近零，因此挑战残差与主因子接近但 IC 与 t 略有提升。

## 解释与局限
partial/full 的正 IC 是残差 Rank IC，不是组合风险中性化，也不是因果归因；beta 为滚动估计的暴露控制，不代表因果归因。挑战仅剔除 ret5 线性暴露，不能说明 ret5 解释了信号比例，也不代表独立。区间差异未做显著性检验，不能断言中晚段与早段差异显著。回测为历史样本内，选择偏差存在（预注册目标为主因子，未事后改符号或窗口）。未测试其他符号策略的盈利性。下一步可检验信号在高换手/高波动暴露下的条件表现及成本敏感度。


该行组的 corr 均为此实验输出的截面秩相关，low_turn60 取换手均值的负数。高低波动按市场日期划分。coverage 为比例，implied_turnover 仅为年化换手代理倍数。

| main · exp1 | 数值 |
|---|---:|
| mean_ic | 0.00481 |
| nw_t10 | 1.9333 |
| partial_ic | 0.0058 |
| partial_t | 3.6 |
| full_ic | 0.01058 |
| full_ctrl_t10 | 6.751 |
| early_ic | 0.02037 |
| mid_ic | -0.00406 |
| late_ic | -0.01143 |
| corr_ret5 | 0.0009 |
| corr_low_turn60 | -0.0438 |
| corr_vol10 | 0.1842 |
| corr_rolling_beta60 | 0.0967 |
| implied_turnover | 22.53 |
| days | 3880 |
| coverage | 0.9834 |
| causal_high_vol_ic | 0.00446 |
| causal_low_vol_ic | 0.00511 |
| corr_log_float_mv | -0.032 |
| corr_mom_230_20 | -0.0222 |
| prefix_max_abs_diff | 0.0 |
| prefix_na_mismatch_cells | 0 |


该行组的 corr 均为此实验输出的截面秩相关，low_turn60 取换手均值的负数。高低波动按市场日期划分。coverage 为比例，implied_turnover 仅为年化换手代理倍数。

| challenge · exp3 | 数值 |
|---|---:|
| mean_ic | 0.00641 |
| nw_t10 | 2.733 |
| partial_ic | 0.00753 |
| partial_t | 4.843 |
| full_ic | 0.01076 |
| full_ctrl_t10 | 6.887 |
| early_ic | 0.02389 |
| mid_ic | -0.00435 |
| late_ic | -0.01086 |
| corr_ret5 | -0.0269 |
| corr_low_turn60 | -0.0294 |
| corr_vol10 | 0.1567 |
| corr_rolling_beta60 | 0.0723 |
| implied_turnover | 22.56 |
| days | 3880 |
| coverage | 0.9834 |
| causal_high_vol_ic | 0.00572 |
| causal_low_vol_ic | 0.00698 |
| corr_log_float_mv | -0.0318 |
| corr_mom_230_20 | -0.0221 |
| prefix_max_abs_diff | 0.0 |
| prefix_na_mismatch_cells | 0 |


回测单独计量。turnover 为实际年化单边换手倍数。ann_return 是标准费率绝对年化收益，excess 是各档年化超额收益。beta 为事后估计。

| bt · exp4 | 数值 |
|---|---:|
| excess_0x | -4.7400% |
| excess_1x | -10.7000% |
| excess_2x | -16.3000% |
| turnover | 22.5305 |
| beta | 0.9855 |
| ir | -1.6078 |
| ann_return | -7.8000% |
| sharpe | -0.3568 |

## 分期统计
每个 t 值只检验对应时期内的日度 Rank IC 均值。期间差异未检验。

|实验|时期|天数|Rank IC|NW t(10)|
|---|---|---:|---:|---:|
|main · exp1|early_2010_2016|1700|0.02037|6.321|
|main · exp1|mid_2017_2021|1217|-0.00406|-1.056|
|main · exp1|late_2022_2025|963|-0.01143|-1.919|
|challenge · exp3|early_2010_2016|1700|0.02389|7.92|
|challenge · exp3|mid_2017_2021|1217|-0.00435|-1.21|
|challenge · exp3|late_2022_2025|963|-0.01086|-2.026|
