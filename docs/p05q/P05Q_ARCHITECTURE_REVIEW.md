# QuantEvo P05-Q — 架构复盘与自主科研技术路线综述

## 一、P01 至 P05-P 项目演进复盘与愿景差距

| 阶段 | 核心交付 | 关键验证结论与遗留瓶颈 |
|---|---|---|
| **P01–P02** | Pi Agent 运行时 + Qlib / CSI500 基础研究环境 | 验证了 Agent 可调用代码执行量化任务，但计算平面与裁决平面耦合，缺少独立核验与防泄漏约束。 |
| **P03** | 计算平面与裁决平面解耦；H0 基线与 NovaHarness 析因对照 | 确认保留 Pi + Qlib + 独立 Judge；H2/H3 候选未证明稳定收益；模型中断与轨迹污染影响可比性。 |
| **P04a–d** | 2009–2025 长期动态 CSI500 面板 + TS-CSNet V2 桥接 + HMAC 签名统计回执 + BookV3 请求预算 | 跑通首个通过三重闸门的自主 RSI 候选，但尚未实现跨代正式 H1 晋级。 |
| **P05-A–H** | 物理前缀隔离、内容寻址缓存、共享原子 SQLite 账本与熔断器、真实自主试点 | 确认基础模型权重保持冻结，转向 Harness 工程与真实自主量化研究验证。 |
| **P05-I–N** | 独立复算（replicate）、签名指标绑定、证据账本、自由 Python + 预检契约 | 揭示了自由 Python 的预热窗口错误、非活跃样本污染与修稿循环瓶颈。 |
| **P05-O** | 原生配对表达式计算图（`define_pair / measure_pair / portfolio / interpret`） | 显著提升因子与回测计算完成率，但报告审查和独立公式复核仍不稳定。 |
| **P05-P** | 量纲分析、P1 反证判读、分阶段 Thinking 路由（Mode B） | **11 场真实研究 0/11 完整通过**：3 场因缺少逐元素 `min(open, close)` 卡死；6/7 完成计算者卡死在 21 次 `interpret`（13 次无文本改动）；`overnight-b` 唯一提交却被**有缺陷的 LLM 独立参考程序**阻断；`flow-b` 思考模式触发 16,515 推理 Token 超预占熔断。 |

### 与 QuantEvo 最高愿景的核心差距

1. **评估器自身不可信**：将单次 LLM 生成的 `reference.py` 当作无条件 Oracle，且对条件假设（“若波动主要来自噪声交易……”）使用朴素正则拦截，导致评估器错误与研究错误混为一谈。
2. **形式化修稿压垮研究智能**：要求模型按固定字数反复重写 9 个长段落并手工避免正则触发，把大量决策轮次浪费在文本合规而非金融假设探索上。
3. **单次任务验证 ≠ 自主量化科研**：此前系统仍停留在“固定单题 → 跑一组因子 → 过 7 项历史门槛”的线性验收，缺乏有限预算下的多轮假设演化、诊断驱动分支、理性止损与防过拟合留出隔离。

---

## 二、外部自主科研与 Harness 进化系统调研（回答第三节 8 个核心问题）

本阶段重点调研了 **Microsoft RD-Agent(Q)**、**Weco AIDE**、**Karpathy AutoResearch**、**NovaHarness**、**SWE-agent**、**OpenHands**、**Reflexion** 与 **AlphaGen / Qlib** 的论文与工程实现，结合 QuantEvo 的量化可信评测约束，逐一回答 8 个关键架构问题：

1. **如何组织有限预算下的实验搜索？**
   - 借鉴 **AIDE** 的显式代码树搜索（*draft / debug / improve* 节点化管理，而非单一混乱长对话）与 **Karpathy AutoResearch** 的强边界资源锁（固定评测引擎、受控单轮时间/费用上限、显式保留或剪枝）。在 QuantEvo P05-Q 中落地为 `ResearchTree`（见 [research_tree.py](../../quantevo/p05q/research_tree.py)），以节点化图谱替代线性对话历史。
2. **如何使 Agent 根据研究结果生成下一步行动？**
   - 借鉴 **RD-Agent(Q)** 的 Research → Development → Feedback 闭环与 **Reflexion** 的结构化失败反思，每次实验结束后由确定性诊断器提取客观失败信号（如全控制残差衰减、最大风格共线性、0x→1x 交易成本侵蚀、换手率过高、高低波市场状态分化），强制下一轮提案显式绑定 `evidence_trigger` 与 `diff_from_parent`，动态选择机制转向、中性化、条件分解、降换手改造或理性提前停止。
3. **如何区分真正的研究进展和简单参数搜索？**
   - **AlphaGen** 与无约束因子挖掘易滑向符号/窗口穷举。P05-Q 在 `ResearchTree.check_novelty()` 中引入 **AST 结构骨架哈希（`formula_structural_skeleton`）**：剥离最外层符号并将整型窗口替换为占位符 `<W>`。系统自动拦截完全重复实验、纯符号翻转（`-expr`）及伪装成新机制的单窗口微调；仅允许在明确声明 `action_kind='parameter_sensitivity'` 且给出研究理由时进行至多 1 次参数稳健性检验。
4. **如何避免 Agent 反复测试导致样本内过拟合？**
   - 借鉴 **Karpathy AutoResearch** 锁定 `prepare.py` 的隔离边界与机器学习竞赛防过拟合规范，P05-Q 建立三段物理隔离切片（[holdout.py](../../quantevo/p05q/holdout.py)）：探索集（`2010–2019`，物理截断 NPZ 切片，绝不含 2020–2025 行）、10 个交易日 Purge 间隔、验证集（`2020–2022` 仅作候选排序）、10 日 Purge 间隔、一次性封存留出集（`2023–2025`，必须先冻结 `CandidateLock` 方可开启一次，结果绝不回传给本轮 Agent）。同时公开记录总探索尝试次数以揭示多重检验风险。
5. **如何记录研究树、失败节点与经验？**
   - 每个 `ExperimentNode` 完整记录父子关系、公式差异、独立 Oracle 状态、探索指标、失败原因、新增研究信息、下一步决策及资源成本，并在每轮结束后原子落盘 JSON 供中断恢复。`ResearchMemory` 严格区分三类条目：`verified_facts`（已签名实验事实）、`refuted_hypotheses`（被证伪假设）与 `unverified_speculations`（未验证推测），禁止将历史答案当作新任务标准答案。
6. **如何构造可靠的独立评估器？**
   - 对受支持的表达式图，**彻底放弃单靠 LLM 临时写 `reference.py` 当 Oracle 的做法**，改建完全独立的纯 NumPy 显式循环确定性解释器（[oracle.py](../../quantevo/p05q/oracle.py)）与原向量化编译引擎双轨核验；对自由 Python 保留独立 LLM 参考实现，但强制在正式面板之前通过 **14 项合成预检**（含 15×41×40 非活跃股扰动与有限自修复）。同时建立 7 态分类体系，严格分离评估器缺陷（`INVALID_REFERENCE`）与研究员错误（`FORMULA_MISMATCH`）。
7. **如何降低研究过程中无关的形式化负担？**
   - 借鉴 **SWE-agent / OpenHands** 将确定性检查前置为高信噪比工具反馈的经验，P05-Q 取消 9 段固定字数强制写作：所有签名数值表、门禁判定、样本边界由程序自动编译；模型只需提交轻量级结构化 `ResearchClaim`（显式标注 `hypothesis / conditional_assumption / empirical_fact / limitation / unknown / future_test`），并由 `RevisionController` 在评审前执行 diff 拦截，彻底消除 P05-P 的 61.9% 无效重发。
8. **如何使 Harness 的改进能够在独立任务上验证？**
   - 借鉴 **NovaHarness** 与外循环 *Harness²* 评测协议：严格固定基础模型权重（`DeepSeek-V4.1-Flash`，默认关闭 Thinking）与资源上限，在全新未参与开发的冻结任务上执行配对对照（如冻结 P vs Q、单轮 vs 同预算独立多抽样 vs 多轮 AutoResearch），以五维独立指标矩阵（[metrics_q.py](../../quantevo/p05q/metrics_q.py)）分别报告结果，不合并为易被利用的单一总分。

---

## 三、P05-Q 总体技术架构

```text
User Research Goal
  │
  ▼
[BoundedAutoResearcher] ──► [GrammarQ + Active Temporal Semantics Preflight]
  │                                │
  │ (Exploration Split ONLY:       ▼
  │  2010–2019 physical NPZ)  [Dual-Engine Deterministic Oracle (Engine1 vs Pure-NumPy Engine2)]
  │                                │
  ▼                                ▼
[SplitResearchEvaluator] ──► [Objective Diagnostic Extractor] ──► [ResearchTree + AST Novelty Guard]
  │                                                                     │
  │ (Repeat <= 4–5 rounds or Rational Early Stop) ◄─────────────────────┘
  ▼
[Validation Ranking (2020–2022)] ──► [Freeze CandidateLock (SHA-256)]
  │
  ▼ (One-Shot Vault Guard — NEVER fed back to Agent)
[Sealed Holdout Evaluation (2023–2025)] ──► [Structured Claims + Diff-Guarded Revision]
  │
  ▼
[5-Dimension Non-Composite Evaluation Matrix + Archived Research Tree]
```

本阶段坚持单 Agent + 高质量工具与显式研究树，不引入复杂多 Agent 组织，不触碰 UI 客户端或模型后训练。
