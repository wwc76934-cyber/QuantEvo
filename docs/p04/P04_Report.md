# QuantEvo P04 — Human-supervised Recursive Self-Improvement 阶段研究报告

2026-12-15 · 独立分支 `p04/human-supervised-rsi` · 基于 P03 提交 `bf75e55f3ea6acd44f9d9ddc5fb1e4ea1851b766` · 待独立评审

**核心结论：建议保留父基线 H0（`0cf4bf785400`），Round 1 与 Round 2 两个由模型自主生成的候选改动均在 Level 1 受控筛选中被拒绝，未晋级正式基线。** 本阶段首次完整跑通了真实模型驱动的 **“量化研究 Agent → 独立评测 → NovaHarness 自动诊断 → 自主 Proposer → 边界守卫 → 受控配对实验 → 两级准入/拒绝 → 经验库持久化 → 下一轮进化”** 两轮端到端 RSI 闭环（145 笔真实网关记录、8 场 Docker 隔离 Pi 实测、总保守记账 `4.557989` 元，低于获批 `8.00` 元硬上限），并在真实运行中发现了对未来 RSI 系统设计极具价值的四项核心现象。

[NovaHarness 集成说明](NovaHarness_Integration.md) · [复核手册](Runbook.md) · [学习准备度审计](Agent_Learning_Readiness.md) · [下一阶段计划](Next_Stage_Plan.md) · [账本核对](../../experiments/p04/accounting.json) · [经验库](../../experiments/p04/experience/ledger.json) · [D0/D1/D2 诊断基准](../../experiments/p04/diagnostics_benchmark.json)

---

## 一、证据状态边界声明

| 结论类别 | 本阶段明确状态 |
|---|---|
| NovaHarness 锁定接入 (`86983a3b`)、8 类网关故障隔离、共享区组隐藏探针、T04 实验链归档、Proposer 不可变边界守卫 | **已实现、已实际运行、已验证**（31/31 自动化测试 + 真实双轮闭环零基础设施中断） |
| 真实模型自动诊断 (`attr_agent.Agent`) 与自主 Proposer (`freeform_proposer.Work`) 生成隔离候选补丁 | **已实际运行**（Round 1/2 共完成 2 次有效自动诊断、2 次自主候选生成，零人工代写） |
| Round 1 候选 `round1-c01-rolling-stat-preflight-cb4da350` 与 Round 2 候选 `round2-c02-data-availability-preflight-1a2d508f` | **被反证 / Level 1 拒绝**（均未优于 H0，已回滚保留 H0） |
| Round 2 读取 Round 1 经验库避免重复已反证方向 | **已验证**（Round 2 Proposer 显式引用并避开 Round 1 的统计泄漏方向） |
| 诊断-提案误差级联（Diagnosis-to-Proposer Error Propagation）与 14 请求预算下的交付挤压 | **初步观察（真实运行暴露的关键机制缺陷）** |
| 跨版本递归能力提升与独立私测盲评准入 | **尚未验证 / 受到独立保管与样本规模限制**（无候选晋级；`qe-p03-private-synthetic` 保持封存未挂载） |

---

## 二、核心研究发现（本阶段实际发现了什么）

### 发现 1：故障隔离彻底消除了 P03 的共享断路器塌方
- P03 R2 中，单次上游断连触发共享全局断路器，导致 6/12 场 VOL10 与 2/6 场 Amount 实验中断。
- P04 改造后的 `BookV2` + `GatewayRuntime`（[gateway_book.py](../../quantevo/p04/gateway_book.py)、[gateway_server.py](../../quantevo/p04/gateway_server.py)）将故障细分为 8 类，仅对 `401/402/403/全局预算` 触发致命熔断，对 `429` 实行冷却退避，对超时/断连按 run 隔离并保守计费。
- **实测结果**：P04 真实运行遭遇 **11 次上游 429 限流**（均 0 元计费、自动退避恢复）与 **3 次请求超时**（仅隔离在诊断试跑与单次诊断，保守计费 `1.833984` 元），**全部 8 场正式受控 Pi 实验实现 `0` 次基础设施中断（`infra_failures = 0/8`）**。

### 发现 2：真实自动诊断暴露了“过脱敏轨迹 → 误归因 → 虚假前提候选”的级联风险
- **Round 1 自动诊断**（[diagnosis.json](../../experiments/p04/rounds/round1/diagnosis/p03-open-contamination-double-neg/diagnosis.json)，4 次调用、`0.0437` 元）表现准确：自主调用 `list_steps` / `show_step` / `grep_run` 定位到 P03 `b045d609` 中 `trial1.py.txt` 的全样本 `volume_avg.std()` 泄漏与第二版双负乘积问题，并给出 `medium` 置信度与反面证据。
- **Round 2 自动诊断**（[diagnosis.json](../../experiments/p04/rounds/round2/diagnosis/r1-failure-63f12468/diagnosis.json)，4 次调用、`0.0399` 元）暴露了一个极其真实的 RSI 失败模式：
  - 目标失败场 `p04-round1-blk0-amount_dev-amount_dev-CAND-63f12468` 的真实原因是 **14 次模型调用上限下的交付挤压**（其 `factor.py` 实际上已 100% 通过 Oracle 与前缀检查 `exec=True`，但因执行了 5 次未追踪 Bash 脚本，在写出 `claims.json` 与 `report.md` 前触达 `agent_limit`）。
  - 但该场的公开脱敏投影 `events.json` 仅保留了 `step 7 tool_result tool=read ok=False`，未包含具体报错与 `run.json` 结束状态。诊断 Agent 据此提出了一个听起来合理却**错误的归因假设**（猜测缺失 `amount_dev.csv`，尽管诚实标注了 `counter_evidence: No explicit error message content available`）。
  - 随后 Round 2 Proposer 信任了该诊断，自主编写了检查 `amount_dev.csv` 的 [data_availability_check.py](../../experiments/p04/candidates/round2-c02-data-availability-preflight-1a2d508f/patch.diff)——而真实数据路径是 `/data/panel.parquet`！
- **研究启示**：自动诊断的输出只能作为**待验证假设**；若诊断输入丢失关键工具报错与运行终止原因，误差会直接级联放大为 Proposer 的**虚假前提补丁（False-Premise Candidate）**。这再次证明了 NovaHarness 式 Premise Check、可执行反事实探针与独立受控筛选的必要性。

### 发现 3：自主 Proposer 能产出工程级工具代码，但仍存在三类典型自主缺陷
- **Round 1 候选** `round1-c01-rolling-stat-preflight-cb4da350`（[candidate.json](../../experiments/p04/candidates/round1-c01-rolling-stat-preflight-cb4da350/candidate.json)、[patch.diff](../../experiments/p04/candidates/round1-c01-rolling-stat-preflight-cb4da350/patch.diff)，`0.0549` 元）自主避开了 P03 已反证的 H2/H3/H23，主动编写了 83 行 AST 静态分析脚本 `checks/out_of_sample_guard.py` 并修改 `base.md`。但独立代码审查发现三处真实自主缺陷：
  1. **AST 遍历方向错误**：检查 `current_parent` 而非 `node.func.value`，导致合法的 `df.rolling(20).std()` 也会误报。
  2. **虚假运行时前提**：在 `base.md` 中宣称“评测前 Harness 会自动运行该脚本”，但受保护的 `/evaluate.py` 并未自动调用它（暴露 ≠ 执行）。
  3. **文本拼接损坏**：`edit_file` 将新段落插入到了 `/workspace` 路径词中间（`from / ... .workspace`）。
- **Round 2 候选** `round2-c02-data-availability-preflight-1a2d508f`（[candidate.json](../../experiments/p04/candidates/round2-c02-data-availability-preflight-1a2d508f/candidate.json)，`0.0512` 元）确实读取了 Round 1 经验库并避开了泄漏检测方向，但因承接了 Round 2 的误归因，产出了指向不存在 `.csv` 文件的检查脚本，且未在 `base.md` 中添加调用入口。

### 发现 4：T04 自动轨迹归档揭示了高比例未追踪 Bash 探索与 14 请求交付挤压
- 8 场 P04 真实 Pi 实验的执行维度 **8/8（100%）通过**（含 `amount_dev` 4/4 全匹配 Oracle；必须明确说明：`amount_dev` 从 P03 的 0/4 提升至 4/4 源于 `configs/p04.json` 中对任务提示词的明确化 *“NaN when fewer than 12 valid observations”*，**绝不归功于 Agent 自进化**）。
- 在执行全部通过后，真正的瓶颈显露为：
  1. **交付挤压（4/8 场）**：7/8 场触达 `14` 请求上限，其中 4 场已写出正确 `factor.py` 却未来得及写入 `claims.json`/`report.md`。
  2. **统计判词误判（1/8 场）**：`H0-902d846d` 在 `amount_dev` 上算出了精确的 `mean=-0.00661, t10=-0.798, p=0.425`，却仍将 `verdict` 错判为 `opposes` 而非 `insufficient`。
  3. **未追踪 Bash 探索普遍存在**：T04 扩展 `qe-harness-p04.ts` 实测捕获到单场最多 **8 次**在 `/evaluate.py` 之外运行的自定义 Python 脚本（如 `CAND-1b6e4c91` 达 8 次未追踪、`H0-eea2ca4a` 达 3 次），证明在不剥夺开放式代码执行权的前提下，运行时 Hook 对过程审计不可或缺。
  4. **开放式研究有效负结果能力保留**：`H0-eea2ca4a` 在 `open_pv_dev` 上自主提出量价动量延续假设，经独立重算得到 `mean=-0.0171, t10=-3.481, verdict=opposes`，且四象限检验确认 top decile 主导象限为 `price_up_vol_up`（63.1%），与叙述一致，是一例高质量的**合规开放式负结果**。

---

## 三、受控实验与两级准入汇总

两轮筛选均采用同区组共享隐藏截断探针（3 共享切点 + 1 额外随机切点）配对设计，覆盖闭式题 `amount_dev` 与开放式研究题 `open_pv_dev`，每轮每臂 `n=2`（`infra_failures=0`）。

| 轮次与候选 | 改动文件 | H0 有效完成 | 候选有效完成 | 有效率差 (`valid_delta`) | NovaHarness `factorial_fit` 估计 | 成本比 (`CAND/H0`) | Level 1 准入结果 | 最终决定 |
|---|---|---:|---:|---:|---|---:|---|---|
| **Round 1** `round1-c01-rolling-stat-preflight-cb4da350` | `base.md`, `checks/out_of_sample_guard.py` | 1/2 (50%) | 0/2 (0%) | −1 | `effect=-0.50, se=0.50, z=-1.00` | `0.9721` (`0.3139` vs `0.3229` 元) | **未通过** (`valid_delta_ok=False`) | **拒绝，保留 H0** |
| **Round 2** `round2-c02-data-availability-preflight-1a2d508f` | `checks/data_availability_check.py` | 1/2 (50%) | 1/2 (50%) | 0 | `effect=0.00, se=1.00, z=0.00` | `1.0816` (`0.3182` vs `0.2942` 元) | **未通过** (`valid_delta_ok=False`) | **拒绝，保留 H0** |

两项候选均未通过 Level 1 筛选，因此按两级准入协议未浪费预算进入 Level 2 验证，均自动记录至 [经验库](../../experiments/p04/experience/ledger.json) 并保留不可变父版本 `agents/p04/h0`（`0cf4bf785400`）。

---

## 四、真实成本与资源核对

完整账本见 [accounting.json](../../experiments/p04/accounting.json)（与本地 `p04.db` 逐笔一致）：

- **P04 获批预算硬上限**：`8.000000` 元（剩余 `3.442011` 元未动用）。
- **P04 合计保守记账**：**`4.557989` 元**（145 笔记录），含：
  - `settled` 实测成功结算：131 笔，`589,271` Token，**`2.724005` 元**（8 场正式 Pi 实验均价 `0.310` 元/场；2 次有效自动诊断均价 `0.042` 元；2 次自主 Proposer 均价 `0.053` 元）。
  - `rate_limited`（上游 429）：11 笔，`0.000000` 元（自动冷却恢复，未消耗配额）。
  - `uncertain`（超时保守预占，含试跑阶段 2 笔 + Round 1 诊断 1 笔）：3 笔，`402,432` Token，**`1.833984` 元**（严格保留保守上界，未退款、未重发）。
- **P01–P04 累计保守记账**：`26.205941 + 4.557989 = 30.763930` 元（均未核实供应商实际出账余额，以保守网关账本为治理口径）。

---

## 五、面向项目负责人的 14 项问题逐一答复（对应任务书第 26 节）

1. **NovaHarness 的哪些组件被真正接入 QuantEvo？**
   - 已真实锁定接入（提交 `86983a3b6a4fea2191ffa719022cbeb767397e4f`，源码零修改）：`bundle.py`、`minibatch.adapters.Adapter`、`minibatch.freeform`、`minibatch.freeform_proposer.Work`、`attr_agent.agent.Agent`、`attr_agent.tools.Session`/`Run`/`Files`、`minibatch.item_contrast`、`minibatch.decision`、`minibatch.pool`、`factorial_fit`、`grade_rule`、`experience.py`（见 [nova_integration.json](../../experiments/p04/nova_integration.json)）。
2. **哪些部分是直接复用，哪些属于量化领域扩展？**
   - 直接复用：自由形态 Harness 打包/隔离编辑、多轮工具诊断与提案 Agent 循环、轨迹对比规划、实验池可达性/采样/固定效应拟合与经验库渲染。
   - 量化领域扩展：8 类网关故障隔离（`BookV2`）、同区组共享隐藏探针与 4 维非加权评测（`judge.py`）、实验链快照与下游污染追踪（`trajectory.py`）、5 项确定性定量反事实探针（`diagnostics.py`）、不可变可信平面边界守卫（`proposer.py`）与人工审核/私测保管上限闸门（`pool_admission.py`）。详见 [NovaHarness_Integration.md](NovaHarness_Integration.md)。
3. **现在 Agent 是否能够自主识别自己的研究失败？**
   - **部分具备，高度依赖输入可观测性与可执行探针。** 在保留了代码与关键评估输出的案例中（Round 1 `p03-open-contamination-double-neg`），`attr_agent` 自主定位到 `volume_avg.std()` 泄漏与双负乘积（`0.0437` 元）；但在输入被过度脱敏的案例中（Round 2 `r1-failure-63f12468`），未能识别“14 请求交付挤压”，反而误归因为数据文件缺失。
4. **自动诊断产生了哪些人工此前没有发现的线索？**
   - 自动诊断未在 P03 历史案例中发现超越人工复盘的新代码缺陷，但在真实 P04 运行中反过来暴露了两条关键系统级新线索：① 脱敏投影丢弃工具报错文本与终止状态会系统性诱发**诊断误归因并向 Proposer 级联**；② 离线 D0/D1/D2 对比验证了在“全组皆错（如 P03 `amount` 4/4 `min_periods=1`）”缺乏正向对照时，纯对比诊断 D1 失效，必须依赖 D2 定量可执行探针。
5. **Proposer 实际自主提出了哪些 Harness 改动？**
   - Round 1：`round1-c01-rolling-stat-preflight-cb4da350`（新增 `checks/out_of_sample_guard.py` + 编辑 `base.md`）。
   - Round 2：`round2-c02-data-availability-preflight-1a2d508f`（新增 `checks/data_availability_check.py`）。
6. **这些改动为什么值得研究？**
   - 两者均不是简单堆砌 Prompt，而是自主尝试引入**确定性工程检查工具**，且各自暴露了真实自进化系统的核心难题：Round 1 暴露了 Proposer 编写静态检查代码时的 AST 逻辑错误与“暴露≠自动执行”假前提；Round 2 暴露了上游误归因向下游提案的级联污染。
7. **哪些候选通过实验，哪些被拒绝，哪些证据不足？**
   - 通过：0 项。
   - 被拒绝：Round 1 候选（`valid_delta = -1`）与 Round 2 候选（`valid_delta = 0, cost_ratio = 1.0816`）均在 Level 1 筛选被拒绝，默认保留 H0。
   - 证据不足：每轮筛选仅 `n=2` 配对（1 闭式 + 1 开放），仅足以剔除明显无效或存在实现缺陷的候选，不足以支持微小效应的统计推断。
8. **是否观察到能力改进与成本、副作用之间的权衡？**
   - 观察到明显权衡：在 `14` 次请求的紧凑预算下，任何额外说明或未自动接入的检查工具都会挤压交付空间（7/8 场触达 `agent_limit`，4/8 场写对因子却来不及交 `claims.json`/`report.md`）；Round 2 候选虽未降低有效率，但使均成本上升 `+8.16%`。
9. **第二轮是否真正利用了第一轮经验？**
   - **已验证。** Round 2 Proposer 通过 `experience.render_pool` 读取了包含 P03（H2/H3/H23）与 Round 1 被拒记录的 [ledger.json](../../experiments/p04/experience/ledger.json)，在 `difference_from_prior_rounds` 中显式排除 Round 1 已失败的统计泄漏检查路线，转向新的数据可用性检查方向。
10. **当前是否已经出现可验证的跨版本能力提升？**
    - **没有。** 两轮均基于同一不可变父基线 H0 进行迭代探索，尚未产生通过独立验证的新父版本，因此属于“人类监督下的多轮迭代改进搜索”，不宣称跨版本递归能力增长。
11. **开放式量化研究能力是否得到实际改善？**
    - **尚未通过 Harness 候选获得改善**，但评测与观测能力得到实质增强：`open_pv_dev` 跑出了 4 场真实开放式探索，其中 `H0-eea2ca4a` 产出高质量合规负结果（`mean=-0.0171, t10=-3.481, verdict=opposes`，四象限一致），同时 T04 Hook 首次暴露了开放研究中单场多达 8 次的未追踪 Bash 探索行为。
12. **QuantEvo 距离无人监督 RSI 还有哪些必要条件？**
    - ① **诊断可观测性升级**：向诊断 Agent 安全暴露脱敏后的工具错误摘要、终止状态（`agent_limit`）与代码快照，并强制执行 NovaHarness 式 Premise Check（验证脚本在真实沙箱数据上无误报且可被实际触发）；
    - ② **组织级独立私测保管人**与跨时间段/未暴露市场样本；
    - ③ **多区组统计功效**（避免单区组噪声误判）；
    - ④ **Proposer 级单元测试闸门**（候选自带检查脚本必须通过正反样例测试才能进入昂贵实验）。
13. **当前获得的轨迹是否具有 Agent Learning 研究价值？**
    - **具有早期结构化积累价值，但明确尚不具备正式训练条件**（状态：`not_ready_for_formal_training`）。当前已归档 33 条结构化轨迹索引（剔除 11 条基础设施故障，保留 22 条模型行为轨迹）及 4 组高质量反事实/负结果偏好对，仍需关闭供应商 ToS、行情数据许可、样本独立性与独立盲测 5 项缺口（见 [Agent_Learning_Readiness.md](Agent_Learning_Readiness.md)）。
14. **下一阶段最值得投入资源的问题是什么？**
    - **P04-b 精进（优先于 P05 模型训练）**：① 修复诊断输入投影（注入 `run.json` 终止状态、脱敏错误输出与 `archive.json`），阻断误归因级联；② 为 Proposer 增加 NovaHarness `smoke_repair` + `code_probe`（候选工具必须先在合成正反因子上自测通过且验证在沙箱中真实触发）；③ 针对本轮实测暴露的最高频真失败——**14 请求交付挤压与统计判词误判**——开展下一轮受控进化实验。详见 [Next_Stage_Plan.md](Next_Stage_Plan.md)。
