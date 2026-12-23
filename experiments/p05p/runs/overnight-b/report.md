# 截面预测与组合实施检验

**历史联合命题的判定为拒绝。** 这是对事前筛选条件的核对，不是总体零假设检验。

主项 exp1，同样本反证 exp2，主项回测 exp3。

## 七项事前条件

- 主项平均秩相关　未通过　main.mean_ic ≥ 百分之一

- 主项均值检验　未通过　main.nw_t10 ≥ 2

- 分期方向　未通过　main.early_ic > 0，main.mid_ic > 0，main.late_ic > 0

- 部分控制　未通过　main.partial_ic > 0，main.partial_t ≥ 2

- 完整控制　未通过　main.full_ic > 0，main.full_ctrl_t10 ≥ 2

- 交易成本　未通过　bt.excess_1x > 0，bt.excess_2x > 0

- 同样本反证　通过　challenge.mean_ic > 0，challenge.nw_t10 ≥ 2

## 可核对的方向与量纲

主项与负换手指标的相关为负，高分对应原始换手倾向为较高。

反证与负换手指标的相关为正，高分对应原始换手倾向为较低。

组合指标方向　beta（正），ir（负），sharpe（负），ann_return（负），excess_0x（负），excess_1x（负），excess_2x（负）。

信号评价期为 2010–25，回测为 2017–25 双周 Top50。部分控制包含规模、行业和 beta。完整控制包含规模、行业、负换手、波动与五日收益，不含 beta。两者只对信号取残差。

## 经济逻辑

隔夜跳空混合信息冲击与情绪溢价：近期平均向上跳空越强，乐观定价或越充分，随后五日相对收益或越低，故负平均跳空信号值越高，预期收益越高。竞争解释强调幅度：正负两侧的大跳空都伴随更高不确定性与注意力，未来或更差，温和区域反而占优。两者在大幅负向跳空上预测相反。

依据　exp1 main.mean_ic · exp2 challenge.mean_ic

## 方法与样本

方法上，构造十个交易日的平均隔夜跳空：主项取负值的截面平均秩，反证项取负的平均跳空绝对值的平均秩，均只做最外层排名；收益标签由评估器按开盘到开盘独立计算。该设计直接对应方向与幅度两种解释，保留同样本反证，但十日平均会混合正负跳空，重叠收益与停牌复权影响需谨慎。

依据　plan.signal · plan.challenge · plan.target

## 有利证据

实证结果偏向幅度解释。同样本下，反证项平均秩相关为正且方向检验强，早中晚三期一致，控制规模、行业、贝塔及换手、波动和短期反转后仍正向；主项平均相关略负，分期方向不齐，控制后转为显著负向，组合也未支持主项。可见近零平均跳空的股票相对占优，方向性反转缺乏稳健支持。

依据　exp1 main.mean_ic · exp1 main.nw_t10 · exp2 challenge.mean_ic · exp2 challenge.nw_t10

## 不利证据与权衡

反向证据来自主项：早期相关为正，中后期转负，方向不稳；控制规模、行业与贝塔后显著为负，未控制时近零，负向结果可能含风格残余，不能当作反向信号。反证项虽强，但与低波动、低换手同向，且只按平均跳空绝对值排序，无法区分两端尾部，故不能确认倒U型，也不能直接比较两者强弱。

依据　exp1 main.mean_ic · exp1 main.full_ctrl_t10 · exp2 challenge.mean_ic · exp3 bt.excess_1x

## 竞争解释与反证

竞争解释占优：它预测平均跳空越接近零，未来相对表现越好，反证项在控制层和子期同向；与低波动、低换手正相关，或反映低风险与交易平静溢价。但证据只支持幅度排序，不足以证明正负尾部对称或倒U型，主项未显示大幅负向跳空后反弹。竞争机制是更强候选，而非已证实的因果机制。

依据　exp1 main.mean_ic · exp2 challenge.mean_ic · exp2 challenge.nw_t10

## 稳定性与暴露

稳定性上，反证项在早中晚三期均正向，控制前后方向一致；主项仅早期略正，中后期转负，阶段差异明显。暴露上，主项与低换手负相关、与波动正相关，反证项与波动负相关、与低换手正相关，二者还与规模、贝塔和短期反转弱相关，说明信号并非独立于常见风格。

依据　exp1 main.early_ic · exp1 main.mid_ic · exp1 main.late_ic · exp1 main.partial_ic · exp1 main.full_ic · exp1 main.corr_low_turn60

## 组合与成本

实施层面，组合按主项选前五十只股票、双周调仓，基准为中证五百。零成本超额已为负，加入一倍交易成本后下降，两倍成本下更差，成本非主因，信号扣费前就未跑赢；换手偏高，贝塔略高于一，市场暴露偏强，信息比率与夏普均为负。未做反向测试，不能把差表现解读为反向策略可获利。

依据　exp3 bt.beta · exp3 bt.excess_0x · exp3 bt.excess_1x · exp3 bt.excess_2x · exp3 bt.ir · exp3 bt.sharpe · exp3 bt.turnover

## 局限与风险

十日平均跳空会把正负缺口抵消，压缩单日极端冲击；标签跨五日且窗口重叠，序列相关与换手削弱独立观测。样本只用可交易端点的复权开收盘，停牌、涨跌停、竞价滑点与幸存者偏差未处理，控制变量仍可能残留风格，行业和贝塔估计也有误差。结果不宜外推为因果或全市场可实施收益。

依据　exp1 main.days · exp3 bt.beta

## 下一步检验

后续应拆开正负跳空，加入二次项和分位数分组检验倒U型，并考察竞价、涨跌停与停牌条件；再用独立样本检验衰减，按容量与冲击成本重估净收益，把低波动、低换手等解释放入联合模型。只有预先登记检验通过，才能判断幅度机制是否有增量信息；当前结果仍是历史相关，非机制证明。

依据　exp2 challenge.mean_ic · exp3 bt.excess_2x

## 签名回执摘要


该行组的 corr 均为此实验输出的截面秩相关，low_turn60 取换手均值的负数。高低波动按市场日期划分。coverage 为比例，implied_turnover 仅为年化换手代理倍数。

| main · exp1 | 数值 |
|---|---:|
| mean_ic | -0.00324 |
| nw_t10 | -1.1709 |
| partial_ic | -0.00655 |
| partial_t | -3.479 |
| full_ic | -0.00806 |
| full_ctrl_t10 | -4.783 |
| early_ic | 0.00262 |
| mid_ic | -0.01171 |
| late_ic | -0.0029 |
| corr_ret5 | -0.1422 |
| corr_low_turn60 | -0.1274 |
| corr_vol10 | 0.0957 |
| corr_rolling_beta60 | 0.0272 |
| implied_turnover | 19.8 |
| days | 3880 |
| coverage | 0.9585 |
| causal_high_vol_ic | 0.0024 |
| causal_low_vol_ic | -0.00792 |
| corr_log_float_mv | -0.0227 |
| corr_mom_230_20 | 0.0142 |
| prefix_max_abs_diff | 0.0 |
| prefix_na_mismatch_cells | 0 |



该行组的 corr 均为此实验输出的截面秩相关，low_turn60 取换手均值的负数。高低波动按市场日期划分。coverage 为比例，implied_turnover 仅为年化换手代理倍数。

| challenge · exp2 | 数值 |
|---|---:|
| mean_ic | 0.02434 |
| nw_t10 | 8.8131 |
| partial_ic | 0.02044 |
| partial_t | 11.294 |
| full_ic | 0.01265 |
| full_ctrl_t10 | 8.845 |
| early_ic | 0.02166 |
| mid_ic | 0.02521 |
| late_ic | 0.02797 |
| corr_ret5 | 0.009 |
| corr_low_turn60 | 0.2082 |
| corr_vol10 | -0.3146 |
| corr_rolling_beta60 | -0.123 |
| implied_turnover | 22.3 |
| days | 3880 |
| coverage | 0.9585 |
| causal_high_vol_ic | 0.02092 |
| causal_low_vol_ic | 0.02717 |
| corr_log_float_mv | -0.0483 |
| corr_mom_230_20 | -0.0739 |
| prefix_max_abs_diff | 0.0 |
| prefix_na_mismatch_cells | 0 |



回测单独计量。turnover 为实际年化单边换手倍数。ann_return 是标准费率绝对年化收益，excess 是各档年化超额收益。beta 为事后估计。

| bt · exp3 | 数值 |
|---|---:|
| excess_0x | -8.8800% |
| excess_1x | -13.6900% |
| excess_2x | -18.2300% |
| turnover | 18.8412 |
| beta | 1.0526 |
| ir | -1.7041 |
| ann_return | -10.8800% |
| sharpe | -0.4604 |


## 封存方法

signed score = rank(-mean((hfq_open/lag(hfq_close,1)-1),10)) (11 rows)

signed score = rank(-abs(mean((hfq_open/lag(hfq_close,1)-1),10))) (11 rows)

close t information only. Adjusted open(t+6)/open(t+1)-1

CSI500 member and tradable (continuous), joint finite before cross section, floor 40

No imputation. Full rolling windows including endpoint, shifts use lagged input only.

Zero divisors, undefined transforms and constant correlations missing. No epsilon.

Higher predicts higher. ret simple, delta difference, log natural, positive lower clip at zero, std sample, corr Pearson, rank average percentile, neutral group demean. Float64 before arithmetic. For sum and mean accumulate each full window separately, oldest to newest in order, no running compensation. Divide once at the end for mean. P1 evaluates signed challenge separately. Intraday open to same close, overnight previous close to open.

组合为多头持仓，仅回测登记主项。

数据快照 d7b0290ee57f0481

主项源码 42cee8b8eadd4a28b197a6191692511c40d8c551e43c2d1477eada743ed3dc49

反证源码 5af3a878c79133e7459dc60a2684827841efab99bbe2e08f585b39b84ca72c5e

零成本超额已为负。

## 独立的 P1 反证判读

competition / positive / aligned。仅判读封存方向。未检验两项差异或相互增量，不能确认因果机制。七项历史筛选单独计分。

## 分期统计
每个 t 值只检验对应时期内的日度 Rank IC 均值。期间差异未检验。

|实验|时期|天数|Rank IC|NW t(10)|
|---|---|---:|---:|---:|
|main · exp1|early_2010_2016|1700|0.00262|0.701|
|main · exp1|mid_2017_2021|1217|-0.01171|-2.235|
|main · exp1|late_2022_2025|963|-0.0029|-0.487|
|challenge · exp2|early_2010_2016|1700|0.02166|5.987|
|challenge · exp2|mid_2017_2021|1217|0.02521|4.727|
|challenge · exp2|late_2022_2025|963|0.02797|4.589|
