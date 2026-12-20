# 动态中证500：单位成交额价格变动幅度的截面信号检验

## 结论
预注册的主因子（exp1）**未通过**联合规则，联合命题被拒绝。主因子方向与预注册的正向假设相反：五日均值 Rank IC 为负、NW t 为负，三个子期 IC 均非正，partial IC 为负且显著，full IC 接近零且不显著，1x/2x 年化超额均为负。反证变体（exp2，剥离 ret5 线性影响）的 IC 与 NW t 转为正且显著，但它是残差化后的变体，不是预注册主因子，按选择政策不改变结论。组合回测（exp3）基于冻结的主因子，毛超额与净超额均为负。


该行组的 corr 均为此实验输出的截面秩相关，low_turn60 取换手均值的负数。高低波动按市场日期划分。coverage 为比例，implied_turnover 仅为年化换手代理倍数。

| main · exp1 | 数值 |
|---|---:|
| mean_ic | -0.02205 |
| nw_t10 | -5.2959 |
| partial_ic | -0.0277 |
| partial_t | -8.981 |
| full_ic | 0.0009 |
| full_ctrl_t10 | 0.643 |
| early_ic | -0.04616 |
| mid_ic | 0.00227 |
| late_ic | -0.01023 |
| corr_ret5 | 0.7795 |
| corr_low_turn60 | 0.0131 |
| corr_vol10 | 0.0703 |
| corr_rolling_beta60 | -0.0093 |
| implied_turnover | 20.93 |
| days | 3880 |
| coverage | 0.9999 |
| causal_high_vol_ic | -0.03095 |
| causal_low_vol_ic | -0.01469 |
| corr_log_float_mv | 0.0578 |
| corr_mom_230_20 | 0.0142 |
| prefix_max_abs_diff | 0.0 |
| prefix_na_mismatch_cells | 0 |



该行组的 corr 均为此实验输出的截面秩相关，low_turn60 取换手均值的负数。高低波动按市场日期划分。coverage 为比例，implied_turnover 仅为年化换手代理倍数。

| challenge · exp2 | 数值 |
|---|---:|
| mean_ic | 0.01472 |
| nw_t10 | 5.4075 |
| partial_ic | 0.009 |
| partial_t | 4.711 |
| full_ic | 0.00464 |
| full_ctrl_t10 | 3.242 |
| early_ic | 0.02222 |
| mid_ic | 0.00836 |
| late_ic | 0.00952 |
| corr_ret5 | 0.011 |
| corr_low_turn60 | -0.0048 |
| corr_vol10 | -0.0021 |
| corr_rolling_beta60 | 0.0015 |
| implied_turnover | 20.68 |
| days | 3880 |
| coverage | 0.9999 |
| causal_high_vol_ic | 0.01386 |
| causal_low_vol_ic | 0.01543 |
| corr_log_float_mv | 0.0139 |
| corr_mom_230_20 | 0.0263 |
| prefix_max_abs_diff | 0.0 |
| prefix_na_mismatch_cells | 0 |



回测单独计量。turnover 为实际年化单边换手倍数。ann_return 是标准费率绝对年化收益，excess 是各档年化超额收益。beta 为事后估计。

| bt · exp3 | 数值 |
|---|---:|
| excess_0x | -3.4400% |
| excess_1x | -9.0000% |
| excess_2x | -14.2500% |
| turnover | 20.6274 |
| beta | 0.8842 |
| ir | -0.9647 |
| ann_return | -6.0400% |
| sharpe | -0.2892 |


## 经济假设与方向
猜想：单位成交额对应的价格变动幅度大，意味着股票流动性差、价格冲击高，投资者要求流动性溢价，且该价格变动更可能由信息驱动而非流动性驱动，因此该因子应与未来收益正相关。方向在预注册中固定为**正向**，未在看到证据后翻转。

## 公式
- 主因子（exp1）：`r5(t)=hfq_close(t)/hfq_close(t-5)-1`；`amt5(t)=amount` 过去5日均值；`raw=r5/amt5`；在活跃截面上做 z-score（ddof=0）。不做缩尾、不翻符号。
- 反证（exp2）：在完全相同的公共有限掩码上，逐日对 `[1, ret5]` 做截面 OLS，返回残差。主因子本身不变。
- 目标：`hfq_open(t+6)/hfq_open(t+1)-1`，在可交易端点计算。

## 日期、样本与掩码
IC 样本 2010–2025；early 2010–2016、mid 2017–2021、late 2022–2025。活跃截面：`in_csi500==1` 且 `tradable==1`。公共有限掩码（主因子与反证共用，先于任何截面操作）：活跃、`hfq_close(t)` 与 `hfq_close(t-5)` 有限、`amount` 在 t-4..t 全部有限、`ret5` 有限；每日至少 30 个有效名称，否则该日置 NaN。无前向/后向填充。覆盖度与前缀检查为数据质量检查，不是经济门槛。

## 控制与增量性
partial IC 控制 size、industry、beta；full IC 控制 size、industry、low_turn60、vol10、ret5（不含 beta）。beta 为事后估计，不构成因果归因。主因子与 ret5 的截面秩相关很高，说明主因子与过去五日收益高度共线；反证剥离 ret5 线性影响后 IC 转正，但 OLS 只去除线性暴露，不保证秩相关消失，也不能说明收益由何种机制驱动或归因份额。

## 各规则逐条结果
- 预测（E1）：主因子 mean IC 为负、NW t 为负，未达正向阈值。
- 稳健性（E2）：early/mid/late 三期 IC 均非正（early 显著为负，mid 接近零，late 为负），不满足三期均为正。
- 增量性（E3）：partial IC 为负且显著，不满足正向且 t≥2。
- 增量性（E4）：full IC 接近零且不显著，不满足。
- 可交易性（E5）：1x 与 2x 年化超额均为负，不满足。
- 反证条件（E6）：exp2 的 mean IC 为正且 NW t≥2，满足该额外条件，但该条件针对的是残差化变体，主因子本身不满足预测与方向。
- 经济方向（E7）：主因子符号与预注册正向相反，不满足。
联合命题被拒绝；未达门槛不等于对总体零假设的统计拒绝。

## 组合与交易
exp3 使用冻结的主因子，2017–2025 双周 Top50。毛超额（0x）为负，1x/2x 净超额更负；不能仅凭费用解释负毛超额。实际年化单边换手与隐含换手代理需分别看待，二者均高。beta 接近 1，Sharpe 与 IR 为负。未测试的代码不做任何组合声明。

## 稳定性、风险与暴露
主因子与 ret5 高度相关，与 vol10、size、low_turn60 的相关性较弱；高/低市场波动分区的 IC 均为负。反证变体在三个子期均为正，且与各控制的相关性接近零，但这是残差化后的观察，不能推断机制或独立性。

## 选择偏差与局限
仅预注册 main 与 challenge 两个角色，始终选择 main，未尝试其他窗口、符号或公式。全部数据为历史样本内。IC 为截面秩相关，不等于可交易收益；反证结果不能作为替代选择。下一步可检验：在预注册方向下，对 ret5 正交化后的因子是否在样本外与成本后仍成立，以及换手约束下的组合表现。
