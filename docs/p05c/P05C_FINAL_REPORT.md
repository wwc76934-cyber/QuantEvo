# QuantEvo P05-C 最终总结报告 (`P05C_FINAL_REPORT.md`)

- **项目仓库**：`https://github.com/wwc76934-cyber/QuantEvo`
- **开发分支**：`p05c/reliable-recursive-harness-evolution`（基于 P05-B `59bba0667bb7e35f23b015428a30f4980796c992`）
- **正式生产父 Harness `H0`**：`0cf4bf78540051dffde64c7459afeee317034c838e33036bcab19837c62cf5d6`（**严格冻结未改动**）
- **开发影子父 Harness `R1_shadow`**：`276789332ec1dcb6d7dfb49133617de9abbb8c17990fa98486e7977e1e2c9136`（仅用于研究期影子进化）
- **锁定上游 NovaHarness**：`86983a3b6a4fea2191ffa719022cbeb767397e4f`（未修改）
- **禁用模型核验**：`DeepSeek-V3.2` 全程 **0 次调用**（配置、会话、Gateway 三层硬封禁）。
- **零模型权重训练**：全程固定基础模型权重（无 SFT/LoRA/DPO/GRPO/RL）。

---

## 1. 执行摘要与预算审计（`experiments/p05c/accounting.json`）

P05-C 严格在 P05-B 剩余授权额度（`50.00 - 18.444052 = 31.555948 CNY`，硬上限锁死 **`31.55 CNY`**）内执行，**未新增任何付费额度**：

| 审计项目 | 数值 | 核验状态 |
|---|---:|---|
| P05-C 隔离账本 (`p05c.db`) 总票据数 | `945` 笔 | `898` 已结算 + `42` 保守计费不确定 + `5` 未计费瞬时/连接错 |
| 已结算实耗 (`settled_cny`) | `¥12.386110` | `11,196,407` Tokens |
| 不确定请求保守占用 (`uncertain_conservative_cny`) | `¥3.610841` | `2,384,728` Tokens |
| **P05-C 保守总消耗 (`total_conservative_cny`)** | **`¥15.996951`** | **远低于 ¥31.55 上限（仍结余 ¥15.553049）** |
| **P05-B + P05-C 合并保守消耗** | **`¥34.441003`** | **低于原 ¥50.00 授权总额** |
| 预算预占越界 (`bound_violations`) | **`0`** | 945/945 零越界 |
| `DeepSeek-V3.2` 调用次数 | **`0`** | 彻底停用核验通过 |
| 分模型明细（已结算 `ledger.jsonl`） | `DeepSeek-V4.1-Flash`: 88 calls / `¥4.4536`；`GLM-5.3-Flash`: 843 calls / `¥10.3634` | 账实一致 |
| 密钥 / 真实 A 股代码泄露扫描 | **`0` 处泄露** | `scripts/p05c_verify.py` 通过 |

### 六份交付报告索引
1. [P05C_ENGINEERING_FIX_REPORT.md](file:///C:/Users/18137/.gemini/antigravity/worktrees/QuantEvo/human_supervised_rsi/docs/p05c/P05C_ENGINEERING_FIX_REPORT.md)（Track A1–A4 工程修复、真实 Node/TS 行为测试与 `R0-C` 基线）
2. [P05C_EVALUATOR_VALIDATION_REPORT.md](file:///C:/Users/18137/.gemini/antigravity/worktrees/QuantEvo/human_supervised_rsi/docs/p05c/P05C_EVALUATOR_VALIDATION_REPORT.md)（Track B1–B4 证据型 Evaluator V2、7 类对抗验证与 34 场 P05-B 迁移重评）
3. [P05C_BENCHMARK_PROTOCOL.md](file:///C:/Users/18137/.gemini/antigravity/worktrees/QuantEvo/human_supervised_rsi/docs/p05c/P05C_BENCHMARK_PROTOCOL.md)（Track D4/F 12 项全新三集划分、防污染与事前准入协议）
4. [P05C_RECURSIVE_EVOLUTION_REPORT.md](file:///C:/Users/18137/.gemini/antigravity/worktrees/QuantEvo/human_supervised_rsi/docs/p05c/P05C_RECURSIVE_EVOLUTION_REPORT.md)（Track C/D/E Round 1 + Sham + Round 2A + Round 2B 跨代受控实验）
5. [P05C_INDEPENDENT_EVALUATION_REPORT.md](file:///C:/Users/18137/.gemini/antigravity/worktrees/QuantEvo/human_supervised_rsi/docs/p05c/P05C_INDEPENDENT_EVALUATION_REPORT.md)（Track A2/D4/F/G 真实 Pi 隐藏托管评测、开放量化研究与双记忆迁移）
6. **本文（`P05C_FINAL_REPORT.md`）**（综合结论、12 项必答研究问题与可复现说明）

---

## 2. 十二项必答研究问题（P05-C Section 12 — 逐项诚实作答）

### 1. 当前最适合 QuantEvo 各角色的前沿基础模型是什么？
基于 SiliconFlow 实时目录核验（58 个在线模型）与实测表现（全程禁用 `DeepSeek-V3.2`）：
- **Harness Proposer & Diagnosis Attribution**：**`deepseek-ai/DeepSeek-V4.1-Flash`**（1M 上下文，¥2.00/M 输入、¥8.00/M 输出）。专项验证中仅 7 次调用（¥0.21）即修复历史 `R1B` TypeScript 漏洞并通过 4/4 真实 Node/TS 行为测试；在 Round 1 与 Round 2B 均成功生成单文件精准运行时扩展补丁并通过全部行为测试。唯一注意点是需引导其使用小步 `edit_file` 避免单次整文件重写截断。
- **高性价比高频 Research Agent**：**`zai-org/GLM-5.3-Flash`**（¥0.80/M 输入、¥2.80/M 输出，单场 16 年研究仅 ¥0.12–0.22），适合大样本受控实验与日常探索，但在复杂多因子任务上受 780s 墙钟下吞吐波动影响明显。
- **高能力单次深度 Research Agent**：**`deepseek-ai/DeepSeek-V4.1-Flash`** 在 `dev_amp_vol_16y` 上以 `1.000` 满分一次通过（vs `GLM-5.3-Flash` `0.384` 超时），但单场费用约 5–7 倍（¥0.80），适合作为关键专题深度研究或高难复核模型；账户中同时核验在线的 `deepseek-ai/DeepSeek-V4-Pro` 与 `moonshotai/Kimi-K2.7-Code` 可作为后续旗舰备选。

### 2. Agent 最核心的研究能力瓶颈是什么？
结合 12 项全新 16 年 CSI500 任务与 50+ 场真实 Pi 容器运行记录，最核心瓶颈并非“写不出因子代码”，而是三类高阶研究工程瓶颈：
1. **墙钟与资源节奏失控（首要致命瓶颈）**：在 `R0-C` Dev 基线上 3/4 任务均在完成 3–6 次 16 年评估和 0–3 次回测后，因未及时落盘核心交付物而触及 780s 墙钟超时导致得分腰斩（`0.95 -> 0.37–0.45`）。
2. **结构多样性与策略头对头对照不足**：反复微调同一因子表达式而非提出实质不同 AST 结构假设（`insufficient_substantive_hypothesis_diversity`），或未对单腿与组合执行头对头 0x/1x/2x 回测对比。
3. **跨时段 API 延迟敏感性**：在固定 780s 墙钟下，外部模型接口响应延迟的波动会将同一 Harness 的有效完成率从 80% 拉低至 0%（见 `R0-C_SHAM` 与 Round 2B Rep 1 vs Rep 2）。

### 3. 哪些瓶颈可以通过 Harness 优化解决？
本阶段真实受控实验证明，以下问题可通过**零膨胀的运行时扩展（Pi Extension）**有效改善：
- **确定性合约执行与防截断保护**（前置拦截 `head -c`、自动同步 `trials`）；
- **研究深度与证据覆盖引导**：Round 1 的 `R1_shadow` 通过状态感知烟雾闸门与每次工具返回自动注入的 `[evidence-digest]`，在 Selection 集上提升 `research_depth +0.1000`、`financial_correctness +0.1300`，并在全新未见隐藏集上复现 `research_depth +0.1111`；
- **减少冗余试探与费用**：`Harness Evolution Memory` 成功阻止 Proposer 重复提示词膨胀与整文件截断；`Financial Memory` 在换手证伪任务上减少 4 次调用与 58.6% 费用。

### 4. 哪些瓶颈属于基础模型自身能力边界？
- **高延迟下的长链路规划稳定性与一次成型率**：在 `dev_amp_vol_16y` 同等 `R0-C` 下，`DeepSeek-V4.1-Flash` 直接达成 `1.000` 而 `GLM-5.3-Flash` 仅完成 10 次调用即耗尽 780s 墙钟；仅靠 Harness 无法消除基础模型单步推理延迟与复杂多腿组合一次性构思能力的差距。
- **开放策略任务中的先验锚定**：提供历史成功低换手配方后，弱/快模型容易陷入模仿而非创新（Track G `dev_multileg_strat_16y` 冗余试探反增 `2 -> 4`）。
- **Proposer 超长单次编辑的 JSON 结构保真度**：Round 2A 中 `DeepSeek-V4.1-Flash` 尝试整文件输出时发生 3 次 JSON 截断。

### 5. Agent 是否具备自主修改自身 Harness 的工程能力？
**具备，且显著强于上一阶段。** `DeepSeek-V4.1-Flash` 在无任何人工代写补丁的情况下，连续完成：
- 专项验证：定位并修复历史 `R1B` TypeScript 吞异常与死代码；
- Round 1：精准单文件演化 `extensions/qe-harness-p05c.ts`（`27678933`）；
- Round 2B：严格基于 `R1_shadow` 叠加头对头回测去重计数与提前落盘机制（`897c740e`）。
所有补丁均为真实可执行 TypeScript 工程代码，而非空泛的 Prompt 堆砌。

### 6. 自主改进是否经得起真实行为测试？
**经得起，且真实行为测试已成为不可或缺的硬闸门。** 我们的容器内 Node/TS 行为测试驱动精准拦截了历史 `R1B` 的吞异常漏洞（`marker_created=true, threw_error=false`），同时验证了 `R1_shadow`（4/4 通过）与 `R2B_CAND`（4/4 通过）的真实前置拦截、异常透传、正常恢复与回执同步；而 Round 2A 的 `no_files_changed` 也在 rollout 前被静态闸门拦截，避免了无效算力浪费。

### 7. 改进是否能迁移至新的金融研究任务？
**存在部分维度正向迁移信号，但整体仍属探索性而非强稳健迁移。**
- 在 5 项全新 Selection 任务（10 对）上，`R1_shadow` 实现 `quality_v2 +0.0567`、`research_depth +0.1000`、`valid 5/10 -> 6/10`，在 4/5 项任务上胜出（但 `sel_downside_beta_16y` 出现单次超时负迁移）。
- 在 3 项全新未见 Hidden 任务上，`R1_shadow` 复现了 **`research_depth +0.1111`**（`0.6667 -> 0.7778`）与略快墙钟（`-40.9s`），综合 `quality_v2 +0.0133`（`0.7900 -> 0.8033`），但两臂有效完成数同为 `2/3`（在 `hid_skew_lowturn_16y` 与 `hid_liq_smooth_strat_16y` 互有胜负）。

### 8. 是否存在统计上可信的研究能力提升？
**诚实回答：尚未达到传统统计学显著水平（`p < 0.05`）。**
- Round 1（10 对 Selection）：点估计为正向 `+0.0567`，满足全部 8 项事前影子准入门槛，但因 780s 墙钟二元超时带来的高方差（`std = 0.3171`），95% 配对 Bootstrap CI 为 **`[-0.1360, +0.2395]`**，NovaHarness 任务聚类回归 `z = +0.57`（`se = 0.0999`），置信区间明显跨零。
- Round 2B（10 对跨代 Selection）：`delta = -0.0245`，95% CI `[-0.2218, +0.1548]`，聚类 `z = -0.31`，被诚实拒绝。
- 因此本阶段科学定论是：**获得了可复现的机制级正向探索信号与首个合规影子晋级版本 `R1_shadow`，但尚不足以宣称统计显著的能力跃升，亦不具备修改正式 `H0` 的证据强度。**

### 9. 是否实现真实的跨代递归继承？
**已完整跑通真实的跨代继承执行链路与受控检验，但尚未实现连续两代净正向晋级。**
- 第一代 `R0-C -> R1_shadow` 经全部 8 项事前门槛正式晋级并冻结于 `agents/p05c/r1_shadow/`（`27678933`）；
- 第二代 Round 2B（`897c740e`）**严格从 `R1_shadow` 真实文件继承**、通过 4/4 行为测试并完成 10 对跨代受控实验（`R1_shadow` vs `R2B_CAND`），最终因净分差 `-0.0245` 且致命违规 `+1` 被事前门槛诚实拒绝，系统自动回退保留 `R1_shadow`（`cross_generation_recursion_achieved = false`）。我们绝不强造名义 `R2`。

### 10. 是否具备通过持续研究经验实现进一步能力进化的潜力？
**具备清晰潜力，但前提是解决高方差噪声源与静态阈值局限。** 本阶段已实证两类正向经验学习闭环：
1. `Harness Evolution Memory` 成功将 P05-B 的“防膨胀”教训与 Round 2A 的“防整文件截断”教训直接转化为更高质量的工程补丁；
2. Round 2B 暴露出静态 `55%` 提前落盘阈值在“拥塞期救命（Rep 1 5/5 胜出）”与“正常期打断深度（Rep 2 5/5 落败）”之间的矛盾——这指向极具潜力的下一代演化方向：**基于实时单步响应延迟自适应调整节奏的动态 Harness**，以及将“研究超时续跑（`resume`）”真正接入自动研究闭环。

### 11. RSI 带来的能力收益是否超过额外成本？
**需区分“推理运行期成本”与“外循环研发成本”**：
- **推理运行期**：`R1_shadow` 在 Selection 集上成本比 `1.236x`（单场多花 ¥0.039）、Hidden 集上成本比 `1.125x`（单场多花 ¥0.020），墙钟反而略减，在频繁复用该 Harness 的长期研究场景下，边际运行成本极低；
- **外循环搜索成本**：本阶段完整跑通 2 代诊断/提案/55+ 场受控对照共投入 **¥16.00**，仅获得 `R1_shadow` 的探索性 `+0.0567`（Selection）与 `+0.0133`（Hidden）增益。在当前高方差、小效应的初期阶段，**短期 ROI 尚未覆盖外循环研发投入**，其核心价值在于验证了可靠的可进化闭环架构与高复用研究资产。

### 12. 当前 QuantEvo 距离真正可长期使用的自主量化研究平台还存在哪些差距？
1. **外部独立组织级盲测保管机制**：当前隐藏评测虽做到了零信息泄漏与真实容器执行，但仍为开发者本地托管（`organizational_isolation = false`），需独立第三方保管者与真正未暴露的增量实时市场样本（如 2026+ 持续前推面板）。
2. **外部 API 延迟与超时方差解耦**：当前 780s 墙钟截断将上游 API 抖动直接转化为二元研究失败（高达 `0.32` 标准差），必须将“LLM 网络等待时间”与“本地金融计算墙钟”分离计量，并在容器内原生支持自动断点 `resume`。
3. **金融数据合规外发边界与本地强模型替代**：真实受限行情衍生统计的云端处理仍需供应方书面许可；长期生产平台需支持强本地模型或经授权的企业私有部署模型。
4. **策略级研究深度升级**：当前已覆盖 16 年多因子增量、中性化、0x/1x/2x 回测与主动证伪，但距离生产级组合优化（风险模型、约束二次规划、多频率衰减、实时容量与冲击成本建模）仍有明确工程距离。
5. **Financial Memory 的防锚定检索机制**：需为知识库检索增加“反证优先 / 结构多样性提示”，避免 Agent 陷入对历史高 IC 配方的盲目复刻。

---

## 3. 可复现运行与离线验收命令

```powershell
# 1. 运行 P05-C 离线单元测试（零云端费用）
& 'D:\QuantProjects\QuantEvo\.lab\env\Scripts\python.exe' -m pytest -q tests/test_p05c.py

# 2. 运行 P05-C 端到端离线校验脚本（核验 H0 冻结、NovaHarness 锁版、零 DeepSeek-V3.2、预算账本、HMAC 证书、7 案例评测与零泄露）
& 'D:\QuantProjects\QuantEvo\.lab\env\Scripts\python.exe' -m scripts.p05c_verify

# 3. 历史阶段全量回归
& 'D:\QuantProjects\QuantEvo\.lab\env\Scripts\python.exe' -m pytest -q tests
```
