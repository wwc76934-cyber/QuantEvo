# QuantEvo P05-F — 自主研究案例与通道验证报告 (`P05F_AUTONOMOUS_RESEARCH_CASE.md`)

> **严格模式声明（遵循 P05-F 第 3.2 节与第 7 节）**：
> - **独立云端模型（`DeepSeek-V4.1-Flash`）真实用户案例状态**：**待验证（Pending Paid Authorization & Egress Confirmation）**。
> - 本文件**严禁**使用协作运行（`operator_assisted_run`）或脚本重放（`scripted_replay`）替代独立模型自主研究案例。下文仅记录已完成验证的 **OpenAI-SSE 自动通道离线集成实证（`run_mode = scripted_replay`）**，以及解锁后一键复现真实独立模型案例的命令。

---

## 一、独立模型真实用户案例状态（Pending）

| 项目 | 状态 |
|---|---|
| 运行模式要求 | `autonomous_model_run`（`deepseek-ai/DeepSeek-V4.1-Flash` 全程无人值守驱动 Pi） |
| 目标自然语言入口 | `python -m quantevo research "研究中证500股票中低换手与动量组合的收益来源，并验证其独立预测价值"` |
| 当前状态 | **待验证**（受 3 项治理闸门阻塞：`NO_NEW_PAID_AUTHORIZATION`、`PROVIDER_CAP_OR_REASONING_BOUND_UNCONFIRMED`、`DATA_EGRESS_SCOPE_UNCONFIRMED`） |
| 零费用模型目录实测 | 2026-12-18 `GET /v1/models` 确认 `deepseek-ai/DeepSeek-V4.1-Flash` 在线可用（SiliconFlow 91 个模型之一） |

---

## 二、已通过的真实 Docker Pi + OpenAI-SSE 通道离线集成证明（`scripted_replay`，¥0.00）

为在零云端消耗下验证无人值守 SSE 协议、真实 16 年中证 500 面板计算、中断恢复连续性与防篡改追问，我们通过本地 HTTP OpenAI-SSE 服务驱动真实 `--network none --read-only` Docker Pi 容器执行了完整闭环（[recovery_continuity.json](file:///C:/Users/18137/.gemini/antigravity/worktrees/QuantEvo/human_supervised_rsi/experiments/p05f/recovery_continuity.json)、[followup_verified_evidence.json](file:///C:/Users/18137/.gemini/antigravity/worktrees/QuantEvo/human_supervised_rsi/experiments/p05f/followup_verified_evidence.json)）：

1. **阶段一（初始运行与强制中断）**：
   - 会话 `p05f-e2e-cont-ae05a6`（`arm=B1`，`run_mode=scripted_replay`）写入事前假设 `notes.md` 与 20 日低换手 `factor.py`，经真实隔离容器调用 `/evaluate.py` 完成 2010–2025 动态中证 500 评估（`exp1`：`mean_ic=0.05087`, `nw_t10=9.3196`, `full_ctrl_t10=7.512`, `query_index=1`）。
   - 第 4 轮决策强制中断，工作区与 trace 快照原子落盘（`status=interrupted`）。
2. **阶段二（跨进程恢复与 OpenAI-SSE 无人值守续跑）**：
   - 在新 Docker 容器中以 `--continue` 恢复并通过 `OpenAIChatDriver` 接入 OpenAI-SSE 流式响应；验证恢复后首轮仍携带 `exp1` 的控制面 `verified_summary`（`exp1_preserved_after_resume=true`）。
   - 执行纯单变量平滑对照 60 日低换手（`exp2`：`mean_ic=0.04237`, `nw_t10=7.6798`, `implied_turnover=2.86`, `query_index=2`）与真实 TS-CSNet V2 2017–2025 Biweekly Top-50 回测（`exp3`：`excess_1x=2.24%`, `excess_0x=3.02%`, `excess_2x=1.47%`, `beta=0.6749`, `turnover=2.6298`, `ir=0.1257`, `query_index=3`）。
   - **关键核验通过**：跨重启 `query_index = [1, 2, 3]` 严格单调零重复；控制面 `comparison('smoothing') == 'matched'`；独立验收判定 `acceptance_status = accepted_valid`（总工具计算 157.5s，模型等待 0.08s，云端费用 ¥0.00）。
3. **阶段三（父 `claims.json` 篡改拦截与可信追问）**：
   - 故意将父会话 `workspace/claims.json` 篡改为 `exp1.mean_ic = 0.9999`，调用 `prepare_followup()` 生成子会话 `p05f-e2e-cont-ae05a6-f-75464d`。
   - 控制面重新核验全部 3 份父 HMAC 回执，成功捕获 `PARENT_CLAIMS_UNVERIFIED:exp1.mean_ic claimed=0.9999 vs verified_receipt=0.05087`，禁止复制未核验 `claims.json` 至 `prior/`，并将真实回执指标与篡改警告注入子会话上下文（`child_llm_received_warning_and_true_metric=true`）。
   - 成功导出包含代码、脱敏回执、笔记与报告的复现包（`export_manifest` 共 10 文件）。
