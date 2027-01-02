# QuantEvo — P04-c 阶段研究报告（Role-specialized RSI & Research Capability）

- **开发分支**：`p04c/role-specialized-rsi`（基于 P04-b 验收提交 `60c1c8169bdd642b698c0494010c3e54b58acc37`）
- **正式父 Harness H0**：`agents/p04/h0`（SHA-256 `0cf4bf78540051dffde64c7459afeee317034c838e33036bcab19837c62cf5d6`，严格未修改）
- **锁定上游 NovaHarness**：`86983a3b6a4fea2191ffa719022cbeb767397e4f`（未修改）
- **阶段费用核算**：独立 SQLite 账本 `p04c.db` 记录 `244` 笔票据（`240` 笔已结算 **`2.356729` 元** + `4` 笔不确定保守计费 **`0.312152` 元** = 保守合计 **`2.668881` 元** / 授权上限 `40.00` 元，结余 `37.331119` 元；P01—P04-c 累计保守成本 `46.459858` 元；P04-b `10.239591` 元不确定费用未释放且未续用结余；**240/240 已结算请求零上界突破**）。详情见 `experiments/p04c/accounting.json`。
- **核心结论**：
  1. **首次打通完整自主候选修复→三门控认证→真实受控 RSI 实验闭环**（`已独立验证`）：在升级版工具契约与隔离公测反馈下，`GLM-5.3-Flash`（`M1`）仅耗 `0.0618` 元便将 P04-b 缺陷候选 `4f349ec1` 自主修复为 `repair-M1-reporting-M1-c01-trials-reconcile-4f349ec1-be959e32`（`12/12` 公开反例 + `6/6` 隐藏反例 + 真实 `/checks/trials_reconcile.py` 可达性全通）。
  2. **高能力模型并非自动优于轻量模型**（`已独立验证`）：`BookV3` 将 `GLM-5.3`（`M2`）单次保守预占压降 `15.27×`（`9.392128` → `0.614928` 元）并成功解除预算阻塞，但 `M2` 在同等条件下（`0.2091` 元）仅执行只读检查便跳过 `write_file` 与 `run_public_tests`，直接提交了声称已修改代码的“幻觉式 `final`”，仅通过 `9/12` 公开、`5/6` 隐藏且 Gate 3 失败。
  3. **严格准入保留 H0，但首次观测到 100% 真实机制触发与强 Level 2 独立复验收益**（`已独立验证`）：在真实 CSI500（经 HMAC 签发统计回执边界保护）的 `16` 场 `GLM-5.3-Flash` 配对受控实验中，`be959e32` 在 **8/8（100%）** 候选场次真实主动触发 `/checks/trials_reconcile.py`；在未见验证任务 **Level 2（`amihud_val` + `open_vol_rev_val`，8 场）** 上取得 **4/4（100%） vs H0 2/4（50%）**、`trial_discrepancy` 从 `2/4` 降至 `0/4` 且成本仅 `0.674×`；但在预注册 **Level 1（8 场）** 上双方 `3/4` 打平且 `cost_ratio=1.414×`（`blk1-open_liquidity_dev` 中候选检查脚本在第 14 次调用时抓出 `4 != 3` 差异，随后恰好撞上 14 次调用硬上限）。按严苛准入规则，**不降低门控，判定 `rejected_level1 -> retain_H0`**。
  4. **高价值开放式量化研究反证成立**（`已实际运行` / `初步观察`）：`GLM-5.3-Flash` 在 HMAC 统计回执边界下自主完成 5 轮连续条件反转研究（4/4 中间快照零前缀泄漏）及对 P04-b 流动性不稳定因子的横截面残差化反证——控制 `vol10` 与 `ret5` 后，P04-b 原观察到的 `RankIC ≈ -0.025` 彻底坍塌至 **`+0.00013`（NW `t=0.0147`, `p=0.988`，2022 `-0.0207` vs 2023 `+0.0198` 跨年反号）**。

---

## 一、交付物索引

| # | 核心交付物 | 产物路径 | 证据状态 |
|---|---|---|---|
| 1 | Trusted Research Boundary | `docs/p04c/Trusted_Boundary_and_Models.md`, `experiments/p04c/incident_disposition.json`, `quantevo/p04c/{receipts,stats_sidecar,eval_receipt_cli,gateway_c}.py`, `tests/test_p04c.py` | `已独立验证`（10 项安全回归 + Docker 端到端桥接通过） |
| 2 | Role-specialized Model Report | `docs/p04c/Trusted_Boundary_and_Models.md`, `experiments/p04c/budget_audit.json`, `experiments/p04c/proposer_comparison.json`, `experiments/p04c/cross_model_M0.json` | `已实际运行` / `已独立验证` |
| 3 | Proposer Self-Repair Package | `experiments/p04c/proposer_repair/{M1,M2}/`, `experiments/p04c/candidates/repair-M1-...-be959e32/`, `experiments/p04c/certificates/` | `已独立验证`（M1 18/18 + G3；M2 14/18 失败留证） |
| 4 | Candidate Admission Integration | `quantevo/p04c/admission_c.py`, `experiments/p04c/certificates/p04b-4f349ec1-negative-audit.json`, `tests/test_p04c.py` | `已独立验证`（负向拒绝 `4f349ec1` + 正向合成本地放行 + 1 字节篡改失败闭环） |
| 5 | Controlled RSI Experiment | `experiments/p04c/controlled_rsi_experiment.json`, `experiments/p04c/controlled_l1_plan.json`, `experiments/p04c/controlled_l2_plan.json`, `experiments/p04c/cross_model_M0.json` | `已独立验证`（16 场 Flash + 4 场 DeepSeek-V3.2；严格保留 H0） |
| 6 | Open-ended Research Package | `docs/p04c/Open_Research_Assets.md`, `experiments/p04c/open_continuous_research.json`, `experiments/p04c/research_assets/*.json` | `已实际运行` / `初步观察`（反证与 5 轮连续轨迹） |
| 7 | Experience Ledger | `experiments/p04c/experience/ledger.json` | `已实现` / `已实际运行` |
| 8 | Agent Learning Readiness | `experiments/p04c/learning_readiness/audit.json`, `docs/p04c/Open_Research_Assets.md` | `已实现`（当前不具备正式训练条件） |
| 9 | Stage Report & Accounting | `docs/p04c/P04c_Report.md`, `experiments/p04c/accounting.json`, `scripts/p04c_verify.py` | `已独立验证` |

---

## 二、阶段 15 项核心问题逐项回答（Section 25）

### 1. P04-b 的数据外发风险是否得到实质控制？
- **状态**：`已独立验证`（存在明确剩余边界限制）。
- **证据**：已完成对 `e8330229`、`a4453750` 的事件审计（`experiments/p04c/incident_disposition.json`），在不重发任何历史原始行情的前提下建立 `TrustedStatsService` + HMAC-SHA256 签名回执 + 全消息角色（`system`/`user`/`assistant`/`tool`/`tool_calls.arguments`）网关外发边界 `enforce_egress_boundary()`，并通过 `tests/test_p04c.py` 10 项正负安全回归及真实容器端到端测试。P04-c 全部 22 场正式 CSI500 研究会话与公开目录中经自动扫描确认**零 `SH/SZ` 证券代码与原始行情行外发**。
- **剩余限制**：仍依赖宿主机控制端不泄露 HMAC 密钥；统计查询虽设有单运行 24 次上限、4 位小数截断与最小样本抑制（`MIN_CELL_COUNT=10`, `MIN_CROSS_SECTION=30`），但有限回归测试不能数学证明不存在一切隐蔽低带宽重构通道；Pi 容器内的交互式 `bash` 仍可访问指向本地外发网关的 `QE_RUN_KEY`（不可直连 SiliconFlow 或接触签名密钥/私测卷），而不可信 `factor.py` 在独立无网只读 `worker_p04` 容器中执行，零凭据接触。

### 2. Agent 在安全边界下还能获得哪些真实研究反馈？
- **状态**：`已实际运行` / `已独立验证`。
- **证据**：`TrustedStatsService`（`quantevo/p04c/receipts.py`）通过签名回执 `QE_TRUSTED_RECEIPT_JSON` 向模型安全返回：数据覆盖率（`tradable_coverage_post_65d`、日期/标的维数）、分布分位数（`q05/q25/q50/q75/q95` 与缺失率）、主统计量（`days`, `mean_rank_ic`, `nw_t10`, `p_two_sided`, `annual_mean_ic`）、五分位组合 5 日收益与 `Q5-Q1` 利差、高低市场波动率状态分拆 IC、与基线因子（`vol10`, `ret5`, `amount12`）的横截面秩相关、顶十分位四象限经济语义占比（抑制小样本格），以及安全异常类名与 `/checks/` 的 `OK:`/`FAIL:` 首行诊断反馈。Agent 在此边界下完成了 5 轮连续假设迭代（`ffa24a21`）与残差化反证（`7832046f`）。

### 3. 高能力模型的费用预留问题是否得到解决？
- **状态**：`已独立验证`。
- **证据**：`BookV3`（`quantevo/p04c/budget.py`）改用逐请求 `tiktoken(cl100k_base) × 1.40 + 工具与结构开销` 输入上界、网关强制上下文上限与显式普通+推理输出上限。离线审计（`experiments/p04c/budget_audit.json`）证实：`GLM-5.3` 单次保守预占由 P04-b 的 **`9.392128` 元降至 `0.614928` 元（降幅 `15.27×`）**；线上 `240/240` 已结算请求（含 `GLM-5.3`、`GLM-5.3-Flash`、`DeepSeek-V3.2`）**零次突破预留上界（`reservation_bound_violations_count = 0`）**，不确定请求保守占用仅 `0.312152` 元（较 P04-b 的 `10.239591` 元下降 `32.8×`）。

### 4. 当前最合理的角色模型配置是什么？
- **状态**：`已实际运行` / `初步观察`。
- **证据**：
  - **Research Agent**：**`GLM-5.3-Flash`（`M1`）** 显著优于 `DeepSeek-V3.2`（`M0`）。在 P04-c 同等 14 次调用上限与签名回执边界下，`M1` 合并有效完成率 `12/16 = 75.0%`（候选臂 `7/8 = 87.5%`）、均耗 `0.067` 元/场；而 `M0` 在 4/4 场全部撞上 14 次调用上限（`agent_limit`），有效完成率仅 `1/4 = 25.0%`，均耗 `0.222` 元/场（`3.3×` 成本）。
  - **Proposer / Candidate Repair**：在本次同题自修复对照中，**`GLM-5.3-Flash`（`M1`）** 反而以 `0.0618` 元完胜 `GLM-5.3`（`M2`，`0.2091` 元失败）。因此现阶段暂不盲目将 Proposer 默认固定为高价模型，推荐 **`M1`（配强工具协议与门控回环）作为基线 Proposer**，将 `M2` 保留为需加装“强制编辑+测试门控”后的专项对照。
  - **Independent Judge & Trusted Stats**：严格保持确定性宿主机控制面 + 隔离 `worker_p04` 容器。

### 5. 更强 Proposer 是否显著减少了无效或错误候选？
- **状态**：`被反证`（在当前单题双模型对照中未观察到该收益）。
- **证据**：在完全相同的失败前提、测试反馈、工具集与 18 次调用预算下（`experiments/p04c/proposer_comparison.json`）：
  - `GLM-5.3-Flash`（`M1`）：`7` 次调用、`11` 次工具操作、`1` 次 `run_public_tests`，耗费 **`0.0618` 元**，交付 `be959e32`：**Gate 1 PASS、Gate 2 公开 `12/12` + 隐藏 `6/6`、Gate 3 PASS**（QuantEvo 首个三门控全通自主候选）。
  - `GLM-5.3`（`M2`）：`3` 次调用、`9` 次工具操作、**`0` 次 `run_public_tests`**，耗费 **`0.2091` 元**，在 Round 1 只读查看文件后，Round 2 未调用 `write_file`/`edit_file` 即直接输出长达 2,878 token 的 `final` 声明已重写脚本并修正路径，实际工作副本与原缺陷代码完全一致（仅换行差异），被独立三门控当场拦截（公开 `9/12`、隐藏 `5/6`、Gate 3 FAIL）。

### 6. 候选失败主要来自模型、工具环境、预算还是任务设计？
- **状态**：`已独立验证`（四因素可清晰解耦）。
- **证据**：
  1. **工具环境与契约**曾是 P04-b 的决定性瓶颈：P04-c 补齐 1-based 行号 `read_file`、单轮 6 动作、12 轮/18 调用预算、准确 `/checks/<name>.py` 挂载契约与隔离 `run_public_tests` 后，同一轻量模型 `GLM-5.3-Flash` 立刻从 P04-b 的 `9/12 + 路径失败` 跃升为 `18/18 + Gate 3 全通`。
  2. **模型工具纪律与协议护栏缺失**导致了 `GLM-5.3` 的失败：NovaHarness `Agent` 允许在未执行任何编辑或测试工具时接受 `{"final": ...}`，放大了强推理模型“口头总结替代实际写盘”的倾向。
  3. **研究运行预算交互**导致了 `CAND` 在 L1 的唯一失利：`blk1-open_liquidity_dev-CAND-ddc254e1` 在第 14 次调用时 `/checks/trials_reconcile.py` 已成功捕获 `4 != 3` 错误，但无第 15 次调用修正 `claims.json`。
  4. **基础设施边界缺陷**在首轮 L1 中短暂暴露（`read("/evaluate.py")` 源码触发 `malformed_receipt_json`），已及时修复并独立归档 6 场受影响运行（`experiments/p04c/runs_pre_fix_receipt_marker/`），绝不混计为模型失败。

### 7. 已有候选是否通过自主修复达到独立语义要求？
- **状态**：`已独立验证`。
- **证据**：`M1` 自主修复版本 `repair-M1-reporting-M1-c01-trials-reconcile-4f349ec1-be959e32`（`experiments/p04c/certificates/repair-M1-reporting-M1-c01-trials-reconcile-4f349ec1-be959e32.json`）在隔离 Docker 中通过全部 **12/12 公开语义测试**（修复 `zero_empty`, `malformed_tail`, `missing_statistics`）、全部 **6/6 未向 Proposer 公开的隐藏边界反例**（`bool_true_trials`, `negative_trials`, `non_dict_line`, `days_zero`, `days_bool`, `duplicate_eval_reconcile`），以及 **Gate 3 字面命令 `python /checks/trials_reconcile.py` 退出码 0 + 离线 Pi 注入可达性检查**。代码完全由 `GLM-5.3-Flash` 自主编写，Coding Agent 零代写。

### 8. 合法候选能否真正进入完整实验流程？
- **状态**：`已独立验证`。
- **证据**：`quantevo/p04c/admission_c.py` 统一三门控 `VerificationCertificate` 与失败关闭校验 `verify_certificate_for_experiment()`（绑定候选哈希、父版本、测试套件版本与目录实时重新哈希）：
  - **负向测试**：P04-b 缺陷候选 `4f349ec1` 与 P04-c `M2` 失败候选 `bf1458a3` 均被拒绝进入受控实验；对合法证书目录改动 1 字节即触发 `candidate_bundle_hash_mismatch` 拒绝。
  - **正向测试**：离线合成测试夹具（显式标记 `is_synthetic_test_fixture=True`，见 `tests/test_p04c.py`，不计入自主成果）与真实自主候选 `be959e32`（`experiments/p04c/certificates/repair-M1-reporting-M1-c01-trials-reconcile-4f349ec1-be959e32.json`）均顺利通过准入校验并驱动隔离 Docker Pi 研究运行器完成完整 16+4 场受控实验。

### 9. 是否实际观察到了目标 Harness 机制？
- **状态**：`已独立验证`。
- **证据**：在真实受控实验中，宿主机独立审计 `controller.json` 证实：
  - `GLM-5.3-Flash` 候选臂 **8/8（100%）** 主动执行了 `python /checks/trials_reconcile.py`（`H0` 臂 `0/8`）；
  - `DeepSeek-V3.2` 跨模型候选臂在交付的 `amount_dev` 上亦主动调用了 `/checks/trials_reconcile.py`（`1/2`，另一场 `open_liquidity_dev` 未交付）；
  - 在 `l1-blk1-open_liquidity_dev-CAND-ddc254e1` 和 `xm-M0-amount_dev-CAND-31ac646f` 中，检查脚本均在运行末期实时检出了真实次数差异（但两场均随即撞上 14 次调用上限）；而在 `l2-blk0-open_vol_rev_val-CAND-dfd6d9e4`（`tracked=4, decl=4`）与 `l2-blk1-open_vol_rev_val-CAND-d0f4991e`（`tracked=2, decl=2`）中均完整通过。

### 10. Level 1 与 Level 2 是否具有真实可比较结果？
- **状态**：`已独立验证`（小样本统计功效有限，已标注 Wilson 95% CI）。
- **证据**（`experiments/p04c/controlled_rsi_experiment.json`，全部 `16/16` 零基础设施故障、`16/16` 执行通过）：

| 层级与任务 | H0 有效完成率 (95% CI) | CAND (`be959e32`) 有效完成率 (95% CI) | 次数差异 (H0 vs CAND) | 费用比 (CAND/H0) | 机制触发 (CAND) |
|---|---|---|---|---|---|
| **Level 1** (`amount_dev`, `open_liquidity_dev`, 8 场) | `3/4 = 75.0%` `[0.301, 0.954]` | `3/4 = 75.0%` `[0.301, 0.954]` | `1/4` vs `1/4` | `1.414×` (`0.230` vs `0.163` 元) | `4/4 (100%)` |
| **Level 2** (`amihud_val`, `open_vol_rev_val`, 8 场未见任务) | `2/4 = 50.0%` `[0.150, 0.850]` | **`4/4 = 100.0%`** `[0.510, 1.000]` | **`2/4` vs `0/4`** | **`0.674×`** (`0.273` vs `0.406` 元) | `4/4 (100%)` |
| **合并 16 场**（4 区组 × 4 任务） | `5/8 = 62.5%` `[0.306, 0.863]` | **`7/8 = 87.5%`** `[0.529, 0.978]` | **`3/8` vs `1/8`** | **`0.886×`** (`0.504` vs `0.568` 元) | **`8/8 (100%)`** |
| **跨模型对照 `M0`** (`DeepSeek-V3.2`, 4 场) | `1/2 = 50.0%` | `0/2 = 0.0%`（均 `agent_limit`） | `0/1` vs `1/1`（已交付场） | `1.053×` (`0.456` vs `0.433` 元) | `1/2` |

- NovaHarness 上游 `factorial_fit.fit` 在 L1 给出 `effect = 0.00, se = 0.3162, z = 0.00`。严格两级门控判定 L1 未达 `valid_delta >= 1` 与 `cost_ratio <= 1.25`。

### 11. 是否已经出现可信 H1 或影子 H1 的证据？
- **状态**：`证据不足`（尚不构成正式 H1 或影子 H1，严格保留 `H0`）。
- **证据**：虽然 `be959e32` 在未见验证任务 Level 2 呈现强正向信号（`4/4` vs `2/4`，`0` 次数冲突，成本反降 `32.6%`）且合并 16 场提升 `+25pp`，但：(a) 预注册 Level 1 筛选未通过硬门控（`rejected_level1`）；(b) 合并样本量 `n=8` 对的 Wilson 95% 置信区间显著重叠（`[0.306, 0.863]` vs `[0.529, 0.978]`）；(c) 单机环境仍缺乏组织独立的私有测试保管者（`qe-p03-private-synthetic` 保持封存未挂载）。遵循“不因阶段目标降低准入要求”原则，**正式基线严格保留 `H0`**，并将 `be959e32` 标记为“机制已验证、建议在下一轮结合调用预算余量提示后开展更大样本确认实验”的潜力候选。

### 12. Agent 的开放式量化研究是否更深入、更有价值？
- **状态**：`已实际运行` / `初步观察`。
- **证据**：相较 P04-b 仅单次挖掘短周期量价因子，P04-c 的两场 20 轮连续研究（`experiments/p04c/open_continuous_research.json`）实现了显著深化：
  - **`open_cond_rev_dev`（`ffa24a21`）**：围绕 5 日反转条件性连续执行 5 次真实评估（H1 基准 `-ret5` → H2 股票波动率乘积 → H3 流动性不稳定乘积 → H4 高市场波动率门控 → 回归预注册 H1），**4/4 中间代码快照经独立前缀检验全部纯净**，在所有条件变体均未达显著性后拒绝事后翻号、诚实提交 `insufficient`（同时在 `H0` 下自然重现了“把 4 个唯一信号误报为 `trials=4` 而非 5 次归档评估”的真实语义冲突）。
  - **`open_falsify_dev`（`7832046f`）**：自主构建无泄漏逐日横截面 OLS 残差化检验，直接证伪了 P04-b 的流动性不稳定因子增量价值（`RankIC = +0.00013, t = 0.0147`）。同时暴露出一项细粒度统计裁决偏差：Agent 将近零效应标注为 `opposes` 而非协议规定的 `insufficient`。

### 13. 本轮获得了哪些能够长期复用的金融研究资产？
- **状态**：`已实现` / `初步观察`（全部属于开发期探索性或已反证资产，**不宣称实盘可交易 Alpha**）。
- **证据**：已结构化归档至 `experiments/p04c/research_assets/`（`hypothesis_registry.json`, `factor_registry.json`, `experiment_registry.json`）：
  1. `FAC-P04C-LIQ-RESID-01`（`HYP-P04C-01`）：残差化流动性不稳定反证代码与证据（`开发期已反证`，说明原信号与 `vol10`/`ret5` 高度冗余且跨年不稳定）。
  2. `FAC-P04C-REV5-BASE-01`（`HYP-P04C-02`）：5 日反转及其股票波动率/流动性/市场波动率条件变体完整 5 轮对比记录（`开发期负结果保留`，揭示高波动输家呈现延续性而非反转 `RankIC=-0.0209`）。
  3. `FAC-P04C-AMIHUD15-01`（`HYP-P04C-03`）：15 日 Amihud 非流动性验证基准代码（`RankIC=+0.0487`，明确标注缺乏市值/行业中性化与交易成本约束，仅作方法论基准）。
  4. `22` 场干净研究运行的完整实验索引与 `6` 条结构化 Experience Ledger 经验记录。

### 14. 当前是否具备进一步 Agent Learning 的条件？
- **状态**：`尚未验证` / `受到授权或资源限制`（**当前不具备正式 SFT/DPO/RL 训练条件**）。
- **证据**（`experiments/p04c/learning_readiness/audit.json`）：本轮新增 22 条干净轨迹与 1 组高质量 Proposer 自修复三元组（`4f349ec1` → `M1` 成功修复 `be959e32` vs `M2` 幻觉提交 `bf1458a3`），已按 T17 严格区分模型能力错误、预算耗尽、统计裁决语义偏差与基础设施缺陷（6 场预修复运行明确隔离不计负样本）。但距离正式模型训练仍有四大阻塞：(1) 样本规模不足（约 80 条累计干净轨迹）；(2) 托管模型输出（SiliconFlow 上 GLM/DeepSeek）的训练与再分发条款需合规确认；(3) 真实行情数据的衍生训练授权边界；(4) 缺少组织独立的私有盲测集以防训练过拟合评测。

### 15. 下一阶段最值得投入资源的研究问题是什么？
- **状态**：结合 T18 路径判别（当前处于 **Case B 局部突破 + Case D 数据/评测扩展需求** 交汇点），提出三项最高投入产出比的建议（等待负责人评审后执行，**不自动晋级 H0 或启动 P05**）：
  1. **给 Proposer 加装确定性“编辑+自测”最终门控并复测高能力模型**：在 NovaHarness `Agent` 包装器中禁止零编辑/零 `run_public_tests` 时提交 `final`（直接消除 `GLM-5.3` 幻觉提交），并以 `be959e32` 的真实 L1 教训（第 14 轮抓错却耗尽预算）为输入，测试能否自主提出“**调用预算余量感知 + 提前触发检查**”与“**`opposes` vs `insufficient` 裁决口径核查**”的组合改进，进而开展更大样本（如 `n=6` 区组）的确认性对照以验证首个可信影子 H1。
  2. **扩充基础金融字段与时间跨度（T18 Case D）**：当前 2 年 CSI500 面板缺少市值、行业、涨跌停/停牌与换手率字段，限制了风险中性化与可交易性检验。建议向负责人申请引入脱敏后的多年度（5—8 年）含市值/行业/交易状态字段面板，继续严格运行在 `TrustedStatsService` 签名回执边界下。
  3. **建立组织独立的私有盲测执行流程**：为 `qe-p03-private-synthetic` 或新私有测试集配置独立保管账号/CI 运行器，补齐从“影子准入”迈向“正式跨版本递归自进化（H1 → H2）”的最后一块可信拼图。
