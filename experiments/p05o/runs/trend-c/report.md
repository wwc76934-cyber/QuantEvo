# 截面预测与组合实施检验

**历史联合命题的判定为拒绝。** 这是对事前筛选条件的核对，不是总体零假设检验。

主项 exp1，同样本反证 exp2，主项回测 exp3。

## 七项事前条件

- 主项平均秩相关　未通过　main.mean_ic ≥ 百分之一

- 主项均值检验　未通过　main.nw_t10 ≥ 2

- 分期方向　未通过　main.early_ic > 0，main.mid_ic > 0，main.late_ic > 0

- 部分控制　通过　main.partial_ic > 0，main.partial_t ≥ 2

- 完整控制　通过　main.full_ic > 0，main.full_ctrl_t10 ≥ 2

- 交易成本　未通过　bt.excess_1x > 0，bt.excess_2x > 0

- 同样本反证　通过　challenge.mean_ic > 0，challenge.nw_t10 ≥ 2

## 可核对的方向与量纲

主项与负换手指标的相关为负，高分对应原始换手倾向为较高。

反证与负换手指标的相关为正，高分对应原始换手倾向为较低。

组合指标方向　beta（正），ir（负），sharpe（负），ann_return（负），excess_0x（负），excess_1x（负），excess_2x（负）。

信号评价期为 2010–25，回测为 2017–25 双周 Top50。部分控制包含规模、行业和 beta。完整控制包含规模、行业、负换手、波动与五日收益，不含 beta。两者只对信号取残差。

## 经济逻辑

假设近期价格路径越平滑、方向性越强，信息扩散越渐进，未来五日相对收益越高。以二十日平均绝对日收益除以日收益样本标准差度量路径效率，高值代表低噪声的趋势推进，低值代表噪声交易与微观结构反转，故预期效率与前瞻收益正相关。

依据　exp1 main.mean_ic · exp2 challenge.mean_ic

## 方法与样本

主项为二十日路径效率的截面平均秩，反证为带符号漂移强度的负绝对值，二者共用同一活跃样本与同一前瞻标签。设计上只依赖调整收盘价，避免前视与未来可得性掩码；局限在于效率与波动率机械相关，且仅用收盘价刻画路径，未纳入日内高低区间信息。

依据　plan.signal · plan.challenge · plan.target

## 有利证据

主项平均秩相关为正但幅度很小，均值检验未达门槛，分期方向不一致，早期为正而中期转负、晚期微弱为正。部分控制后仍为正且显著，完整控制后系数下降但仍显著，说明效率信号在控制规模、行业、换手、波动与短期反转后仍有残余解释力。

依据　exp1 main.mean_ic · exp1 main.nw_t10 · exp2 challenge.mean_ic · exp2 challenge.nw_t10

## 不利证据与权衡

反证项表现明显更强：带符号漂移强度的平均秩相关约为主项三倍，均值检验远高于门槛，三期均为正。这直接支持非单调竞争解释，即方向性漂移而非无符号效率才是信息载体，主项的正向证据因此被削弱。

依据　exp1 main.mean_ic · exp1 main.full_ctrl_t10 · exp2 challenge.mean_ic · exp3 bt.excess_1x

## 竞争解释与反证

权衡两种解释，反证在统计强度与分期一致性上全面占优，且完整控制后其系数大幅衰减，提示漂移强度部分被波动与短期反转吸收。主项虽在完整控制后仍显著，但均值检验与分期方向均未过关，故更倾向认为效率本身并非独立信息源。

依据　exp1 main.mean_ic · exp2 challenge.mean_ic · exp2 challenge.nw_t10

## 稳定性与暴露

分期看主项早期为正、中期转负、晚期微弱为正，方向不稳定；反证三期皆正且早期最强，随时间衰减。暴露方面主项与波动率负相关、与滚动贝塔正相关，与换手和规模相关性很弱，说明其截面排序主要沿低波动维度展开。

依据　exp1 main.early_ic · exp1 main.mid_ic · exp1 main.late_ic · exp1 main.partial_ic · exp1 main.full_ic · exp1 main.corr_low_turn60

## 组合与成本

多头前五十、双周调仓的组合在零成本下已跑输基准，一倍与两倍成本下超额进一步为负，年化收益与夏普均为负，信息比率约负一点四。组合贝塔接近一，未做中性化，因此负超额不能简单归因于成本，选股方向本身即不利。

依据　exp3 bt.beta · exp3 bt.excess_0x · exp3 bt.excess_1x · exp3 bt.excess_2x · exp3 bt.ir · exp3 bt.sharpe · exp3 bt.turnover

## 局限与风险

样本覆盖约三千八百个交易日，覆盖率完整，但仅限中证五百动态成分，结论外推需谨慎。效率度量对窗口长度与波动估计敏感，且未区分趋势与横盘两种高值来源，这恰是竞争解释所指出的识别弱点，历史检验不能证明因果。

依据　exp1 main.days · exp3 bt.beta

## 下一步检验

后续应把带符号漂移强度作为主候选，检验其在完整控制后的增量是否稳健，并考察不同窗口与波动估计下的敏感性；同时可尝试把效率与漂移联合建模，检验二者是否存在交互而非替代关系，并补充行业中性组合以分离贝塔暴露。

依据　exp2 challenge.mean_ic · exp3 bt.excess_2x

## 签名回执摘要


该行组的 corr 均为此实验输出的截面秩相关，low_turn60 取换手均值的负数。高低波动按市场日期划分。coverage 为比例，implied_turnover 仅为年化换手代理倍数。

| main · exp1 | 数值 |
|---|---:|
| mean_ic | 0.00516 |
| nw_t10 | 1.8444 |
| partial_ic | 0.00616 |
| partial_t | 3.108 |
| full_ic | 0.00452 |
| full_ctrl_t10 | 2.507 |
| early_ic | 0.01368 |
| mid_ic | -0.00379 |
| late_ic | 0.00144 |
| corr_ret5 | -0.0138 |
| corr_low_turn60 | -0.0446 |
| corr_vol10 | -0.0792 |
| corr_rolling_beta60 | 0.0501 |
| implied_turnover | 18.39 |
| days | 3880 |
| coverage | 1.0 |
| causal_high_vol_ic | -0.00073 |
| causal_low_vol_ic | 0.01003 |
| corr_log_float_mv | 0.0097 |
| corr_mom_230_20 | 0.0286 |
| prefix_max_abs_diff | 0.0 |
| prefix_na_mismatch_cells | 0 |



该行组的 corr 均为此实验输出的截面秩相关，low_turn60 取换手均值的负数。高低波动按市场日期划分。coverage 为比例，implied_turnover 仅为年化换手代理倍数。

| challenge · exp2 | 数值 |
|---|---:|
| mean_ic | 0.01505 |
| nw_t10 | 4.0073 |
| partial_ic | 0.01117 |
| partial_t | 3.911 |
| full_ic | 0.0025 |
| full_ctrl_t10 | 1.046 |
| early_ic | 0.02142 |
| mid_ic | 0.01443 |
| late_ic | 0.00457 |
| corr_ret5 | -0.0431 |
| corr_low_turn60 | 0.0211 |
| corr_vol10 | -0.0329 |
| corr_rolling_beta60 | 0.0098 |
| implied_turnover | 22.41 |
| days | 3880 |
| coverage | 1.0 |
| causal_high_vol_ic | 0.01231 |
| causal_low_vol_ic | 0.01731 |
| corr_log_float_mv | -0.0065 |
| corr_mom_230_20 | 0.0153 |
| prefix_max_abs_diff | 0.0 |
| prefix_na_mismatch_cells | 0 |



回测单独计量。turnover 为实际年化单边换手倍数。ann_return 是标准费率绝对年化收益，excess 是各档年化超额收益。beta 为事后估计。

| bt · exp3 | 数值 |
|---|---:|
| excess_0x | -4.7300% |
| excess_1x | -9.4000% |
| excess_2x | -13.7600% |
| turnover | 17.3262 |
| beta | 0.9563 |
| ir | -1.376 |
| ann_return | -6.4600% |
| sharpe | -0.3027 |


## 封存方法

signed score = rank(mean(abs(ret(hfq_close,1)),20)/std(ret(hfq_close,1),20)) (21 rows)

signed score = rank(-abs(mean(ret(hfq_close,1),20)/std(ret(hfq_close,1),20))) (21 rows)

close t information only. Adjusted open(t+6)/open(t+1)-1

CSI500 member and tradable (current), joint finite before cross section, floor 40

No imputation. Full rolling windows including endpoint, shifts use lagged input only.

Zero divisors, undefined transforms and constant correlations missing. No epsilon.

Higher predicts higher. ret simple, delta difference, log natural, positive lower clip at zero, std sample, corr Pearson, rank average percentile, neutral group demean.

组合为多头持仓，仅回测登记主项。

数据快照 d7b0290ee57f0481

主项源码 007df6920e2af29d24dee25f91d3f53928c8cd574c128d16ff6da51a07684a09

反证源码 4f299a12ef89a3107fb1706669607c4e264aa19db13b3eb8f47e5b546008aa60

零成本超额已为负。

## 分期统计
每个 t 值只检验对应时期内的日度 Rank IC 均值。期间差异未检验。

|实验|时期|天数|Rank IC|NW t(10)|
|---|---|---:|---:|---:|
|main · exp1|early_2010_2016|1700|0.01368|3.39|
|main · exp1|mid_2017_2021|1217|-0.00379|-0.803|
|main · exp1|late_2022_2025|963|0.00144|0.233|
|challenge · exp2|early_2010_2016|1700|0.02142|3.495|
|challenge · exp2|mid_2017_2021|1217|0.01443|2.324|
|challenge · exp2|late_2022_2025|963|0.00457|0.659|
