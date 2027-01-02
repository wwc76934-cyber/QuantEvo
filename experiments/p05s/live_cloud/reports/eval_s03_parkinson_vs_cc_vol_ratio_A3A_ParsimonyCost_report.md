# 高低振幅波动与收盘对收盘波动率之比（日内噪声比）（P05-R E_R 结构化研究报告）

> **研究问题**：在动态中证500成分股中，个股基于最高价/最低价振幅衡量的日内波动幅度（log(high/low) 滚动均值）与传统收盘对收盘收益率标准差之比，是否刻画了日内无方向噪声摩擦并对未来五日收益具有独立于静态波动率的预测能力？请设计竞争反证并检验双周交易成本。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`neutral(safe_div(rolling_mean(log(hfq_high) - log(hfq_low), 60), rolling_std(safe_div(hfq_close, hfq_open) - 1, 60)))`
- **反证表达式**：`rank(safe_div(rolling_mean(log(hfq_high) - log(hfq_low), 60), rolling_std(ret(hfq_close, 1), 60)))`
- **回看窗口 / 最小截面 / 成员口径**：主 60 / 反证 61 / 联合 61 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 9.47% |
| `bt.beta` | 0.83640 |
| `bt.excess_0x` | 2.82% |
| `bt.excess_1x` | 0.22% |
| `bt.excess_2x` | -2.31% |
| `bt.ir` | -0.03710 |
| `bt.sharpe` | 0.49900 |
| `bt.turnover` | 9.90580 |
| `challenge.causal_high_vol_ic` | -0.00079 |
| `challenge.causal_low_vol_ic` | 0.02632 |
| `challenge.corr_log_float_mv` | 0.04550 |
| `challenge.corr_low_turn60` | 0.32150 |
| `challenge.corr_mom_230_20` | 0.08490 |
| `challenge.corr_ret5` | -0.01510 |
| `challenge.corr_rolling_beta60` | -0.44240 |
| `challenge.corr_vol10` | -0.28750 |
| `challenge.coverage` | 0.99980 |
| `challenge.daily_rank_autocorr` | 0.97980 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 4.62000 |
| `challenge.mean_ic` | 0.01963 |
| `challenge.nw_t10` | 2.00070 |
| `main.causal_high_vol_ic` | 0.01244 |
| `main.causal_low_vol_ic` | 0.02699 |
| `main.corr_log_float_mv` | 0.08290 |
| `main.corr_low_turn60` | 0.18380 |
| `main.corr_mom_230_20` | 0.10520 |
| `main.corr_ret5` | -0.00050 |
| `main.corr_rolling_beta60` | -0.26220 |
| `main.corr_vol10` | -0.18900 |
| `main.coverage` | 0.99980 |
| `main.daily_rank_autocorr` | 0.97690 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | 2.11200 |
| `main.full_ic` | 0.00775 |
| `main.implied_turnover` | 5.10000 |
| `main.mean_ic` | 0.02340 |
| `main.nw_t10` | 4.36680 |
| `main.partial_ic` | 0.01444 |
| `main.partial_t` | 3.83700 |

### 事前联合筛选门禁（程序核对）

- **主项平均秩相关 >= 0.01**：通过
- **主项 NW t(10) >= 2.0**：通过
- **分期方向一致为正**：通过
- **部分控制残差 IC > 0 且 t >= 2**：通过
- **完整控制残差 IC > 0 且 t >= 2**：通过
- **1x 与 2x 交易成本下超额均为正**：未通过
- **历史第7项对照参考(反证显著为正，不替代反证语义)**：通过

## 二、结构化研究论断与经济分析

### 核心经济假设

- **[c1]**（置信度：`medium`）在动态中证500成分股中，60日滚动均值 log(high/low) 与同日 open-close 波动之比经行业中性化后，刻画的是无方向日内摩擦而非方向性波动；该摩擦比率对未来5日收益应呈正向预测，且不应被静态收盘波动率完全吸收。
  - 依据：`main.mean_ic`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：动态中证500成分股，2023-01-09至2025-12-23评估窗口，60日平滑窗口 · 边界限制：该假设的机制解释部分（无方向摩擦）无法由秩相关统计直接证实，仅能通过控制静态波动率后的残差预测力间接支持。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项平均秩相关为正且统计显著（NW t(10) 高于常用阈值），分期方向在2023-2024与2025两段均保持一致为正；在加入部分控制与完整控制后，残差 IC 仍为正且 t 值达到显著水平，说明其预测力未被静态波动率等控制变量完全吸收。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：主项信号，全样本与分期 · 边界限制：残差 IC 显著仅表明存在增量信息，不能排除其他未纳入控制变量的共同驱动因素。
- **[c3]**（置信度：`high`）双周调仓回测中，零成本超额为正，1x 成本下超额仍为正但幅度大幅收窄，2x 成本下超额转为负；组合换手率处于较高水平，隐含换手亦不低，交易成本对净超额构成实质负担，因此历史七项门禁中成本项未通过，程序化裁决为 rejects。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.turnover`、`main.implied_turnover`、`bt.ann_return`、`bt.ir` · 适用范围：双周调仓回测，2023-01-16至2025-12-22执行区间 · 边界限制：成本假设为线性比例模型，未刻画冲击成本的规模非线性；换手负担在高成本情景下主导净收益符号。

### 竞争解释与反证分析

- **[c4]**（置信度：`medium`）反证项以收盘对收盘收益率标准差为分母构造竞争信号，其平均秩相关为正且 NW t(10) 略高于阈值，但反证语义裁决为 unknown，且2025分期方向转负；同时主项与低换手因子呈正相关、与短期波动呈负相关，提示主项预测力可能部分来自低波动/低换手风格暴露而非纯粹的日内摩擦机制。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`challenge.corr_low_turn60`、`main.corr_low_turn60`、`main.corr_vol10`、`challenge.corr_vol10` · 适用范围：竞争反证与风格相关性检验 · 边界限制：反证语义 verdict 为 unknown，不能据此断定竞争解释成立或主项机制被证伪；相关性为全样本静态度量，未做时变分解。

### 研究局限与风险边界

- **[c5]**（置信度：`high`）主项与反证项的日度秩自相关均很高，信号持续性较强但换手成本敏感；反证项在2025分期 IC 转负且 t 值为负，显示竞争构造在近期样本中不稳定；此外成本门禁未通过使整体裁决为 rejects，不能声称全部门禁通过。
  - 依据：`main.daily_rank_autocorr`、`challenge.daily_rank_autocorr`、`challenge.mean_ic`、`challenge.nw_t10`、`bt.excess_2x` · 适用范围：样本稳定性与门禁裁决 · 边界限制：分期样本长度不对称（2025仅237天），分期符号翻转的统计功效有限。

### 下一步可证伪检验建议

- **[c6]**（置信度：`medium`）后续应检验在降低换手（如延长平滑窗口或加入换手惩罚）后，1x/2x 成本下净超额能否转正，并对日内摩擦机制做更直接的反证（如剔除开盘跳空、分解振幅来源），以区分摩擦修复与低波动风格暴露。
  - 依据：`bt.turnover`、`bt.excess_1x`、`bt.excess_2x`、`main.implied_turnover` · 适用范围：策略改进与机制识别 · 边界限制：属于前瞻性检验设计，当前证据尚不足以支持结论。
