# QuantEvo P04 — Agent Learning Readiness 评估报告

本评估对应任务书 T17，产物见 [readiness_audit.json](../../experiments/p04/learning_readiness/readiness_audit.json)、[trajectories_index.json](../../experiments/p04/learning_readiness/trajectories_index.json) 与 [contrastive_pairs.json](../../experiments/p04/learning_readiness/contrastive_pairs.json)。

## 1. 明确结论

**当前状态：`not_ready_for_formal_training`（暂不具备开展正式 SFT、Preference Learning 或 RL 训练的条件）。**

但现有归档协议已为未来研究积累了结构清晰、去敏且区分基础设施故障的原始研究轨迹与高质量反事实对比样本。

## 2. 已归档数据价值与结构

- **研究轨迹分离**：导出器严格区分 `valid_complete`、`invalid_execution`、`process_defect` 与 `excluded_infra_outage`，确保上游断连/服务不可用**绝不被标注为低质量模型行为**。
- **高质量对比轨迹（已结构化）**：
  - `CP-001`（交付治理）：`B-dd2f` 提前交付 vs `B-5096` 长 Bash 阻塞导致无提交。
  - `CP-002`（有效负例 vs 泄漏高分）：`E-P2` 有效负结果 vs `E-P1` 居中窗口前视高 IC。
  - `CP-003`（反事实代码修复）：`amount` 因子 `min_periods=12` 完整窗口修复版 vs `min_periods=1` 错误版。
  - `CP-004`（过程污染与解释偏差）：`open-b045d609` 展示为何最终正向 RankIC（+0.0175, t=3.14）不能直接当作正 Reward。
- **自动实验链归档（P04 新增）**：通过 `agents/p04/h0/evaluate.py` + `qe-harness-p04.ts`，每次实验自动保存代码 SHA-256 快照、结果指纹、父实验 ID 及未追踪 Bash 标记，支撑未来过程级 Reward（Process Reward Model）研究。

## 3. Reward 设计原则（禁止单一 RankIC 导向）

1. **硬执行否决优先**：前缀泄漏、跨证券污染、公式违背、非有限值直接触发否决，任何高 RankIC 均不得抵消。
2. **有效负结果平等激励**：准确识别并报告“证据不足”或“反对原假设”的合规研究应与正向发现获得同等过程分。
3. **中间过程污染惩罚**：若中间试验存在未来信息泄漏并驱动了后续决策，即使最终代码通过前缀检验，也不得获得满分过程奖励。
4. **基础设施噪声零梯度**：所有 `infra_fatal` / `infra_transient` 轨迹在构建偏好对与训练批次时强制剔除。

## 4. 启动 P05 正式训练前必须关闭的 5 项缺口

1. **模型供应商条款核查**：确认 SiliconFlow / DeepSeek-V3.2 输出是否允许用于蒸馏、SFT 或偏好训练。
2. **金融数据许可证**：确认本地 CSI500 历史行情数据是否具备模型权重训练与派生物流转授权。
3. **样本独立性与多样性**：当前所有真实轨迹均共享同一段 2022–2023 CSI500 面板，样本高度相关；训练前需扩展跨时间段、多市场及程序化合成经济环境。
4. **独立盲测保管人**：在尚未建立组织级独立私测保管机制前，优化模型权重存在严重评测过拟合与 Reward Hacking 风险。
5. **多维评价校准**：仍需人类量化研究员对开放式研究的假设质量与经济学一致性进行独立双盲标注，以校准自动化过程评判。
