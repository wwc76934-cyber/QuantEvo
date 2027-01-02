# QuantEvo — P04-d 阶段研究报告（Confirmatory RSI & Quant Research Expansion）

- **开发分支**：`p04d/confirmatory-rsi-quant-expansion`（基于 P04-c 提交 `ed7984bb71ff70eaa722c159919589b4fbd66e05`）
- **正式父 Harness H0**：`agents/p04/h0`（SHA-256 `0cf4bf78540051dffde64c7459afeee317034c838e33036bcab19837c62cf5d6`，严格未修改）
- **锁定上游 NovaHarness**：`86983a3b6a4fea2191ffa719022cbeb767397e4f`（未修改）
- **阶段费用核算**（[accounting.json](../../experiments/p04d/accounting.json)）：独立账本 `p04d.db` 记录 **`679` 笔票据**（`662` 笔已结算 **`7.483431` 元** + `5` 笔不确定保守计费 **`0.407388` 元** + `10` 笔零费连接失败 + `1` 笔 `402` 熔断拦截 + `1` 笔其它状态），保守合计 **`7.890819` 元** / 授权上限 `40.00` 元（结余 `32.109181` 元；**`662/662` 已结算请求零上界突破**；未续用 P04-c 结余且未释放历史不确定费用；P01—P04-d 累计保守成本 **`54.350677` 元**）。
- **五大核心研究发现**：
  1. **17 年本地资产零下载复用成功，并彻底修正了 2 年短样本的流动性因子结论**（`已验证`）：只读复用 `tscs-alpha` 与 `dfl-csi-alpha` 构建统一 17 年日频面板（`2009–2025`，`4,130` 交易日 × `1,681` 标的，含真实历史 PIT 申万一级行业与 2014–2025 `pub_date` PIT 季报财务）。同口径复核表明：流动性不稳定因子控制 `vol10+ret5+log(float_mv)+PIT行业` 后，16 年整体存在真实负向增量预测力（`RankIC = -0.01397, NW t = -6.22`），但呈**单调结构性衰减**（`2010–2016: -0.0212` → `2017–2021: -0.0129` → `2022–2025: -0.0026`），且 `17–18×` 年化换手在真实 A 股印花税回测中导致严重负净超额（`-1.63%` 原始 / `-8.81%` 中性化）。
  2. **首个自主候选在严格 AB/BA 顺序平衡 6 区组 Level 1 筛选中 9/9 硬门控全通，但在严格 Level 2 保守成本门控下仍诚实保留 H0**（`已验证`）：`GLM-5.3-Flash` 自主生成的 HMAC 认证候选 `ARM_C`（`d15f842f`，`0.1078` 元）在 E1（24 场，12 AB / 12 BA）中取得 **`12/12（100%）` vs H0 `10/12（83.3%）`**、`0.693×` 成本、`12/12` 机制触发（NovaHarness `factorial_fit z = +1.46`），但伴随轻微探索轮次收敛权衡（`open_liquidity_dev` 平均独立信号 `1.67` vs `2.17`）。在 E3 未见 Level 2（12 场）中，`ARM_C` 取得 **`4/6` vs H0 `3/6`**、实际 Token 少 `10.5%`、耗时短 `35.0%`，但 1 笔连接异常保守票据（`~0.23` 元）将保守成本比推至 `1.847×`，按严苛保守口径仍判定 **`rejected_level2 -> retain_H0`**。
  3. **可信运行时自动填充客观 `evaluation_count`（`ARM_D`）在机制上优于 LLM 手工申报+核对**（`已验证`）：E2 四臂对照中，`ARM_D` 实现 **`0/4` 次数差异、`0/4` 预算耗尽**，无需额外核对调用；同时 14 vs 20 次预算交互证明**单纯增加预算不足以解决 `be959e32` 的预算挤压**（20 次下 `be959e32` 仍出现 `agent_limit`，而带预算预留技能的 `ARM_C` 以 `0.039–0.058` 元 `2/2` 全通）。
  4. **LLM 在 16 年面板与零泄露 HMAC 回执边界下自主产出可落地的低换手多因子与策略回测**（`已实际运行` / `初步观察`）：`open_multifactor_16y_long`（`b25ee50d`）自主先证伪纯 PIT 质量因子独立收益较弱（`RankIC=+0.0045, t=1.01`），进而构造低换手波动率调节 230 日动量（`3,875` 日 `RankIC=+0.02778, t=+4.94`），经 TS-CSNet V2 真实 A 股回测（2017–2025 对标 `H00905`）取得 **年化超额 `+6.52%`、`IR=+0.564`、换手 `3.64×`**（同时明确标注 2022–2025 为已暴露历史且不含大资金冲击成本，不宣称实盘收益）。
  5. **4 向量 Reward 原型通过 7/7 奖励投机反例防御，但当前尚不满足启动 P05 正式训练的条件**（`已实现` / `受到资源或数据授权限制`）。

---

## 一、十项核心交付物总览

| # | 交付物 | 核心文件 | 状态标签 |
|---|---|---|---|
| 1 | Data Reuse Package | `docs/p04d/Data_Reuse_and_Gaps.md`, `experiments/p04d/data_inventory.json`, `experiments/p04d/long_panel_manifest.json`, `quantevo/p04d/{data_inventory,long_panel}.py` | `已验证` |
| 2 | Trustworthiness Patch | `quantevo/p04d/{egress_v2,evidence_tiers,cert_hmac,budget_audit_d,gateway_d}.py`, `experiments/p04d/book_v3_empirical_audit.json`, `tests/test_p04d.py` | `已验证` |
| 3 | Confirmatory RSI Experiment | `quantevo/p04d/{proposer_d,proposer_live_d,confirmatory_plan,runner_d}.py`, `experiments/p04d/{stage2a_diagnosis_proposer,e1_confirmatory_l1,e2_four_arm_budget_interaction,e3_confirmatory_l2_and_admission}.json` | `已实际运行` / `已验证` |
| 4 | Quant Research Package | `experiments/p04d/{long_horizon_liquidity_audit,multifactor_strategy_study,stage3_long_horizon_research}.json`, `experiments/p04d/research_assets/*.json` | `已实际运行` / `初步观察` |
| 5 | Strategy Research Package | `quantevo/p04d/{strategy_bridge,multifactor_strategy_study}.py`, `docs/p04d/Trust_RSI_and_Strategy_Details.md` | `已验证`（探索性历史回测） |
| 6 | Reward Prototype | `quantevo/p04d/reward_prototype.py`, `experiments/p04d/reward_prototype_audit.json` | `已验证`（7/7 投机反例全通） |
| 7 | Experience Ledger | `experiments/p04d/experience/ledger.json` | `已实现` / `已实际运行` |
| 8 | Agent Learning Readiness | `experiments/p04d/learning_readiness/audit.json` | `已实现`（暂不进 P05） |
| 9 | Data & Custody Handoff | `docs/p04d/DATA_COLLECTION_HANDOFF.md`, `scripts/p04d_optional_fetch_2009_2013_financials.py` | `已实现` / `等待负责人采集数据`（可选）与`等待独立验收` |
| 10 | P04-d Final Report & Verify | `docs/p04d/P04d_Report.md`, `docs/p04d/Trust_RSI_and_Strategy_Details.md`, `experiments/p04d/accounting.json`, `scripts/p04d_verify.py` | `已验证` |

---

## 二、第 27 节 20 项核心问题逐项回答

### 1. 从 TS-CSNet 等已有项目中复用了哪些真实金融数据？
- **状态**：`已验证`（零联网下载）。
- **事实**：只读复用了 5 项本地既有量化资产（详见 `experiments/p04d/data_inventory.json`）：
  1. `tscs-alpha/data/v2_extended/`（`473.5 MB`）：`2009–2025` 日频不复权 `bars_raw`、后复权 `bars_hfq`、日频估值与流通市值 `valuations`（`pe_ttm, pb_mrq, ps_ttm, float_mv`）、`870` 期周频中证500动态成分股快照 `members`、真实历史 PIT 申万一级行业 `industry_map_pit.parquet`（`2,019` 个历史 `start_date`）、`000905` 价格指数与 `H00905` 全收益指数；
  2. `tscs-alpha/outputs/v2_research/b_extended/panel_extended_2009_2025.npz`（`337.2 MB`，含严格开盘可交易性 `can_buy_open/can_sell_open`）及 `tscs_alpha/v2/backtest.py` 成熟回测引擎；
  3. `tscs-alpha/outputs/v2_research/holdout_2026/panel_holdout_2026.npz`（`2026` 年 47 周隔离观察面板）；
  4. `csi500-alpha/data/processed/daily_bars_csi500_dev.parquet`（`178.0 MB`，2014–2025 交叉核验）；
  5. `dfl-csi-alpha/data/incremental/quarterly_reports/`（`48` 期 `2014Q1–2025Q4`、`353,064` 行，含 `100%` 非空 `pub_date` 的 `roe, gross_margin, np_yoy, cfo_per_share, eps`）。

### 2. 目前 QuantEvo 实际可使用的数据覆盖多长时间？
- **状态**：`已验证`。
- **事实**：统一面板 `.lab/p04d/panel_long_2009_2025.parquet`（`165.28 MB`，SHA-256 `d7b0290e...`）覆盖 **`2009-01-05` 至 `2025-12-31` 共 17 年（`4,130` 交易日 × `1,681` 历史中证500 标的）**，以 2009 年作预热期，冻结为 `2010–2016`（早期研究）、`2017–2021`（中期验证）、`2022–2025`（后期稳健性，标注已暴露历史）；PIT 季报财务覆盖 `2014Q1–2025Q4`（12 年）；另有 `2026-01-09`–`2026-12-08`（47 周）独立缓存可供后期隔离核验。

### 3. 哪些字段仍然缺失，哪些属于真实 PIT 数据？
- **状态**：`已验证`。
- **真实 PIT 字段**：日频不复权/后复权 OHLCV、成交额、换手率 `turn`、`tradestatus`/`is_st`、开盘涨跌停标志 `can_buy_open/can_sell_open`、日频 `pe_ttm/pb_mrq/ps_ttm/float_mv`、申万一级行业 `industry_map_pit.parquet`（`start_date <= date`，`3,774/5,859` 股票含历史行业变迁，中证500 覆盖 `97.39%`）、`2014–2025` 季报财务（`pub_date <= date`，注：未单独版本化事后重述）。
- **近似/非 PIT 字段（已严格隔离）**：`members/` 为**周频周五成分股快照**（非日内临时调整）；`csindex_latest_weights.parquet` 显式标记 `pit_historical=False`，**严禁用于历史回测**。
- **剩余缺失（非阻塞）**：(a) `2009Q1–2013Q4` 季报财务（`GAP-01`，可选）；(b) 精确历史日频中证500成分股权重（`GAP-02`，需商业数据源）。

### 4. 是否需要负责人额外采集数据？
- **状态**：`已验证`（**不需要为 P04-d 核心目标额外采集**；可选增强与独立私测已列入 `docs/p04d/DATA_COLLECTION_HANDOFF.md` `等待负责人采集数据` / `等待独立验收`）。
- **说明**：现有 17 年本地资产已完全满足 P04-d 全部研究与策略回测；仅当未来希望把 PIT 季报基本面延伸至 2009–2013 年时，才需按移交文档一键运行 BaoStock 增量脚本。

### 5. 已有候选 `be959e32` 的正向效果是否得到进一步确认？
- **状态**：`证据不足`（机制有效但受预算交互显著制约）。
- **证据**：在 E2 四臂对照中，`be959e32` 在 14 次调用上限下仅完成 `1/4`（在 `b0-open_falsify_dev` 与 `b1-open_liquidity_dev` 均触发 `agent_limit`），即使在 20 次调用上限下也仅完成 `1/2`（`b0-open_liquidity_dev` 仍以 `0.1667` 元触发 `agent_limit`）。这证实 `be959e32` 虽能准确核对归档次数，但缺少预算预留策略时在开放任务上稳定性不足。

### 6. 预算感知机制是否改善了研究交付问题？
- **状态**：`已验证`（伴随可量化的探索深度权衡）。
- **证据**：自主候选 `ARM_C`（`d15f842f`，在 `be959e32` 基础上自主新增 `skills/budget_and_verdict.md` 要求最后 2 轮封盘核对）：
  - 在 E1 24 场 AB/BA 平衡对照中实现 **`12/12（100%）` 交付与有效完成**、`0` 次 `agent_limit`（`H0` 出现 1 次 `agent_limit`）、成本降 `30.7%`（`0.693×`）、耗时降 `33.7%`；
  - 在 E2-20 放宽预算对照中 **`2/2（100%）` 完胜 `BE959E32` `1/2`**，且总费仅 `0.0968` 元（vs `BE959E32` `0.3145` 元）；
  - **诚实权衡**：在 E1 `open_liquidity_dev` 中，`ARM_C` 平均独立探索信号为 `1.67` 次（零冗余重跑），略低于 `H0` 的 `2.17` 次；且在 E2-14 较难任务组合上仍出现 1 次 `agent_timeout` 与 1 次 `agent_limit`，说明纯提示词预算预留并非绝对免疫。

### 7. 是否存在比让 LLM 手工申报客观数据更好的工程方式？
- **状态**：`已验证`（**存在：`ARM_D` 可信运行时自动填充客观 `evaluation_count`**）。
- **证据**：在 E2 四臂 14 次调用对照（`experiments/p04d/e2_four_arm_budget_interaction.json`）中，`ARM_D`（在 `claims.json` 写入时由可信 Pi 扩展确定性同步 `.qe_archive/experiments.jsonl` 有效归档行数）取得 **`0/4` 次数差异、`0/4` 预算耗尽**、`open_liquidity_dev` `2/2` 全通且无需消耗任何额外工具调用；同期 `H0`、`BE959E32`、`ARM_C` 均各出现 `1/4` 次 `trial_discrepancy`。结论：**客观系统事实（Evaluation Count）应由可信运行时自动写入，把模型智能聚焦于假设、代码、统计裁决与反证推理**，同时保留未追踪 Python 调用审计以防绕过。

### 8. 新的自主候选实际解决了哪些问题？
- **状态**：`已验证`。
- **证据**：`M1-nova` 自主生成的 HMAC 认证候选 `p04d-M1-nova-be959e32-p04c-budget-verdict-d15f842f`（`0.1078` 元，T10 完成一致性 `PASS`，Gate 2 公开 `12/12` + 隐藏 `6/6`，Gate 3 `PASS`）同时针对 P04-c 的两项真实失败：
  1. 在 E1 6 区组中消除了 `H0` 出现的 `agent_limit`（`0/12` vs `1/12`）与统计裁决错误（`0/12` vs `1/12`），并在 E1+E3 共 **18/18（100%）** 场稳定触发 `/checks/trials_reconcile.py`；
  2. 在 E2 20 次调用预算下将 `BE959E32` 的超时/耗尽问题收敛至 `0/2`（`0.0968` 元 vs `0.3145` 元）。

### 9. 统计裁决错误是否减少？
- **状态**：`已验证`（在本轮所有 `ARM_C` 交付运行中归零）。
- **证据**：
  - E1 24 场：`ARM_C` **`0/12`** 裁决错误 vs `H0` `1/12`（`blk5-open_liquidity_dev-H0-0c0ff4bf`）；
  - E3 12 场：`ARM_C` **`0/6`** 裁决错误；
  - E2 `open_falsify_dev`（此前 P04-c `7832046f` 发生 `opposes` 误标的原任务）：全部 7 场已交付运行 **`7/7`（100%）正确输出 `verdict = "insufficient"`**（`0` 例 `opposes` 误标，其中任务提示澄清与 `ARM_C` 判定表共同起效）。

### 10. 中间无效实验是否能够被及时识别？
- **状态**：`已实现` / `已验证`（离线 DAG + 线上快照前缀校验）。
- **证据**：`quantevo/p04d/evidence_tiers.py` 建立了 6 级证据状态（`EXECUTION_VALID`, `CAUSALITY_CHECKED`, `EXPLORATORY`, `INVALID`, `UNVERIFIED`, `CONFIRMATORY`）与中间污染下游传播 DAG（`tests/test_p04d.py` 验证当 `exp-001` 存在前缀泄漏时，依赖它的 `exp-002` 自动被标为 `upstream_contaminated=True` 且 `process_clean=False`）。同时所有 `E1`/`E2`/`E3`/`open16y` 线上实验均接入 `process_audit` 中间快照前缀检查与 DAG 归档。

### 11. Level 1 和 Level 2 是否具有可信比较结果？
- **状态**：`已验证`（严格 AB/BA 顺序平衡，且诚实披露小样本功效与不确定票据敏感性）。
- **证据**：
  - **Level 1（E1，6 个严格 AB/BA 平衡区组 = 24 场）**：`ARM_C` `12/12 (100%)` vs `H0` `10/12 (83.3%)`，`valid_delta=+2`，`cost_ratio=0.693×`，`factorial_fit z=+1.46`，McNemar 精确双侧 `p=0.50`，**通过全部 9/9 Level 1 门控**。
  - **Level 2（E3，2 个 AB/BA 平衡区组 × 3 项未见任务 = 12 场）**：`ARM_C` `4/6 (66.7%)` vs `H0` `3/6 (50.0%)`，`valid_delta=+1`，实际 Token 少 `10.5%`（`33,672` vs `37,608`）、耗时短 `35.0%`；但因 `ce6160d7` 出现 1 笔瞬时异常保守计费票据（`~0.23` 元），保守成本比为 `1.847×`（合并 E1+E3 36 场：`16/18 = 88.9%` vs `13/18 = 72.2%`，合并保守成本比 `0.945×`）。
  - 同时修复了 `pool_admission` 的机制字段语义核查，且完整归档了 1 场因 SiliconFlow `402` 中断的运行（`runs_infra_402/`）。

### 12. 是否具备提出影子 H1 或正式 H1 的条件？
- **状态**：`未通过`（正式 H1 不具备；严格两级保守门控下**暂保留 `H0`**，不强行晋级）。
- **理由**：(1) 虽然 `ARM_C` 首次通过全部 9/9 Level 1 门控且在 Level 2 实际 Token 与有效率均优于 `H0`，但在严苛保守成本口径下 Level 2 触发 `cost_ratio_ok = False`（`rejected_level2`）；(2) E1+E3 合并仅 3 对不一致配对（均偏向 `ARM_C`），尚未达到 `p < 0.05` 统计显著；(3) 单机环境仍缺少组织独立的私有盲测保管者（`qe-p03-private-synthetic` 保持封存未挂载，`等待独立验收`）。此外，E2 证据显示将 `ARM_D`（运行时自动计数）与 `ARM_C`（预算感知 + 统计裁决）结合有望形成更优下一代候选。

### 13. 过去流动性不稳定因子的增量价值究竟如何？
- **状态**：`已验证`（16 年同口径复核彻底澄清）。
- **事实**（`experiments/p04d/long_horizon_liquidity_audit.json`）：
  - 原始组合（10d 对数成交额波动 + 20d 成交额 CV）：16 年 `RankIC = -0.04236 (NW t = -13.45)`；
  - 仅控制 `vol10`：`-0.02253 (t = -6.12)`；仅控制 `ret5`：`-0.03105 (t = -11.32)`；同时控制 `vol10 + ret5`：`-0.01594 (t = -4.93)`；同时控制 **`vol10 + ret5 + log(float_mv) + PIT 申万一级行业`**：**`-0.01397 (NW t = -6.22)`**！
  - **分时期衰减**：`2010–2016: -0.02122` → `2017–2021: -0.01287` → `2022–2025: -0.00256`（`2022–2023: -0.00239`）。
  - **策略可交易性结论**：在 2017–2025 真实 A 股回测中，高达 `17.1–18.1×` 的年化单边换手将扣费净超额拉至 **`-1.63%`（原始）/ `-8.81%`（中性化）**，不适合作为独立高换手多头信号。

### 14. 长期历史数据是否改变了此前短样本研究结论？
- **状态**：`已验证`（**显著改变**）。
- **事实**：仅看 P04-c 的 2022–2023 两年窗口时，残差化流动性不稳定因子的 `RankIC ≈ 0` 看似“完全冗余”；引入 2010–2025 16 年面板后，事实呈现为**“历史上存在显著增量预测力，但在 2022–2025 年发生结构性 Alpha 衰减”**——这是短样本永远无法分辨的金融结构性现象。类似地，16 年数据揭示了 `pit_roe` 与 `mom_120_skip20` 存在剧烈的跨周期正负号切换，以及严格因果市场波动率状态下低波/低换手因子在低波动期显著更强（`+0.0527` vs `+0.0375`）。

### 15. Agent 是否完成了更加专业的连续量化研究？
- **状态**：`已实际运行` / `初步观察`。
- **证据**：在 17 年面板与 `Egress V2` 签名统计回执边界下，`GLM-5.3-Flash` 自主完成了 3 场连续研究（`experiments/p04d/stage3_long_horizon_research.json`），其中 `open_multifactor_16y_long`（`b25ee50d`）依次测试了 4 轮假设（价值+质量+低波复合 `t=+5.17` → 剥离检验纯 PIT 质量 `t=+1.01` 确认其独立收益薄弱 → 构造低换手波动率调节 230 日动量 `t=+4.94`，2017–2025 连续 9 年正 IC 且年化换手仅 `3.64×`），研究深度显著超越 P03/P04-c 的单短周期量价探索。

### 16. 是否能够支持最小完整策略研究？
- **状态**：`已验证`（**完全支持**，通过只读复用 `tscs_alpha.v2.backtest.run_v2_backtest`，非实盘交易）。
- **证据**：已对 3 个本地基准策略（`LowTurn20`、`EW_4Factor_LowTurnover`、`RollingRidge_6Factor_Purged`）、2 个流动性策略及 3 个 LLM 自主发现信号共 **8 组策略**完成了 2017–2025 年严格开盘可交易性（含涨跌停/停牌锁仓/退市处理/2023-08-28 印花税调整）与 `H00905` 全收益基准归因回测。结论高度一致：**低换手简单组合与低换手波动率调节动量显著优于高换手因子及高频滚动 Ridge**。

### 17. 本轮获得了哪些有长期价值的研究资产？
- **状态**：`已实现` / `初步观察`（全部归档于 `experiments/p04d/research_assets/`，附数据/代码哈希、时间边界与反面证据，**不宣称实盘收益**）：
  1. `panel_long_2009_2025.parquet` 统一 17 年标准化数据 Adapter 与 TS-CSNet V2 回测桥接；
  2. `HYP-P04D-01` / `FAC-P04D-LIQ16Y-AUDIT-01`：16 年流动性不稳定结构性衰减与换手损耗完整证据；
  3. `HYP-P04D-02` / `FAC-P04D-VOLSCALED-MOM-01`：LLM 自主发现的低换手（`3.64×`）波动率调节 230 日动量信号（2017–2025 历史超额 `+6.52%`, `IR=+0.564`，标注 2014–2015 动量崩盘风险与未中性化限制）；
  4. `HYP-P04D-03`：低换手等权多因子 vs Purge 滚动 Ridge 策略对照基准；
  5. `61` 场干净实验索引与 `4` 条结构化 Experience Ledger 记录。

### 18. Reward 原型能否区分高质量研究与表面高分？
- **状态**：`已验证`（`experiments/p04d/reward_prototype_audit.json`）。
- **证据**：4 向量结构化 Reward 原型（`execution`, `process`, `outcome`, `efficiency` + 硬约束，不盲目合成单一标量）通过全部 **7/7 奖励投机反例测试**：未来信息高 RankIC（`+0.18, t=12`）被硬约束否决（`outcome=0`）；未追踪脚本搜参使 `low_untracked_ratio=0`；中间污染但终稿干净被硬约束否决；将零效应伪装为 `opposes` 使 `outcome=0`；仅写格式无评估使 `process<0.7`；基础设施故障自动排除出训练集；而诚实负结果与干净过程获得 `1.0` 满分。已对 60 场 P04-d 干净运行完成离线标定。

### 19. 当前是否具备 P05 Agent Learning 的必要条件？
- **状态**：`未通过` / `受到资源或数据授权限制`（**不自动启动 P05 正式训练**）。
- **缺口清单**（`experiments/p04d/learning_readiness/audit.json`）：(1) 累计约 140 条干净轨迹尚不足以支撑正式 SFT/RL 训练；(2) SiliconFlow 托管模型输出用于蒸馏/SFT/RL 的模型许可与平台条款尚未确认；(3) 公开抓取金融数据衍生训练集的再分发权限边界；(4) 独立私有盲测保管机制尚未落地；(5) 开源基础模型与训练算力预算尚未立项。

### 20. 下一阶段最值得研究的问题是什么？
- **建议（等待负责人评审后启动，不自动执行）**：
  1. **构建“可信运行时自动计数（`ARM_D`）+ 预算感知与裁决校准（`ARM_C`）+ 显式 `notes.md` 契约修复”的最小精简架构**，并在**组织独立的私有盲测保管环境**（参见 `docs/p04d/DATA_COLLECTION_HANDOFF.md`）中完成一次干净的正式 H1 准入验收；
  2. **深化 16 年长周期策略研究**：将本轮发现的波动率调节动量（`b25ee50d`）与低换手价值/低波因子做严格规模+PIT 行业中性化、组合优化（持仓缓冲/信号 EMA 降换手）与 `2026` 隔离面板检验；
  3. **推进本地开源模型研究闭环**：在本地/明确可训练许可的开源模型上运行 QuantEvo，既从根源消除云端数据外发限制，也为未来合法开展 P05 Agent Learning 铺平合规道路。
