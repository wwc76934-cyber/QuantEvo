# Amihud 单位成交额价格冲击的相对变化趋势（P05-R E_R 结构化研究报告）

> **研究问题**：在动态中证500成分股中，个股单位成交金额引发的价格波动幅度（|日收益率|/成交金额，Amihud 非流动性代理）相对自身中长期水平的变化趋势，是否对未来五日超额收益具有独立预测能力？请明确控制规模、换手率与波动率风格，设计有辨别力的反证，并评估真实交易成本下的可实施性。
> **程序化判定**：拒绝历史联合筛选条件 · **独立公式核验**：`VERIFIED` · **样本协议**：Exploration 2010–2019 / Validation 2020–2022 / Sealed Holdout 2023–2025

## 一、程序生成的封存方法与签名指标

- **主因子表达式**：`rank(safe_div(rolling_mean(safe_div(abs(hfq_close / hfq_open - 1), amount), 20), rolling_mean(safe_div(abs(hfq_close / hfq_open - 1), amount), 60)) - 1)`
- **反证表达式**：`rank(safe_div(rolling_mean(amount, 20), rolling_mean(amount, 60)) - 1)`
- **回看窗口 / 最小截面 / 成员口径**：主 60 / 反证 60 / 联合 60 日 / 40 只 / current

| 指标键 | 签名实测值 |
|---|---:|
| `bt.ann_return` | 5.98% |
| `bt.beta` | 0.96440 |
| `bt.excess_0x` | 0.89% |
| `bt.excess_1x` | -2.97% |
| `bt.excess_2x` | -6.68% |
| `bt.ir` | -0.32410 |
| `bt.sharpe` | 0.26710 |
| `bt.turnover` | 14.98920 |
| `challenge.causal_high_vol_ic` | -0.06045 |
| `challenge.causal_low_vol_ic` | -0.02245 |
| `challenge.corr_log_float_mv` | 0.07260 |
| `challenge.corr_low_turn60` | 0.04430 |
| `challenge.corr_mom_230_20` | -0.00980 |
| `challenge.corr_ret5` | 0.06250 |
| `challenge.corr_rolling_beta60` | -0.03490 |
| `challenge.corr_vol10` | 0.27660 |
| `challenge.coverage` | 0.99340 |
| `challenge.daily_rank_autocorr` | 0.99010 |
| `challenge.days` | 717.00000 |
| `challenge.implied_turnover` | 8.69000 |
| `challenge.mean_ic` | -0.03183 |
| `challenge.nw_t10` | -2.75110 |
| `main.causal_high_vol_ic` | 0.03206 |
| `main.causal_low_vol_ic` | 0.01156 |
| `main.corr_log_float_mv` | -0.07130 |
| `main.corr_low_turn60` | 0.02530 |
| `main.corr_mom_230_20` | -0.05060 |
| `main.corr_ret5` | -0.01800 |
| `main.corr_rolling_beta60` | 0.00450 |
| `main.corr_vol10` | -0.02930 |
| `main.coverage` | 0.99340 |
| `main.daily_rank_autocorr` | 0.97000 |
| `main.days` | 717.00000 |
| `main.full_ctrl_t10` | 1.52300 |
| `main.full_ic` | 0.00724 |
| `main.implied_turnover` | 10.06000 |
| `main.mean_ic` | 0.01662 |
| `main.nw_t10` | 1.71990 |
| `main.partial_ic` | 0.00803 |
| `main.partial_t` | 1.63700 |

### 事前联合筛选门禁（程序核对）

- **主项平均秩相关 >= 0.01**：通过
- **主项 NW t(10) >= 2.0**：未通过
- **分期方向一致为正**：通过
- **部分控制残差 IC > 0 且 t >= 2**：未通过
- **完整控制残差 IC > 0 且 t >= 2**：未通过
- **1x 与 2x 交易成本下超额均为正**：未通过
- **历史第7项对照参考(反证显著为正，不替代反证语义)**：未通过

## 二、结构化研究论断与经济分析

### 核心经济假设

- **[c1]**（置信度：`medium`）Amihud非流动性代理相对自身60日水平的上升，代表单位成交金额的价格冲击加剧与流动性恶化，未来5日应获得更高的流动性溢价补偿；该预测能力需在控制规模、换手率与波动率风格后仍独立存在，并以纯成交金额变化和纯绝对收益水平作为竞争性反证加以排除。
  - 依据：`main.mean_ic`、`main.full_ic`、`challenge.mean_ic` · 适用范围：动态中证500成分股，日频信号，未来5日超额收益，样本区间2023-01-09至2025-12-23 · 边界限制：该假设为待检验命题，尚未获得门禁层面的支持；主项与反证的符号结构提示需重新审视机制方向。

### 实证观察（绑定签名证据）

- **[c2]**（置信度：`high`）主项平均秩相关为正但未达到统计显著性门槛，NW t(10)低于显著性阈值；分期方向均为正但各期t值均不显著。加入部分控制后残差IC仍为正且t值低于显著性阈值，完整控制残差IC为正但t值同样低于显著性阈值，说明在控制规模、换手率与波动率风格后主项不具备统计上稳健的独立预测能力。
  - 依据：`main.mean_ic`、`main.nw_t10`、`main.partial_ic`、`main.partial_t`、`main.full_ic`、`main.full_ctrl_t10` · 适用范围：全样本717个交易日，动态中证500成分股，覆盖率约0.9934 · 边界限制：主项IC量级偏小且t值不足，无法排除样本期特定或噪声主导的可能；分期t值均不显著，稳定性证据有限。
- **[c3]**（置信度：`high`）回测层面，零成本超额为正，但1倍与2倍交易成本下超额均转为负值，信息比率与夏普比率偏低，且组合换手率与隐含换手率均处于较高水平，表明该信号在真实交易成本下的可实施性不足，换手负担显著侵蚀了毛超额。
  - 依据：`bt.excess_0x`、`bt.excess_1x`、`bt.excess_2x`、`bt.ir`、`bt.sharpe`、`bt.turnover`、`main.implied_turnover` · 适用范围：76次调仓，2023-01-16至2025-12-22执行区间，含成本敏感性测试 · 边界限制：成本假设为线性倍率外推，未刻画冲击成本的规模依赖与容量约束；换手率数值较高，实际执行滑点可能进一步恶化。

### 竞争解释与反证分析

- **[c4]**（置信度：`medium`）纯成交金额变化反证（20日/60日成交金额比）的独立语义裁决为opposed：其平均秩相关为负且NW t(10)显著为负，与竞争性反证所预期的正向关系相反。这提示主项的正向IC可能并非来自成交金额萎缩渠道，而更可能由价格冲击或波动成分驱动；但反证方向与预期相反也意味着竞争解释的排除逻辑未被干净实现，需谨慎解读。
  - 依据：`challenge.mean_ic`、`challenge.nw_t10`、`challenge.corr_vol10`、`challenge.corr_log_float_mv` · 适用范围：反证因子为rank(20日均成交金额/60日均成交金额-1)，与主项同窗口同覆盖 · 边界限制：反证语义裁决与历史七门禁参考相互独立，不能替代主项门禁结论；反证与波动率相关性较高，竞争渠道可能存在混杂。

### 研究局限与风险边界

- **[c5]**（置信度：`medium`）主项与反证在波动率风格上的相关性方向相反，且主项与规模、低换手、动量、短期收益等风格的相关性均较弱；但主项日度秩自相关较高，信号持续性较强，叠加高换手率，意味着信号变化缓慢而组合调仓频繁，成本敏感性与风格暴露解释力需进一步分离。
  - 依据：`main.corr_vol10`、`main.corr_log_float_mv`、`main.corr_low_turn60`、`main.daily_rank_autocorr`、`challenge.corr_vol10`、`challenge.daily_rank_autocorr` · 适用范围：全样本风格相关性与信号持续性诊断 · 边界限制：相关性为全样本静态度量，未做时变分解；自相关高可能放大换手与成本估计的不确定性。

### 下一步可证伪检验建议

- **[c6]**（置信度：`low`）后续应检验主项在高波动与低波动子样本中的条件IC差异，并构造对成交金额变化与绝对收益水平正交化的残差因子，以区分流动性冲击渠道与波动风格渠道；同时引入容量约束与非线性冲击成本模型，评估在真实换手负担下的净超额可实现性。
  - 依据：`main.causal_high_vol_ic`、`main.causal_low_vol_ic`、`challenge.causal_high_vol_ic`、`challenge.causal_low_vol_ic`、`main.implied_turnover`、`challenge.implied_turnover` · 适用范围：后续研究设计建议，非当前样本结论 · 边界限制：当前样本已显示门禁未通过，后续测试需在新样本或扩展窗口上验证，避免样本内过拟合。
