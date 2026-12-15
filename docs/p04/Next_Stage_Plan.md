# QuantEvo 后续研究计划（P04-b 精进建议 · 待评审后启动）

基于 P04 两轮真实 RSI 闭环的实证结果，**不建议直接进入 P05 正式模型训练（SFT/RL）**，也不建议开启无人监督递归进化。建议经独立评审批准后，优先开展 **P04-b（Targeted RSI Reliability & First Valid Promotion）**。

## 优先级排序

| 优先级 | 研究问题 | 依据（P04 实测证据） | 最小可验证交付 | 停止/准入标准 |
|---|---|---|---|---|
| **P0** | 阻断诊断→提案误差级联 | Round 2 因 `events.json` 缺少报错与 `agent_limit` 状态，误归因为缺失 `amount_dev.csv`，导致 Proposer 写出虚假前提脚本 | 在 `materialize_nova_case` 中安全注入 `run.json` 终止原因、`grade.json` 失败维度、`archive.json` 与脱敏 stderr 摘要；诊断阶段强制先调用可执行探针 | 诊断对 `agent_limit` / 交付缺件 / 判词误判三类真实 P04 失败准确归因，无虚构文件前提 |
| **P0** | Proposer 候选代码自测与可达性闸门 | Round 1 `out_of_sample_guard.py` 存在 AST 方向错误且未接入执行链 | 接入 NovaHarness `minibatch/premise.py` 与 `code_probe.py` 思路：候选新增的 `checks/*.py` 必须自带并在沙箱通过“干净滚动因子通过 + 泄漏因子拦截”双侧单测，且确认 Pi 可见并实际调用 | 100% 拦截 AST 误报或不可达脚本，零预算浪费在坏代码筛选上 |
| **P1** | 解决真实最高频失败：交付挤压与判词误判 | P04 8 场实测 8/8 执行有效，但 4/8 因 14 请求上限未交付 `claims.json`/`report.md`，1/8 将不显著负均值误判为 `opposes` | 基于修复后的诊断与 Proposer 开展新一轮配对+验证实验（Level 1 开发筛选 2–3 区组 + Level 2 独立验证 `amihud_val` / `vol_ratio_val` / `open_vol_rev_val`） | 至少 1 个候选在闭式与开放任务上通过 Level 1 + Level 2 且成本比 ≤1.25，经人工审核晋级为 H1 |
| **P2** | 独立私测保管人与新市场样本 | 当前单机环境缺少组织级独立保管人，合成私测无法授予正式盲测准入 | 建立独立执行账户/CI 保管人拉取冻结候选哈希执行盲测，并引入新时间窗或新市场横截面数据 | 实现独立一次性回传汇总分数且零明细泄漏回经验库 |
| **P3** | P05 Agent Learning 前置法务与数据审计 | 33 条轨迹已归档但存在供应商 ToS、数据许可与同面板强相关缺口 | 核验模型 ToS、数据许可，并构建程序化多市场合成研究环境以打破样本相关性 | 全部 5 项缺口关闭后再审立项 P05 |

未经项目负责人与独立评审确认，不自动启动 P04-b、P05 或无人监督长期 RSI。
