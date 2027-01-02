# 筹码换手摩擦比值的换手率与费后衰减检验（P05-T E_T-1.0 结构化研究报告）

> **研究问题**：在动态中证500成分股中，中期累计换手率与绝对价格变动幅度之比在不同平滑窗口下的换手率与费后净超额变化如何？请明确量化 0x→1x 成本拖累并检验是否可覆盖交易成本。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`rank(-safe_div(rolling_sum(turn, 20), rolling_sum(abs(ret(hfq_close, 1)), 20)))`
- **反证表达式**：`rank(-rolling_mean(turn, 20))`
- **回看窗口 / 最小截面 / 成员口径**：主 21 / 反证 20 / 联合 21 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 8.46% |
| `bt.beta` | 0.73250 |
| `bt.excess_0x` | 6.38% |
| `bt.excess_1x` | 4.66% |
| `bt.excess_2x` | 2.97% |
| `bt.ir` | 0.37600 |
| `bt.sharpe` | 0.47700 |
| `bt.turnover` | 5.48180 |
| `challenge.causal_high_vol_ic` | 0.05929 |
| `challenge.causal_low_vol_ic` | 0.05836 |
| `challenge.corr_log_float_mv` | 0.00350 |
| `challenge.corr_low_turn60` | 0.93590 |
| `challenge.corr_mom_230_20` | -0.25000 |
| `challenge.corr_ret5` | 0.01310 |
| `challenge.corr_rolling_beta60` | -0.45560 |
| `challenge.corr_vol10` | -0.58970 |
| `challenge.coverage` | 0.99410 |
| `challenge.daily_rank_autocorr` | 0.99860 |
| `challenge.days` | 711.00000 |
| `challenge.implied_turnover` | 1.35000 |
| `challenge.mean_ic` | 0.05855 |
| `challenge.nw_t10` | 4.65830 |
| `main.causal_high_vol_ic` | 0.04635 |
| `main.causal_low_vol_ic` | 0.03863 |
| `main.corr_log_float_mv` | 0.18810 |
| `main.corr_low_turn60` | 0.83900 |
| `main.corr_mom_230_20` | -0.08690 |
| `main.corr_ret5` | 0.02590 |
| `main.corr_rolling_beta60` | -0.28870 |
| `main.corr_vol10` | -0.20280 |
| `main.coverage` | 0.99410 |
| `main.daily_rank_autocorr` | 0.99540 |
| `main.days` | 711.00000 |
| `main.full_ctrl_t10` | 1.30400 |
| `main.full_ic` | 0.00578 |
| `main.implied_turnover` | 1.42000 |
| `main.mean_ic` | 0.04023 |
| `main.nw_t10` | 4.40080 |
| `main.partial_ic` | 0.02767 |
| `main.partial_t` | 5.21500 |

### 事前联合筛选门禁（程序核对）

- **主项平均秩相关 >= 0.01**：通过
- **主项 NW t(10) >= 2.0**：通过
- **分期方向一致为正**：通过
- **部分控制残差 IC > 0 且 t >= 2**：通过
- **完整控制残差 IC > 0 且 t >= 2**：未通过
- **1x 与 2x 交易成本下超额均为正**：通过
- **历史第7项对照参考(反证显著为正，不替代反证语义)**：通过

## 二、结构化研究论断与经济分析

### 核心经济假设

- **[c1]**（置信度：`medium`）换手率价格弹性（中期累计换手率与绝对价格变动幅度之比）越低，代表单位价格波动消耗的换手强度越低、筹码锁定度越高，未来5日收益应更高；该比值越高则换手拥挤、成本敏感，未来收益应更低。
  - 依据：`main.mean_ic`、`main.nw_t10` · 适用范围：动态中证500成分股，验证窗口2020-01-16至2022-12-21，20日平滑窗口 · 边界限制：该假设的方向性仅由主项秩相关与NW t值支持，尚未通过完整控制残差检验，不能排除与其他风格因子的共线性解释。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项（20日平滑的换手率价格弹性负向排序）在验证窗口内平均秩相关为正且NW t(10)显著，分期方向一致为正；但完整控制残差IC为正而t值未达到门槛，程序化裁决为rejects。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.full_ic`、`main.full_ctrl_t10`、`main.partial_ic`、`main.partial_t` · 适用范围：主项信号，全样本验证窗口，711个交易日 · 边界限制：完整控制后残差IC显著衰减，说明主项信号与已控制因子存在重叠，不能声称全部门禁通过。
- **[c3]**（置信度：`high`）主项组合在0x、1x、2x交易成本下的超额收益均为正，1x相对0x存在可量化的成本拖累，2x下超额进一步下降但仍为正；组合换手水平与隐含换手均处于中等偏低区间。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`main.implied_turnover` · 适用范围：主项组合回测，验证窗口，76次调仓 · 边界限制：成本拖累的绝对幅度依赖成本假设参数，且超额为正不等于统计显著或可实盘复现。

### 竞争解释与反证分析

- **[c4]**（置信度：`medium`）反证对照（20日滚动平均换手率负向排序）的平均秩相关与NW t值均高于主项，且与低换手因子高度相关；这提示主项表现可能部分由低换手/流动性风格暴露驱动，而非换手率价格弹性独有的筹码锁定机制。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`challenge.corr_low_turn60`、`main.corr_low_turn60` · 适用范围：验证窗口，主项与反证对照对比 · 边界限制：反证语义裁决为unknown，且反证与主项高度相关，二者增量关系尚不能仅凭相关性判定。

### 研究局限与风险边界

- **[c5]**（置信度：`high`）主项与波动率、滚动贝塔等风险因子存在中等程度相关，完整控制后残差IC显著衰减，表明信号对风险暴露敏感；同时样本仅覆盖单一指数与有限验证窗口，外推性受限。
  - 依据：`main.corr_vol10`、`main.corr_rolling_beta60`、`main.corr_log_float_mv`、`main.full_ic`、`main.days` · 适用范围：主项信号，验证窗口 · 边界限制：相关性为全窗口静态统计，未刻画时变暴露；控制变量集合的完备性未独立验证。

### 下一步可证伪检验建议

- **[c6]**（置信度：`medium`）需在更长样本与跨指数范围内检验换手率价格弹性在完整控制后的增量信息，并比较5日与20日平滑窗口的换手与成本拖累差异，以确认较长窗口是否确实带来更低换手与更小1x成本拖累。
  - 依据：`main.implied_turnover`、`bt.turnover`、`bt.excess_1x`、`main.partial_ic` · 适用范围：后续研究设计 · 边界限制：当前证据包未提供5日窗口的独立回测与成本对比结果，窗口比较结论尚待补充。
