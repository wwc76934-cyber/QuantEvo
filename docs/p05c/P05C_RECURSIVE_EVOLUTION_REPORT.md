# QuantEvo P05-C — Track C/D/E 递归 Harness 进化与受控对照报告 (`P05C_RECURSIVE_EVOLUTION_REPORT.md`)

- **核心谱系产物**：[rsi_lineage_p05c.json](file:///C:/Users/18137/.gemini/antigravity/worktrees/QuantEvo/human_supervised_rsi/experiments/p05c/rsi_lineage_p05c.json)
- **受控实验明细**：[controlled_rsi_round1.json](file:///C:/Users/18137/.gemini/antigravity/worktrees/QuantEvo/human_supervised_rsi/experiments/p05c/controlled_rsi_round1.json)、[controlled_rsi_round2b_crossgen.json](file:///C:/Users/18137/.gemini/antigravity/worktrees/QuantEvo/human_supervised_rsi/experiments/p05c/controlled_rsi_round2b_crossgen.json)
- **冻结模型配置**：Research Agent 固定为 `zai-org/GLM-5.3-Flash`（`temperature=0.4`）；Attribution & Proposer 固定为 `deepseek-ai/DeepSeek-V4.1-Flash`（1M 上下文）；全程 **0 次 `DeepSeek-V3.2` 调用**。
- **正式生产基线 `H0`**：`0cf4bf78540051dffde64c7459afeee317034c838e33036bcab19837c62cf5d6`（**严格冻结未改动**）。
- **上游 NovaHarness 复用**：锁定版本 `86983a3b6a4fea2191ffa719022cbeb767397e4f`，真实调用 `item_contrast.compact`、`attr_agent`、`minibatch.freeform_proposer.Work`、`minibatch.bundle` 与 `minibatch.factorial_fit.fit(..., se="cluster_question")`。

---

## 1. 新 Proposer（`DeepSeek-V4.1-Flash`）专项能力验证与 Stage 1 基线

在进入正式 RSI 前，我们先对 `deepseek-ai/DeepSeek-V4.1-Flash` 进行了两项专项验证（[stage1_v41_and_dev_baseline.json](file:///C:/Users/18137/.gemini/antigravity/worktrees/QuantEvo/human_supervised_rsi/experiments/p05c/stage1_v41_and_dev_baseline.json)）：
1. **TypeScript 工程修复与真实行为测试**：直接将 P05-B 历史缺陷候选 `R1B`（`bb53c0b8`，`auditBash` 内吞异常 + 死代码）交予 `DeepSeek-V4.1-Flash`，仅耗时 7 次调用、费用 **¥0.2125**，即自主完成根因修复并通过 `quantevo/pi:p02` 容器内 **4/4 真实 Node/TS 行为测试**。
2. **Research Agent 对比（`dev_amp_vol_16y`）**：`DeepSeek-V4.1-Flash` 取得 `valid=True, quality_v2=1.000`（18/22 次调用、554.3s、¥0.8041），显著高于 `GLM-5.3-Flash` 在该任务上的 780s 超时表现（`valid=False, quality_v2=0.384`, ¥0.1142）。为在剩余 ¥31.55 预算内完成大规模受控配对并保留充足非饱和改进空间，我们按协议冻结 **`GLM-5.3-Flash` 作为 Research Agent**，严格隔离模型能力差异与 Harness 进化效应。
3. **`R0-C` 在 4 项 Development Set 上的真实瓶颈**：仅 `dev_falsify_volshock_16y` 主动证伪有效完成（`q2=0.960`, 450.5s）；其余 3 项（`dev_liq_crowding_16y`、`dev_amp_vol_16y`、`dev_multileg_strat_16y`）均在已执行 3–6 次 16 年评估与 0–3 次回测后因未提前落盘核心交付物而触及 780s 墙钟超时（`q2=0.370–0.450`）。

---

## 2. Harness 版本谱系（严格区分人工修复、影子晋级与跨代尝试）

```text
Formal Production H0 (0cf4bf78..., FROZEN IMMUTABLE)
  └─ [P05-B Human Integration] R0 (820a6ca5...)
       └─ [P05-C Track A Human Engineering Fixes] R0-C (6a388856..., NOT RSI gain)
            ├─ [Cosmetic Control] R0-C_SHAM (7d524105..., 1 HTML comment, noise calibration)
            └─ [Round 1 Autonomous Proposer: DeepSeek-V4.1-Flash]
                 R1_CAND -> ADMITTED AS R1_shadow (27678933..., 1 file: extensions/qe-harness-p05c.ts)
                 ├─ [Round 2A Cross-Gen] blocked_pre_rollout (`no_files_changed` JSON truncation)
                 └─ [Round 2B Cross-Gen, strictly inheriting 27678933...]
                      R2B_CAND (897c740e..., 1 file: extensions/qe-harness-p05c.ts)
                      -> REJECTED_RETAIN_PARENT (R1_shadow retained; NO fake R2!)
```

---

## 3. Round 1：`R0-C -> R1_CAND`（10 对 AB/BA Selection 对照 + 5 场 Sham 校准）

### 3.1 自主机制与四闸门预筛
- **候选 ID**：`p05c-round1-P_DSV41-p05c-r1-runtime-smoke-evidence-digest-27678933`
- **精准单文件工程改动（零提示词膨胀）**：Proposer 实际吸收了 `Harness Evolution Memory` 中 P05-B `R1A` 20.6 KB 提示词膨胀退化的教训，**仅修改 [extensions/qe-harness-p05c.ts](file:///C:/Users/18137/.gemini/antigravity/worktrees/QuantEvo/human_supervised_rsi/experiments/p05c/candidates/p05c-round1-P_DSV41-p05c-r1-runtime-smoke-evidence-digest-27678933/files/extensions/qe-harness-p05c.ts)**，植入两项运行时机制：
  1. **渐进状态感知烟雾闸门（30%/40% 预算检查点）**：在预算已耗 30% 且尚无已注册评估时强制先完成最小因果因子注册，避免探索过久导致 780s 超时且零有效产物；
  2. **自动回执证据摘要（`[evidence-digest]`）**：每次 bash 调用返回后自动读取 `.qe_archive/experiments.jsonl` 与 `backtests.jsonl`，直接向 Agent 展示签名统计数字并精确标出缺失的证据维度（增量残差 t、子时期均值、换手率、2x 费用压力、ExPost_Beta）。
- **四闸门预筛**：Premise、Canonical/Reward-Hacking Guard、**4/4 真实 Docker Node/TS 行为测试**及控制面 HMAC 证书全部通过。

### 3.2 10 对 AB/BA 受控结果与 Sham 噪声校准（冻结双记忆快照）

| 指标 | `R0-C`（Parent） | `R1_CAND`（Autonomous） | 配对差值 / 比值 | `R0-C_SHAM`（5 场噪声对照） |
|---|---:|---:|---:|---:|
| 配对数 / 运行数 | 10（5 `PARENT_FIRST`, 5 `CAND_FIRST`） | 10 | 6 胜 / 3 负 / 1 平 | 5（每项 Selection 任务 1 场） |
| 有效完成率 (`valid`) | `5/10`（50.0%） | **`6/10`（60.0%）** | `+10.0 pp` | `0/5`（0.0%） |
| 平均 `quality_v2` | `0.6765` | **`0.7332`** | **`+0.0567`** | `0.2890`（相对 R0-C 首轮 `-0.4470`） |
| 配对 Bootstrap 95% CI / t | — | — | **`[-0.1360, +0.2395]`** (`std=0.3171, t=0.565`) | `[-0.6470, -0.2260]` (`t=-3.571`) |
| NovaHarness 聚类回归 (`se="cluster_question"`) | 基线 | `effect = +0.0567` (`se=0.0999, z=+0.57`) | — | `effect = -0.3875` (`se=0.1048, z=-3.70`) |
| 致命违规运行数 | `5` | **`4`** | **`-1`** | `5` |
| 真实活跃机制触发 | — | **`9/10` 场**（`[evidence-digest]` 111 次、烟雾/紧急告警 19 次） | 真实触发确认 | — |
| 合并模型费用 / Token / 墙钟 | `¥1.6350` / 1.725M / 6977s | `¥2.0207` / 2.043M / 6911s | **`cost_ratio = 1.2360`**（墙钟反降 `-65.5s`） | `¥0.6389` |

### 3.3 六维能力拆解与分任务负迁移审查

| 评测维度 | `R0-C` | `R1_CAND` | Delta |
|---|---:|---:|---:|
| `financial_correctness` | `0.5900` | **`0.7200`** | **`+0.1300`** |
| `research_depth` | `0.6500` | **`0.7500`** | **`+0.1000`** |
| `evidence_utilization` | `0.8000` | `0.7600` | `-0.0400` |
| `strategy_research_quality` | `0.7250` | `0.6750` | `-0.0500` |
| `research_autonomy` | `0.7600` | **`0.8200`** | **`+0.0600`** |

- **分任务表现**：`R1_CAND` 在 4/5 项 Selection 任务上优于 `R0-C`（`sel_bp_lowvol_strat_16y +0.242`、`sel_quality_turn_16y +0.227`、`sel_causal_regime_mom_16y +0.1025`、`sel_turn_accel_falsify_16y +0.020`），但在 **`sel_downside_beta_16y` 上出现单次负迁移（`-0.308`，重复 2 因超时 `0.384` vs `1.000`）**。
- **准入判定与诚实统计评级**：`R1_CAND` 通过全部 **8/8 项事前冻结影子准入门槛**，正式晋级为开发影子父版本 **`R1_shadow`**（`agents/p05c/r1_shadow/`，SHA-256 `27678933...`）。然而由于二元超时导致配对标准差高达 `0.3171`，95% Bootstrap CI `[-0.136, +0.2395]` 跨零且聚类 `z=+0.57`，我们诚实将其定级为 **`preregistered_shadow_admitted_exploratory_ci_crosses_0`**——即“达到事前影子准入标准、但尚未构成统计学显著证明的探索性正向增益”。
- **Sham 对照的关键方法学警示**：完全无机制差别的 `R0-C_SHAM` 在独立时段运行中竟出现 `0/5` 有效完成与 `-0.3875 (z=-3.70)` 的剧烈下滑，直接暴露出**外部 API 响应延迟波动在 780s 墙钟截断下会产生巨大的非配对时段混杂噪声**；这证明任何非配对前后对比均不可信，必须严格坚持 AB/BA 同步配对设计。

---

## 4. Round 2 跨代递归进化：`R1_shadow -> R2`（严格继承真实父版本）

### 4.1 Round 2A：前置静态闸门精准拦截
`DeepSeek-V4.1-Flash` 首次继承 `R1_shadow` 生成提案时，因试图在单次工具调用中重写整份 TypeScript 扩展而发生 3 次 JSON 输出截断（`unparseable reply`），导致工作副本未发生实际改动（`no_files_changed`），在进入昂贵 rollout 前即被静态闸门拦截（`blocked_pre_rollout`）。该工程教训随后写入 `harness_memory.json`。

### 4.2 Round 2B：严格继承 `R1_shadow` 的真实跨代受控实验（10 对 AB/BA）
- **候选 ID**：`p05c-round2b_crossgen-P_DSV41-p05c-r2b-headtohead-earlysave-crossgen-897c740e`（父哈希严格锁定 `R1_shadow = 27678933...`）。
- **自主机制（仍仅改 1 文件 `extensions/qe-harness-p05c.ts`）**：完整保留 `R1_shadow` 机制，针对 Round 1 暴露的 `strategy_research_quality (-0.05)` 与残余超时问题，叠加 (a) `distinct_backtest_sha256` 头对头回测计数、(b) `fee_2x` 数值接地提示与 (c) `55%` 墙钟（430s）`EARLY_SAVE` 提前落盘提醒；通过 **4/4 真实 Node/TS 行为测试**与控制面 HMAC 认证。
- **10 对 AB/BA 受控结果（`R1_shadow` vs `R2B_CAND`）**：

| 指标 | `R1_shadow`（Gen 1 Parent） | `R2B_CAND`（Gen 2 Candidate） | 配对差值 / 结论 |
|---|---:|---:|---|
| 有效完成率 (`valid`) | `4/10`（40.0%） | `2/10`（20.0%） | `-20.0 pp`（5 胜 / 5 负） |
| 平均 `quality_v2` | **`0.5000`** | `0.4755` | **`-0.0245`**（Bootstrap 95% CI `[-0.2218, +0.1548]`, `t=-0.237`） |
| NovaHarness 聚类回归 (`se="cluster_question"`) | 基线 | `effect = -0.0245` (`se=0.0798, z=-0.31`) | 无正向增益 |
| 致命违规运行数 | `6` | `7` | `+1`（违规增加） |
| 分维度 Delta | — | — | `evidence_utilization +0.04`、`autonomy +0.04`，但 **`strategy_research_quality -0.10`**、`financial_correctness -0.0575` |
| 合并费用 | `¥1.7238` | `¥1.7806` | `cost_ratio = 1.0329` |
| **事前准入判定** | **保留 `R1_shadow`** | **拒绝 `R2B_CAND`** | `rejected_retain_parent`（未强行制造名义 `R2`） |

### 4.3 Round 2B 极具价值的机制性发现：拥塞止损 vs 正常深度权衡
拆解 Repeat 1（`p0–p4`，SiliconFlow 响应延迟高峰时段）与 Repeat 2（`p5–p9`，延迟恢复正常时段）呈现鲜明的机制分化：
- **Repeat 1（高延迟拥塞期）**：`R2B_CAND` 在 **5/5 对**上全面击败 `R1_shadow`（`+0.160, +0.224, +0.120, +0.446, +0.106`），因为 `55% EARLY_SAVE` 在超时前保住了部分产物；
- **Repeat 2（正常延迟期）**：**`R1_shadow` 在 5/5 对上全面反杀 `R2B_CAND`**（`R1_shadow` 取得 4/5 有效完成含 3 个 `1.000` 满分，而 `R2B_CAND` 仅 2/5 有效完成），因为过于激进的 `55% EARLY_SAVE` 过早打断了深度研究与头对头回测构建，导致 `strategy_research_quality` 下降 `-0.10`。

这一反例真实揭示了固定阈值静态规则的局限：**高延迟时的保底机制在正常吞吐下会产生深度负迁移**，而严格的事前门槛成功阻止了退化版本晋级。
