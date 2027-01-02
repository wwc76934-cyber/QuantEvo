# 筹码换手摩擦比值的换手率与费后衰减检验（P05-T E_T-1.0 结构化研究报告）

> **研究问题**：在动态中证500成分股中，中期累计换手率与绝对价格变动幅度之比在不同平滑窗口下的换手率与费后净超额变化如何？请明确量化 0x→1x 成本拖累并检验是否可覆盖交易成本。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`rank(safe_div(rolling_sum(turn, 60), rolling_sum(abs(ret(hfq_close, 1)), 60)))`
- **反证表达式**：`rank(-safe_div(rolling_sum(turn, 60), rolling_sum(abs(ret(hfq_close, 1)), 60)))`
- **回看窗口 / 最小截面 / 成员口径**：主 61 / 反证 61 / 联合 61 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | -9.31% |
| `bt.beta` | 1.13220 |
| `bt.excess_0x` | -11.52% |
| `bt.excess_1x` | -12.48% |
| `bt.excess_2x` | -13.44% |
| `bt.ir` | -1.37240 |
| `bt.sharpe` | -0.36680 |
| `bt.turnover` | 3.69110 |
| `challenge.causal_high_vol_ic` | 0.03089 |
| `challenge.causal_low_vol_ic` | 0.03540 |
| `challenge.corr_log_float_mv` | 0.19780 |
| `challenge.corr_low_turn60` | 0.88430 |
| `challenge.corr_mom_230_20` | -0.09750 |
| `challenge.corr_ret5` | 0.02910 |
| `challenge.corr_rolling_beta60` | -0.31520 |
| `challenge.corr_vol10` | -0.21300 |
| `challenge.coverage` | 0.98310 |
| `challenge.daily_rank_autocorr` | 0.99930 |
| `challenge.days` | 711.00000 |
| `challenge.implied_turnover` | 0.28000 |
| `challenge.mean_ic` | 0.03446 |
| `challenge.nw_t10` | 3.71460 |
| `main.causal_high_vol_ic` | -0.03089 |
| `main.causal_low_vol_ic` | -0.03540 |
| `main.corr_log_float_mv` | -0.19780 |
| `main.corr_low_turn60` | -0.88430 |
| `main.corr_mom_230_20` | 0.09750 |
| `main.corr_ret5` | -0.02910 |
| `main.corr_rolling_beta60` | 0.31520 |
| `main.corr_vol10` | 0.21300 |
| `main.coverage` | 0.98310 |
| `main.daily_rank_autocorr` | 0.99930 |
| `main.days` | 711.00000 |
| `main.full_ctrl_t10` | 0.35900 |
| `main.full_ic` | 0.00163 |
| `main.implied_turnover` | 0.28000 |
| `main.mean_ic` | -0.03446 |
| `main.nw_t10` | -3.71460 |
| `main.partial_ic` | -0.02526 |
| `main.partial_t` | -4.70000 |

### 事前联合筛选门禁（程序核对）

- **主项平均秩相关 >= 0.01**：未通过
- **主项 NW t(10) >= 2.0**：未通过
- **分期方向一致为正**：未通过
- **部分控制残差 IC > 0 且 t >= 2**：未通过
- **完整控制残差 IC > 0 且 t >= 2**：未通过
- **1x 与 2x 交易成本下超额均为正**：未通过
- **历史第7项对照参考(反证显著为正，不替代反证语义)**：通过

## 二、结构化研究论断与经济分析

### 核心经济假设

- **[c1]**（置信度：`medium`）换手率价格弹性（中期累计换手率与绝对价格变动幅度之比）越高，代表单位价格波动消耗的换手强度越高、筹码交换过度，未来5日收益偏低；弹性越低则筹码越稳定，未来5日收益偏高。将平滑窗口由20日拉长至60日可降低日度抖动与低换手风格重叠，从而在控制换手后保留可交易的负向预测力。
  - 依据：`main.mean_ic`、`main.full_ic`、`main.nw_t10` · 适用范围：动态中证500成分股，60日窗口，验证期2020-01-16至2022-12-21 · 边界限制：该假设在完整控制后未获数据支持，且与低换手因子高度重叠，窗口拉长的增量价值未被证实。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项（60日换手率价格弹性）在验证期呈现显著为负的平均秩相关，NW t统计量显著为负，且2020-2021与2022两个子期方向一致为负；反证项（取负方向）的平均秩相关与NW t统计量显著为正，方向语义对齐。
  - 依据：`main.mean_ic`、`main.nw_t10`、`challenge.mean_ic`、`challenge.nw_t10` · 适用范围：验证期全样本与两个子期 · 边界限制：仅反映秩相关方向与显著性，不代表可交易收益；主项IC绝对值低于历史门禁阈值。
- **[c3]**（置信度：`high`）在完整控制变量回归后，主项残差IC接近于零且NW t统计量不显著，部分控制残差IC虽为负但方向与主项一致；主项与低换手60日因子的相关性绝对值很高，与波动率、滚动贝塔等因子也存在中等相关性。
  - 依据：`main.full_ic`、`main.full_ctrl_t10`、`main.partial_ic`、`main.partial_t`、`main.corr_low_turn60`、`main.corr_vol10`、`main.corr_rolling_beta60` · 适用范围：验证期全样本 · 边界限制：完整控制后预测力基本消失，提示主项信号可能被低换手等既有因子吸收。
- **[c4]**（置信度：`high`）回测层面，主项在0x、1x、2x交易成本下的费后净超额均为负，年化收益为负，IR与Sharpe为负，换手率处于较高水平；0x到1x的成本拖累使净超额进一步下降，1x到2x继续下降，且各成本档位下均未实现正超额。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.ann_return`、`bt.ir`、`bt.sharpe`、`bt.turnover`、`bt.beta` · 适用范围：验证期回测，76次调仓 · 边界限制：回测结果基于历史模拟，未考虑冲击成本非线性与容量约束；负超额意味着无法覆盖交易成本。

### 竞争解释与反证分析

- **[c5]**（置信度：`medium`）主项与低换手60日因子的高相关提示一种竞争性解释：其负向预测力可能部分来自低换手/筹码稳定这一既有风格暴露，而非换手率价格弹性本身的独立信息；完整控制后残差IC不显著与这一解释相容，但残差比较本身无法确定唯一因果驱动或归因份额。
  - 依据：`main.corr_low_turn60`、`main.full_ic`、`main.full_ctrl_t10`、`challenge.corr_low_turn60` · 适用范围：验证期全样本 · 边界限制：相关性高不等于因果等同，残差检验不能确立唯一归因；仍需正交化构造或分层检验以区分独立信息与风格重叠。

### 研究局限与风险边界

- **[c6]**（置信度：`high`）程序化门禁裁决为rejects，历史七项门禁中主项IC阈值、NW t阈值、分期方向一致性、部分与完整控制残差、以及1x/2x成本下正超额等多项均未通过；仅反证方向语义对齐一项通过。因此不能声称策略通过全部检验或具备可交易性。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.full_ic`、`bt.excess_1x`、`bt.excess_2x`、`challenge.mean_ic` · 适用范围：验证期全样本与回测 · 边界限制：门禁结论受样本期与因子构造窗口限制，未覆盖其他市场状态或更长样本。

### 证据不足 / 明确标记未知项

- **[c8]**（置信度：`low`）换手率价格弹性在不同市场波动状态或不同成分股流动性分层下的预测稳定性尚不明确，现有证据仅覆盖验证期整体与两个年度子期。
  - 依据：`main.days`、`main.coverage`、`main.daily_rank_autocorr` · 适用范围：验证期之外的市场状态与分层 · 边界限制：缺乏状态分层与流动性分层的直接检验结果。

### 下一步可证伪检验建议

- **[c7]**（置信度：`medium`）后续可对换手率价格弹性与低换手60日因子做正交化或分层回归，检验在剔除低换手暴露后是否仍存在独立负向预测力，并测试不同平滑窗口与换手约束下的费后净超额。
  - 依据：`main.corr_low_turn60`、`main.full_ic`、`main.partial_ic`、`bt.turnover` · 适用范围：后续研究设计 · 边界限制：需新样本外数据验证，且正交化可能引入新的构造偏差。
