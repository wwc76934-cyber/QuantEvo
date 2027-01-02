# yb（P05-U E_U-1.1 结构化研究报告）

> **研究问题**：请自主寻找与成交活跃度上升时隔夜价格缺口与日内修复之间的关系相关、可在动态中证500中检验的信号。自选变量、统计方法与窗口，说明假设和竞争解释，按探索反馈做至少一次不同机制的尝试。主项和竞争项都在最后做当日行业去均值。均值按交易日等权，标准差用样本口径。用主项高值预测随后一周较高收益，方向不可倒置。报告需引用原始IC、完整控制IC与其t值、对照IC、换手、零倍及一倍费用超额，评价风险暴露及成本。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`neutral(negative(spearman_corr(safe_div(hfq_open, lag(hfq_close, 1)) - 1, safe_div(volume, rolling_mean(volume, 20)), 20)))`
- **反证表达式**：`neutral(spearman_corr(safe_div(hfq_open, lag(hfq_close, 1)) - 1, safe_div(volume, rolling_mean(volume, 20)), 20))`
- **回看窗口 / 最小截面 / 成员口径**：主 39 / 反证 39 / 联合 39 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | -0.99% |
| `bt.beta` | 0.95040 |
| `bt.excess_0x` | -4.98% |
| `bt.excess_1x` | -9.35% |
| `bt.excess_2x` | -13.53% |
| `bt.ir` | -1.61430 |
| `bt.sharpe` | -0.04650 |
| `bt.turnover` | 18.17940 |
| `challenge.causal_high_vol_ic` | 0.01321 |
| `challenge.causal_low_vol_ic` | 0.00257 |
| `challenge.corr_log_float_mv` | 0.03180 |
| `challenge.corr_low_turn60` | -0.01690 |
| `challenge.corr_mom_230_20` | -0.00730 |
| `challenge.corr_ret5` | 0.06420 |
| `challenge.corr_rolling_beta60` | 0.02460 |
| `challenge.corr_vol10` | 0.01070 |
| `challenge.coverage` | 0.99590 |
| `challenge.daily_rank_autocorr` | 0.93130 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 14.80000 |
| `challenge.mean_ic` | 0.00520 |
| `challenge.nw_t10` | 1.56100 |
| `main.causal_high_vol_ic` | -0.00884 |
| `main.causal_low_vol_ic` | -0.00161 |
| `main.corr_log_float_mv` | -0.01180 |
| `main.corr_low_turn60` | 0.00400 |
| `main.corr_mom_230_20` | 0.01040 |
| `main.corr_ret5` | -0.03490 |
| `main.corr_rolling_beta60` | -0.00010 |
| `main.corr_vol10` | 0.00510 |
| `main.coverage` | 0.99590 |
| `main.daily_rank_autocorr` | 0.85590 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | -0.06400 |
| `main.full_ic` | -0.00021 |
| `main.implied_turnover` | 17.54000 |
| `main.mean_ic` | -0.00339 |
| `main.nw_t10` | -0.89790 |
| `main.partial_ic` | -0.00185 |
| `main.partial_t` | -0.50600 |

### 事前联合筛选门禁（程序核对）

- **主项平均秩相关 >= 0.01**：未通过
- **主项 NW t(10) >= 2.0**：未通过
- **分期方向一致为正**：未通过
- **部分控制残差 IC > 0 且 t >= 2**：未通过
- **完整控制残差 IC > 0 且 t >= 2**：未通过
- **1x 与 2x 交易成本下超额均为正**：未通过
- **历史第7项对照参考(反证显著为正，不替代反证语义)**：未通过

## 二、结构化研究论断与经济分析

### 核心经济假设

- **[c1]**（置信度：`medium`）原假设：当成交活跃度相对其20日均值上升时，若隔夜价格缺口与活跃度的滚动Spearman秩相关高，则缺口更多由流动性冲击或情绪驱动而非信息驱动，随后一周存在日内修复与反转压力，因此该秩相关高值（主项取负号后）应预测随后一周较高收益；可证伪方向为主项full_IC显著为正且full_ctrl_t10显著为正。
  - 依据：`main.full_ic`、`main.full_ctrl_t10` · 适用范围：动态中证500成分股，2023-01-09至2025-12-23，sealed_holdout样本，按交易日等权、样本标准差口径。 · 边界限制：该假设为待检验经济假说，不是定义；实测方向与假设相反不改变原假设表述。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项原始IC均值为负且不显著（main.mean_ic为负，main.nw_t10为负且绝对值小于2），方向与原假设相反；按程序判据不支持主项高值预测较高收益。
  - 依据：`main.mean_ic`、`main.nw_t10` · 适用范围：2023-01-09至2025-12-23，sealed_holdout，717个交易日，覆盖率约0.9959。 · 边界限制：仅报告实测方向与统计强度，不构成因果归因；t值强度不改变原方向。
- **[c3]**（置信度：`high`）主项完整控制IC（控制行业、流通市值对数、ret5、vol10、low_turn60）接近零且为负，full_ctrl_t10为负且绝对值远小于2，控制后仍不显著；partial_ic（残差化行业、流通市值对数、滚动beta）为负且partial_t不显著。两套控制不嵌套，均未单独加入本题竞争因子，不能据此证明独立增量或没有增量。
  - 依据：`main.full_ic`、`main.full_ctrl_t10`、`main.partial_ic`、`main.partial_t` · 适用范围：2023-01-09至2025-12-23，sealed_holdout；full_ic实际控制集合为行业、流通市值对数、ret5、vol10、low_turn60；partial_ic残差化行业、流通市值对数、滚动beta。 · 边界限制：两套控制不嵌套且均未单独加入竞争因子；未做联合控制，不能分配贡献或宣称增量。
- **[c4]**（置信度：`medium`）竞争项（未取负号的同一秩相关）原始IC均值为正但t值不显著（challenge.mean_ic为正，challenge.nw_t10为正且小于2）；对照与主项方向相反，但对照同向或反向均不能证明主项有增量贡献。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10` · 适用范围：2023-01-09至2025-12-23，sealed_holdout，717个交易日。 · 边界限制：对照信号不显著；未做主项与竞争项联合控制，不能识别机制或分配贡献。
- **[c5]**（置信度：`high`）组合换手bt.turnover较高，主项隐含换手与竞争项隐含换手亦较高；零倍费用超额为负，一倍费用超额更负，两倍费用超额进一步更负，加费后超额降低。
  - 依据：`bt.turnover`、`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`main.implied_turnover`、`challenge.implied_turnover` · 适用范围：2023-01-09至2025-12-23，sealed_holdout；bt.turnover为组合换手，收益与超额以小数计。 · 边界限制：组合换手与因子换手需区分；缺任一测量不可比较；单日收盘至收盘包含隔夜和日内。

### 竞争解释与反证分析

- **[c6]**（置信度：`low`）竞争解释：若隔夜缺口由真实信息驱动，则活跃度与缺口同向且后续延续，秩相关高值应预测较高收益（与主项方向相反）；若仅是规模或波动暴露，则在行业去均值与完整控制后应消失。该解释为待验证假说，需主项与竞争项联合控制及条件比较才能识别。
  - 依据：`challenge.mean_ic`、`main.full_ic`、`main.corr_vol10`、`main.corr_log_float_mv`、`main.corr_rolling_beta60` · 适用范围：动态中证500，2023-01-09至2025-12-23。 · 边界限制：未执行联合控制与因果识别，不能分配贡献或宣称增量；风险暴露相关仅作描述。

### 研究局限与风险边界

- **[c7]**（置信度：`high`）本报告未执行主项与竞争项的联合控制，也未做因果识别；partial_ic与full_ic控制集合不嵌套且均未单独加入竞争因子，因此机制判断保留，不能由对照同向或反向推断增量贡献。
  - 依据：`main.partial_ic`、`main.full_ic`、`challenge.mean_ic` · 适用范围：全部实测结果，2023-01-09至2025-12-23。 · 边界限制：需补充联合控制与条件比较才能识别机制；未执行操作不得写成事实。

### 下一步可证伪检验建议

- **[c8]**（置信度：`medium`）后续检验应在同一窗口内对主项与竞争项做联合控制（同时纳入行业、流通市值对数、ret5、vol10、low_turn60及竞争因子），并比较零倍、一倍、两倍费用下的组合换手与费后超额，以区分组合换手与因子换手。
  - 依据：`bt.turnover`、`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`main.full_ic`、`challenge.mean_ic` · 适用范围：动态中证500，2023-01-09至2025-12-23。 · 边界限制：该检验尚未执行，不计入已执行节点。
