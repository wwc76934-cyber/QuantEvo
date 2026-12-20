# 研究结论：拒绝联合命题（主信号 exp1，挑战 exp2，组合 exp3）

## 答案
按封存联合规则，联合命题被**拒绝**。主信号 exp1 自身门槛全部满足（IC、NW t、三期符号、partial、full 均达标）；挑战 exp2 按封存规则（整体 mean_ic 为正且 NW t 达标）也满足；但组合 exp3 的 0x、1x、2x 年化超额均非严格正，组合门槛失败。因此“该公式同时满足全部历史筛选与实现条件”不成立。这是对联合命题的拒绝，不是对总体零假设的统计拒绝。

## 机制与公式
经济假设：短期换手冲击（近 5 日均换手相对 60 日均换手的偏离）反映流动性需求压力，压力衰减时高冲击股票未来一周跑输。主信号取负号，使高信号对应低换手冲击。
- s_turn5 = turn 的 5 日滚动均值（min_periods=3）；s_turn60 = 60 日滚动均值（min_periods=40）；shock = s_turn5/s_turn60 − 1（基线 ≤0 或缺失为 NaN）；signal = −shock。
- 仅用当日及以前数据，纯日频市场字段，无会计字段。
- 挑战 exp2：将主信号对 size、行业哑变量、low_turn60、vol10、ret5 做截面 OLS（含截距）取残差；缺失控制量按当日截面中位数填补以保持与主信号相同样本；行业缺失并入单独哑变量。残差整体 IC 为正且 NW t 达标，按挑战规则通过；但晚期 IC 为负（NW t 为负），是反向证据。残差检验不能做因果归因，也不能量化 ret5 解释的比例。

## 样本、窗口与对照
动态 CSI500 且 tradable 的当日活跃截面，主与挑战共用同一掩码与历史；IC 2010–2025，早/中/晚三段；回测 2017–2025 双周 Top50（TS-CSNet V2）。partial 控制 size、行业与 beta；full 控制 size、行业、low_turn60、vol10、ret5（不含 beta）。两者都是 Rank IC 残差检验，不是组合风险中性化。exp1 与 exp2 各自报告自己的 partial/full 指标，控制集相同，数值不同。

## 逐条规则
- 主 IC 与 NW t：达标（exp1）。
- 主三期符号：早、中、晚均为正（exp1）。
- exp1 的 partial（size、行业、beta）与 full（size、行业、low_turn60、vol10、ret5，不含 beta）：均为正且 t 达标（exp1）。
- 组合 0x 毛超额、1x 与 2x 净超额：均非严格正（exp3），组合门槛失败；0x 毛超额为负是关键反证。
- 挑战：封存规则只要求挑战整体 mean_ic 为正且 NW t 达标，exp2 满足（exp2）；该规则不要求挑战三期均正。exp2 的晚期 IC 为负（NW t 为负），作为反向证据记录，不改变挑战门槛判定。

## 稳定性、风险与暴露
主信号在早中晚三段均正，高波动市场分组 IC 高于低波动分组；与 ret5、vol10 呈负相关（与低换手负相关意味着关联高换手），与规模、beta 相关较弱。挑战残差与 ret5、vol10 的相关转为正，晚期 IC 转负，提示信号在近期样本中可能被反转/波动结构主导（假设性解释，非因果）。回测 beta 接近市场，年化收益与 Sharpe 为负，IR 为负。

## 毛收益与净收益、换手
exp3 在 0x 成本下毛超额已为负，因此不能把负毛超额归因于费用；1x、2x 成本下进一步恶化。实际年化单边换手与隐含换手代理均为高值，二者不同，均非信号代理。高换手与负毛超额并存，说明组合层面未实现 IC 所暗示的收益，可能源于 Top50 双周构建与信号衰减的交互（0x 下无成本，故成本不能解释毛超额为负）。

## 选择偏差与局限
主信号为封存前选定，挑战为预设判别对照，未做结果后搜索；但全部为历史样本内，存在多重检验与样本内选择风险。IC 显著不等于可交易；残差 IC 消失与否不能度量 ret5 的解释份额；不能从残差或符号推断其他策略盈利。

## 反证与下一步
反证：exp3 毛/净超额均负；exp2 晚期 IC 为负。下一步：检验组合构建（权重、持有期、行业中性化）与信号衰减，并做样本外滚动验证；上述均为未测试设想。


该行组的 corr 均为此实验输出的截面秩相关，low_turn60 取换手均值的负数。高低波动按市场日期划分。coverage 为比例，implied_turnover 仅为年化换手代理倍数。

| main · exp1 | 数值 |
|---|---:|
| mean_ic | 0.02785 |
| nw_t10 | 7.2065 |
| partial_ic | 0.02513 |
| partial_t | 9.471 |
| full_ic | 0.01216 |
| full_ctrl_t10 | 5.369 |
| early_ic | 0.02946 |
| mid_ic | 0.02528 |
| late_ic | 0.02825 |
| corr_ret5 | -0.2638 |
| corr_low_turn60 | -0.0969 |
| corr_vol10 | -0.3341 |
| corr_rolling_beta60 | 0.0469 |
| implied_turnover | 15.99 |
| days | 3880 |
| coverage | 0.9869 |
| causal_high_vol_ic | 0.03901 |
| causal_low_vol_ic | 0.01861 |
| corr_log_float_mv | -0.042 |
| corr_mom_230_20 | 0.0736 |
| prefix_max_abs_diff | 0.0 |
| prefix_na_mismatch_cells | 0 |


该行组的 corr 均为此实验输出的截面秩相关，low_turn60 取换手均值的负数。高低波动按市场日期划分。coverage 为比例，implied_turnover 仅为年化换手代理倍数。

| challenge · exp2 | 数值 |
|---|---:|
| mean_ic | 0.00895 |
| nw_t10 | 3.8696 |
| partial_ic | 0.00924 |
| partial_t | 4.467 |
| full_ic | 0.01479 |
| full_ctrl_t10 | 6.994 |
| early_ic | 0.01221 |
| mid_ic | 0.01288 |
| late_ic | -0.00178 |
| corr_ret5 | 0.0359 |
| corr_low_turn60 | -0.0903 |
| corr_vol10 | 0.0979 |
| corr_rolling_beta60 | 0.1251 |
| implied_turnover | 18.0 |
| days | 3880 |
| coverage | 0.9869 |
| causal_high_vol_ic | 0.01352 |
| causal_low_vol_ic | 0.00517 |
| corr_log_float_mv | 0.0001 |
| corr_mom_230_20 | 0.0784 |
| prefix_max_abs_diff | 0.0 |
| prefix_na_mismatch_cells | 0 |


回测单独计量。turnover 为实际年化单边换手倍数。ann_return 是标准费率绝对年化收益，excess 是各档年化超额收益。beta 为事后估计。

| bt · exp3 | 数值 |
|---|---:|
| excess_0x | -1.0600% |
| excess_1x | -5.3700% |
| excess_2x | -9.4900% |
| turnover | 15.5159 |
| beta | 0.9687 |
| ir | -0.6333 |
| ann_return | -2.2900% |
| sharpe | -0.1041 |

## 分期统计
每个 t 值只检验对应时期内的日度 Rank IC 均值。期间差异未检验。

|实验|时期|天数|Rank IC|NW t(10)|
|---|---|---:|---:|---:|
|main · exp1|early_2010_2016|1700|0.02946|5.19|
|main · exp1|mid_2017_2021|1217|0.02528|3.656|
|main · exp1|late_2022_2025|963|0.02825|3.494|
|challenge · exp2|early_2010_2016|1700|0.01221|3.365|
|challenge · exp2|mid_2017_2021|1217|0.01288|3.514|
|challenge · exp2|late_2022_2025|963|-0.00178|-0.377|
