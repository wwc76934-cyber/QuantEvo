# QuantEvo P05-F 最终总结报告 (`P05F_FINAL_REPORT.md`)

- **开发分支**：`p05f/autonomous-research-harness-validation`（基于 P05-E `5c3ddfb6ed5ce1f2ad356234ac2ae31e07ae35b5`）
- **冻结基线未改动**：生产 `H0` (`0cf4bf78...`)、影子 `R1_shadow` (`27678933...`)、工程参照 `D0` (`0d5aa44f...`)、上游 NovaHarness (`86983a3b...`) 及 P05-D `decision.json` (`billing_closed: true`) 全部保持只读冻结。
- **本阶段云端付费新增**：**¥0.00**（遵循第 3.3 节“10 元最小试验规模暂不视为新增付费授权”，未绕过限制、未充值、未调用任何付费接口，历史 P05-B–E 累计保持 ¥35.159540；且全程硬封禁 `DeepSeek-V3.2` 与 `Qwen2*`）。
- **离线验证状态**：完成全部不依赖付费调用的工程修复、无人值守 OpenAI-SSE 自动通道、控制面验收器、P1/P2/P3 协议冻结与真实 Docker Pi + 真实 16 年中证 500 面板端到端通道验证；本机无 GPU/Ollama 等本地现代工具调用模型。

---

## 一、P05-E 前置遗留问题修复核验

| # | 遗留缺陷 | 修复实现 | 真实证据 |
|---|---|---|---|
| 1 | 恢复后可信服务 `query_index` 重复计数 | [runtime.py](file:///C:/Users/18137/.gemini/antigravity/worktrees/QuantEvo/human_supervised_rsi/quantevo/p05f/runtime.py) 持久化单调 `query_index` 并在重启时注入 `svc._query_counts[run_id]` | [recovery_continuity.json](file:///C:/Users/18137/.gemini/antigravity/worktrees/QuantEvo/human_supervised_rsi/experiments/p05f/recovery_continuity.json)：真实 Docker Pi 中断恢复后 `query_index = [1, 2, 3]` 零重复 |
| 2 | 追问会话直接复制未核验的父 `claims.json` | `prepare_followup()` 逐条重验父会话 HMAC 回执/源码 SHA/AST/前缀因果，生成 `verified_parent_evidence.json` 并注入子会话上下文，排除未验证 `claims.json` | [followup_verified_evidence.json](file:///C:/Users/18137/.gemini/antigravity/worktrees/QuantEvo/human_supervised_rsi/experiments/p05f/followup_verified_evidence.json)：故意篡改父 `claims.json` 为 `0.9999`，子会话成功捕获 `PARENT_CLAIMS_UNVERIFIED` 并读取真实回执 `0.05087` |
| 3 | `report_available` 与真正完成混为一谈 | [acceptance.py](file:///C:/Users/18137/.gemini/antigravity/worktrees/QuantEvo/human_supervised_rsi/quantevo/p05f/acceptance.py) 严格分离进程状态与控制面 `acceptance_status`（`accepted_valid` / `completed_unverified_or_deficient` / `rejected_fatal` / `incomplete`） | [test_p05f.py](file:///C:/Users/18137/.gemini/antigravity/worktrees/QuantEvo/human_supervised_rsi/tests/test_p05f.py)：占位 `report.md` 判为 `completed_unverified_or_deficient`（`valid_complete=False`） |
| 4 | 金融对照有效性未接入任务验收 | `validate_session_comparisons()` 将 `quantevo.p05e.audit.comparison()` 接入控制面验收，基于 AST 与回执检测单变量匹配与双变量混杂 | 20d vs 60d 纯平滑通过 `matched`；同时改信号和窗口被判 `has_confounded_only=True` |
| 5 | 跨进程恢复、过期回执与计费一致性 | [delivery_v2.py](file:///C:/Users/18137/.gemini/antigravity/worktrees/QuantEvo/human_supervised_rsi/quantevo/p05f/delivery_v2.py) 支持已持久化历史回执跨 TTL 恢复同时硬拒新提交过期/伪造回执；[billing.py](file:///C:/Users/18137/.gemini/antigravity/worktrees/QuantEvo/human_supervised_rsi/quantevo/p05f/billing.py) 原子 SQLite 微元账本防重扣、超时保守全额占用、超预留熔断 | `test_p05f.py` 5/5 通过 + [preflight.json](file:///C:/Users/18137/.gemini/antigravity/worktrees/QuantEvo/human_supervised_rsi/experiments/p05f/preflight.json) |

---

## 二、付费云端运行阻塞清单与最小解锁方案（10 元试点预算）

零费用 `GET /v1/models` 实测确认 SiliconFlow 当前在线 91 个模型，主模型 **`deepseek-ai/DeepSeek-V4.1-Flash`** 可用（¥2.0/M 输入，¥8.0/M 输出；典型 16 KB 请求含 2048 可见输出 + 8192 推理保守上界单次预占 **¥0.126294**）。当前启动 6 场真实云端对照仅需解除以下 3 项显式确认：

1. **预算授权（`NO_NEW_PAID_AUTHORIZATION`）**：授权 **¥10.00** 试点额度（6 场 × 单场硬上限 ¥1.50 = ¥9.00 + ¥1.00 缓冲），传入 `--authorize-paid-cny 10.0`。
2. **供应商计费边界确认（`PROVIDER_CAP_OR_REASONING_BOUND_UNCONFIRMED`）**：SiliconFlow 已下线 `/user/info` 且 `max_tokens` 不含推理 Token；需负责人在控制台为该账户/独立 Key 设置 10 元消费上限，并配合 `enable_thinking=false` + 本地 8192 推理保守上界与超额熔断，传入 `--provider-cap-confirmed`。
3. **衍生统计外发范围确认（`DATA_EGRESS_SCOPE_UNCONFIRMED`）**：确认允许向 SiliconFlow 发送经 Egress V3.1 过滤的 CSI500 聚合统计回执（原始行情与个股代码硬拦截），传入 `--egress-scope signed_aggregate_only --egress-scope-confirmed`（或选 `--egress-scope synthetic_only`）。

解除上述三项后，单条命令即可自动执行全部 6 场交错试点：
```powershell
python -m quantevo pilot run --authorize-paid-cny 10.0 --provider-cap-confirmed --egress-scope signed_aggregate_only --egress-scope-confirmed
```

---

## 三、十二项必答研究问题（直接诚实作答）

| # | 研究问题 | 直接回答 |
|---|---|---|
| 1 | 普通用户能否输入一个问题后等待最终研究报告？ | **通道已就绪，云端实跑待解锁。** 已交付单命令入口 `python -m quantevo research "<问题>"` 并通过真实 Docker Pi + 本地 OpenAI-SSE 端到端验证；因本阶段尚未取得付费授权、供应商上限确认与外发范围确认，尚不能声称普通用户已可直接等待云端真实报告，待三项解锁后即可一键使用。 |
| 2 | 是否真正由独立模型自主决策完成研究？ | **尚未执行真实云端独立模型研究。** 本阶段严格区分运行模式：离线验证均标为 `scripted_replay`（验证通道与验收链路，不计为模型能力），未将重放或协作案例冒充独立模型自主完成。 |
| 3 | Agent 能自主完成多复杂的量化研究？ | **离线能力边界已打通，无人值守成功率待 P1 实测。** 工具与控制面支持多轮隔离因子计算、AST/前缀防泄漏、行业/市值/Beta/流动性控制、单变量对照检验、TS-CSNet V2 0x/1x/2x 费用回测、跨进程中断恢复与可信追问；但由 `DeepSeek-V4.1-Flash` 自主规划到交付的真实成功率需待 P1 六场试点实测。 |
| 4 | QuantEvo 相比原生 Pi 提升了哪些能力？ | **工程可信度已实证，研究能力增量待 P1 实测。** 已验证的工程增量包括：控制面签名回执与防泄漏投影、单调 `query_index` 跨重启恢复、防篡改父证据追问、自动混杂对照检测与独立任务验收；`B1` 相对原生强 Pi（`B0`）的自主研究完成率增量尚未有云端配对数据。 |
| 5 | 提升是否超过模型自身的随机波动？ | **未知（待 P1 实测）。** 已在 [configs/p05f.json](file:///C:/Users/18137/.gemini/antigravity/worktrees/QuantEvo/human_supervised_rsi/configs/p05f.json) 冻结 `B0 / B1 / S` 交错试点与噪声比较逻辑（`pilot.py`），需解锁执行 6 场后才能对比 `B1 - B0` 与 `|B1 - S|`。 |
| 6 | 哪些 Harness 机制值得保留？ | **已验证值得保留的机制**：隔离容器执行 + 控制面 HMAC 回执、Egress V3.1 脱敏防泄、持久化单调 `query_index` 与跨 TTL 恢复、控制面重验父证据追问、`comparison()` 混杂对照校验与独立四维验收。 |
| 7 | 哪些机制带来额外成本却没有明显收益？ | 结合 P05-C–E 既有证据：超长提示词/规则清单（P05-B `R1A` 导致成本升 1.51x 且质量降 -0.171）与无人调用的静态 `/checks/` 脚本明确无效；`verified_summary` 摘要与 Financial Memory 在新模型下的净边际收益仍待 P1 与 `B3` 消融决定。 |
| 8 | Agent 能否识别研究方法上的错误？ | **控制面已可自动拦截关键错误，模型自主纠错待实测。** 控制面已自动捕获双变量混杂对照（`confounded_or_duplicate`）、非嵌套控制集、静态/物理前视泄漏及 `claims.json` 篡改；独立模型在收到这些反馈后的自主修正率待 P1 验证。 |
| 9 | Agent 能否根据负面证据自主改变研究方向？ | **历史有局部正面先例，P05-F 开放题待实测。** P05-C 证伪任务中模型曾诚实判定 `opposes`/`insufficient` 并停止；P05-F 已冻结开放题 `task2_open_discovery`（明确鼓励负结论与反证），待云端实跑检验。 |
| 10 | 系统是否自主提出并验证了 Harness 改进？ | **本阶段未生成新的自主 `B2`。** 已完成 P3 十步闭环离线实现与挑战回归测试验证（捕获注入的吞异常退化并拦截 Reward Hacking），但因缺少新一轮自主运行失败轨迹与付费授权，严格不人工伪造 `B2`，保留 `H0`、`R1_shadow`、`D0`。 |
| 11 | 一次完整研究实际需要多少时间和费用？ | **当前估算（基于 P05-C 实测重估，非硬预算）**：`DeepSeek-V4.1-Flash` 单场 16 年研究历史实测 18 次调用、耗时约 554 秒、费用 ¥0.804（26 场重估中位数 ¥0.437、P90 ¥0.699、最大 ¥0.874）；P05-F 离线 3 工具真实计算耗时 157.5 秒。按单场硬上限 ¥1.50 / 1200s 设计，6 场试点控制在 ¥10.00 内。 |
| 12 | 当前距离真正可用的量化 AutoResearch 产品还有哪些差距？ | 1) 尚未解除付费计费上界与真实数据衍生统计外发授权，缺乏真实云端 6 场试点与独立留出验证；2) 仍缺独立第三方保管的未曝光样本外时间窗口与精确成分权重/容量冲击成本建模；3) 需将开放研究语义深度接入独立盲审流程；4) 缺乏能离线运行的高能力本地工具调用模型作为零外发替代。 |
