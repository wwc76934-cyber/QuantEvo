# 动态中证500：个股上涨日频率的截面信号检验

## 结论
联合命题被拒绝。预注册的主因子（过去 60 个交易日中正收益日占比，滞后一日）在预测、增量、稳健、交易与反证各环节均未同时达标：主因子五日均值 Rank IC 为负且显著，三个子期 IC 全部为负，partial_ic 为负，挑战因子（剥离 ret5 线性影响）IC 仍为负且未达额外门槛，回测在 1x 与 2x 成本下年化超额为负。唯一有利证据是 full_ic 为正（在控制规模、行业、低换手、波动与 ret5 后），但其 t 值未达门槛，不足以支撑联合命题。这是"未通过联合筛选"，不是对总体零假设的统计拒绝。

## 机制、方向与公式
- 经济解释：反应不足/信息缓慢扩散（Hong–Stein–Stein；Da–Liu–Schaumburg "frog in a pan"）。价格路径持续为正、单日涨幅温和的股票关注度低，对利好反应不足，随后继续漂移。方向预注册为正：正收益日频率越高，未来五日收益越高。
- 主因子：日收益 r_t = hfq_close_t / hfq_close_{t-1} − 1（pct_change, fill_method=None）；I_t = 1{r_t > 0}；F = 过去 60 个交易日 I_t 的均值（min_periods=60），再 shift(1)，取值 [0,1]，方向 +1。
- 挑战因子：在同一日期、同一联合有限掩码上，对 F 做带截距的截面 OLS 仅对 ret5 回归，取残差。主因子保留原始带符号值，不剔除 ret5 影响。
- ret5 = hfq_close / hfq_close.shift(5) − 1；low_turn60 = −rolling(60).mean(turn)；vol10 = 日对数收益 rolling(10).std。
- 掩码：in_csi500==1 且 tradable==1，且 F、ret5 及全部控制变量（float_mv、industry_id、low_turn60、vol10、ret5）有限；主与挑战共用同一掩码、同日期、同缺失处理，无前向填充、无插补。窗口内至少 60 个有效日收益。

## 各规则逐项核对
- 预测：主因子 mean_ic 为负，NW t(10) 为负，未达正门槛。
- 分期稳健：early/mid/late 三个子期 IC 均为负，未达"全部为正"。
- 增量（partial，规模+行业+beta）：partial_ic 为负且 t 为负，未达正且 t≥2。
- 增量（full，规模+行业+low_turn60+vol10+ret5，无 beta）：full_ic 为正，但 t 未达 2；这是唯一有利的统计证据，不能单独挽救联合命题。
- 反证（挑战）：剥离 ret5 线性影响后 mean_ic 仍为负、NW t(10) 为负，额外条件（正 IC 且 t≥2）失败。主因子与 ret5 的截面秩相关为正（见渲染表），说明主因子部分与短期动量同向；OLS 残差化后与 ret5 的秩相关接近零，但 IC 仍为负，因此负向预测并非由 ret5 线性暴露造成，也不依赖短期反转。
- 交易：回测在 0x 成本下年化超额为正，但 1x 与 2x 下年化超额为负；规则要求 1x 与 2x 均严格为正，失败。注意 0x 毛超额为正而 1x 转负，说明成本敏感；但不能据此断言费用是唯一原因，因为毛超额本身很小且 IC 为负。

## 稳定性、暴露与风险
- 市场状态：causal_high_vol_ic 与 causal_low_vol_ic 均为负，高波动日期更负；这是按日期分组的市场波动状态，不是个股高低波动分组。
- 暴露：主因子与 low_turn60 秩相关为负，即与高换手正相关；与 vol10、ret5、log_float_mv、rolling_beta60、mom_230_20 均为正相关。挑战因子与 ret5 相关接近零，与 low_turn60 仍为负。OLS 只移除线性暴露，不保证秩相关为零，也不等于组合风险中性化。
- 换手：实际回测年化单边换手与信号隐含换手代理均为高换手，二者概念不同，不可混用；高换手放大了成本拖累。
- 回测为 2017–25 双周 Top50，beta 接近 1，Sharpe 与 IR 均低；所有数据为历史样本内。

## 选择偏差与局限
- 仅两个角色（main/challenge），始终选择预注册主因子，未尝试其他窗口或符号，避免事后挑选；但单一窗口、单一公式仍可能错过其他定义。
- 未做组合层面的风险中性化；partial/full IC 不是组合归因；beta 为事后估计，不构成因果归因。
- 结论限于本样本与规则；未通过门槛不等于统计上证明因子无效。

## 反证与下一步
- 反证：主因子 IC 负、分期负、partial 负、挑战负、1x/2x 超额负。
- 有利证据：full_ic 为正（t 未达标）、0x 毛超额为正。
- 下一步可检验：反转方向（负频率）是否在控制换手后有效，以及更长/更短窗口与不同市场状态下的稳健性；需重新预注册，不在本次结论内。


该行组的 corr 均为此实验输出的截面秩相关，low_turn60 取换手均值的负数。高低波动按市场日期划分。coverage 为比例，implied_turnover 仅为年化换手代理倍数。

| main · exp1 | 数值 |
|---|---:|
| mean_ic | -0.01278 |
| nw_t10 | -3.0529 |
| partial_ic | -0.00832 |
| partial_t | -3.15 |
| full_ic | 0.00452 |
| full_ctrl_t10 | 1.791 |
| early_ic | -0.01382 |
| mid_ic | -0.01055 |
| late_ic | -0.0138 |
| corr_ret5 | 0.1206 |
| corr_low_turn60 | -0.2032 |
| corr_vol10 | 0.2065 |
| corr_rolling_beta60 | 0.0946 |
| implied_turnover | 10.13 |
| days | 3860 |
| coverage | 0.8385 |
| causal_high_vol_ic | -0.01898 |
| causal_low_vol_ic | -0.0076 |
| corr_log_float_mv | 0.1089 |
| corr_mom_230_20 | 0.2093 |
| prefix_max_abs_diff | 0.0 |
| prefix_na_mismatch_cells | 0 |


该行组的 corr 均为此实验输出的截面秩相关，low_turn60 取换手均值的负数。高低波动按市场日期划分。coverage 为比例，implied_turnover 仅为年化换手代理倍数。

| challenge · exp3 | 数值 |
|---|---:|
| mean_ic | -0.00659 |
| nw_t10 | -1.6372 |
| partial_ic | -0.00296 |
| partial_t | -1.155 |
| full_ic | 0.00523 |
| full_ctrl_t10 | 2.088 |
| early_ic | -0.0023 |
| mid_ic | -0.00949 |
| late_ic | -0.01041 |
| corr_ret5 | 0.0008 |
| corr_low_turn60 | -0.1999 |
| corr_vol10 | 0.1877 |
| corr_rolling_beta60 | 0.0944 |
| implied_turnover | 10.9 |
| days | 3860 |
| coverage | 0.8385 |
| causal_high_vol_ic | -0.01105 |
| causal_low_vol_ic | -0.00286 |
| corr_log_float_mv | 0.0941 |
| corr_mom_230_20 | 0.2008 |
| prefix_max_abs_diff | 0.0 |
| prefix_na_mismatch_cells | 0 |


回测单独计量。turnover 为实际年化单边换手倍数。ann_return 是标准费率绝对年化收益，excess 是各档年化超额收益。beta 为事后估计。

| bt · exp4 | 数值 |
|---|---:|
| excess_0x | 0.6800% |
| excess_1x | -2.2100% |
| excess_2x | -4.9900% |
| turnover | 10.0598 |
| beta | 1.0186 |
| ir | -0.171 |
| ann_return | 0.9700% |
| sharpe | 0.0411 |

