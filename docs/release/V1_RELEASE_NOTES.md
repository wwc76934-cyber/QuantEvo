# QuantEvo V1.0 Release Notes, Verification Status & Merge Plan

> **Release Branch**：`release/quantevo-v1`（基于 `7a9f80da1267005b788db04fa79107733259c392`，并整合 `codex/quantevo-desktop-v1` 工作台代码）  
> **Formal Baseline**：`Y0-V1`（P05-X `A2` + P05-Y 统一证据隔离 + V1.0 9 项确定性可信修复，默认关闭实验性自动经验/在线记忆/RSI）  
> **Current Release Classification**：**V1.0 Engineering Release Candidate（离线工程验收全通；待授权执行 < ¥10 全新 27 题实盘模型终验后可正式打标 `v1.0.0`）**

---

## 一、V1.0 核心发布内容

1. **统一可安装 Python 包与 CLI（`quantevo`）**：新增标准 `pyproject.toml`、`.env.example` 与 GitHub Actions 离线 CI（`.github/workflows/ci.yml`），用户无需了解 P01–P05-Y 内部阶段即可通过 `quantevo demo` / `replay` / `verify` / `research` / `list` / `export` / `audit` / `doctor` / `ui` 使用完整功能。
2. **集中修复 9 项发布阻塞级可信性缺陷（`quantevo/v1/credibility.py`）**：
   - 修复主项与竞争项原始 IC 证据错绑（消除 P05-Y 约 70% 的误拒）；
   - 新增程序锁定方向对比表与跨论断一致性检查，**确定性拦截 P05-Y `y11` 报告矛盾**（`main.mean_ic = -0.00378`、`challenge.mean_ic = -0.03460` 同为负却宣称“方向不同”）；
   - 新增 AST 端点语义校验（拦截 `x08` 收盘至收盘混称纯日内波动）与 `negative(x) = max(-x, 0)` 截断语义校验（拦截 `yb` 截断混称取负号）；
   - 拦截未执行联合控制却宣称增量（`x01/x14/x15`）与零节点执行却宣称完成交付（`x07/y02`）；
   - 加固审核器 JSON 解析（安全隔离 `y10` 良性 `*_note` 附加字段，对缺轴/嵌套冲突仍严格 fail-closed）；
   - 统一 HTTP 429 阶梯退避、HTTP 402/401/403 立即熔断与原子 SQLite 预算控制。
3. **解除本机绝对路径与私有外部目录强依赖**：内置独立向量化 0x/1x/2x 回测引擎（`quantevo/v1/config.py`）与确定性合成演示面板，全新空白目录 `pip install -e .` 即可零 Key、零私有数据运行完整 Mode 1 离线演示与双引擎核验。
4. **整合本地 Web/桌面研究工作台（`apps/server` + `apps/client`）**：清理全部本机硬编码路径，接入 `/api/v1/*` 实时演示/案例回放/双引擎核验/历史复算端点，保留 55 份真实历史档案与 ECharts/KaTeX 可视化，杜绝虚构数据。
5. **三份高质量真实研究案例与完整面试/结项文档**：交付 [案例一](../cases/CASE_01_LOW_VOLATILITY_AND_COSTS.md)、[案例二](../cases/CASE_02_AUTONOMOUS_SELF_CORRECTION.md)、[案例三](../cases/CASE_03_OPEN_ENDED_FACTOR_RESEARCH.md)、[数据协议](../DATA_PROTOCOL.md)、[历史科研归档](../research_archive/README.md) 与 [结项与技术面试指南](../portfolio/INTERVIEW_AND_CLOSING_GUIDE.md)。

---

## 二、最终工程验收状态与 < ¥10 实测预算申请

### 2.1 已完成的离线工程验收（0 付费）
- **全新未曝光验收题库（`quantevo/v1/acceptance.py`）**：已冻结 **20 道全新可答量化研究题**（`v1_a01..v1_a20`，`20/20` 通过双引擎编译与严格 `inspect_pair == MATCH` 契约校验）+ **4 道不可答拒答题**（`v1_r01..v1_r04`）+ **3 道开放自主探索题**（`v1_o01..v1_o03`）。
- **10/10 故障注入与报告真实性测试全通**：涵盖 `y11` 真实报告、`x08`、`yb`、`x01`、`x07`、`y10`、作用域非误报、反方向错判、坏格式 fail-closed 与端到端离线演示。
- **全新隔离虚拟环境安装运行验证**：见阶段验收记录（在全新临时目录创建独立 venv 安装 `quantevo` 后运行 `doctor` / `demo` / `replay` / `export` / `pytest` 全部通过）。

### 2.2 待独立授权的最终云端实测验收预算（严格控制在 ¥10 以内）

依据 P05-Y `Y0` 同一模型 `deepseek-ai/DeepSeek-V4.1-Flash`（非 Thinking，`T=0.4`）实测单位成本测算（来源：[experiments/v1/live_acceptance_budget_v1.json](../../experiments/v1/live_acceptance_budget_v1.json)）：

| 实测验收选项 | 覆盖范围 | 预计总场次 / 调用量 | 预计实付 | 含 15% 缓冲上限 | 硬上限 |
| :--- | :--- | :---: | ---: | ---: | ---: |
| **选项 1（单臂 V1 终验）** | 20 可答 + 4 拒答 + 3 开放（`Y0-V1` 单组） | 27 场 / ~162 次 | **¥1.68** | **¥1.93** | **¥5.00** |
| **选项 2（推荐 · 同模型配对终验）** | 20 可答 × 2 组（`Y0-V1` vs `A0` 人工基线）+ 4 拒答 × 2 + 3 开放 | 51 场 / ~306 次 | **¥3.07** | **¥3.53** | **¥8.00** |

> 严格遵守 P06 第十三节预算约束：当前尚未发起任何新增付费调用（`¥0.00`）。如您授权执行选项 1 或选项 2（均远低于 ¥10 建议上限），且 SiliconFlow 账户余额充足，即可立即执行最终配对实测并核对是否达到 **85%（≥17/20）** 可靠交付目标。

---

## 三、许可证、隐私、数据分发与安全审查

- **代码许可**：MIT License（仓库根目录新增 `LICENSE`）；全部上游依赖（NumPy、Pandas、SciPy、FastAPI、React、ECharts、KaTeX、Lucide）均为 BSD/MIT/Apache-2.0 友好开源许可。
- **密钥与隐私审查**：全仓扫描新交付文件 **0 API 密钥、0 Bearer Token、0 本机绝对路径（`C:\`/`D:\`）、0 个人隐私文件**；`.gitignore` 屏蔽 `.env`、`.lab/`、`.quantevo/`、`*.parquet` 及运行时 SQLite 库，仅保留空白 `.env.example`。
- **数据分发合规**：公开仓库不含任何受限供应商原始行情或个股数据；仅提供确定性合成面板、脱敏聚合统计与数据接口协议。

---

## 四、尚未解决的问题与已知局限清单

1. **最终云端 27 题/51 场实时验收尚未执行**：待项目负责人批准 `< ¥10` 独立预算授权并确认模型账户余额后执行；在完成实测前，不声称 V1.0 已通过 85% 实盘模型交付验收（当前定位为经过全面离线验收的 V1.0 Release Candidate，基线历史参考为 P05-Y `Y0` 的 `10/12 = 83.3%`）。
2. **主因子与竞争因子的联合多元回归尚未内置**：当前 `full_ic` 仅控制五项标准风格因子，主项与竞争项分别独立测量，报告须明确承认无法直接宣称相对竞争项的独立增量。
3. **开放式金融推理尚缺独立人工盲标金标准**：虽然 V1.0 已通过 AST 与确定性规则拦截了 `y11`、`x08`、`yb`、`x01` 等高频错误，但开放式经济叙事中更隐蔽的逻辑跳跃（如 `xb2` 由低秩相关推断上影抛压）仍需人工抽查复核。
4. **回测未建模冲击成本与融券约束**：独立回测与 V2 回测采用 Top-K 等权与固定双边费率，仅用于科研验证，不代表实盘可执行收益。
5. **桌面客户端完整打包安装器留在 `codex/quantevo-desktop-v1`**：V1.0 主线整合了免打包跨平台的 Web 工作台（`apps/server` + `apps/client`，经 `quantevo ui` 启动），Windows `.exe` 安装包脚本完整保留于 `codex/quantevo-desktop-v1` 分支不丢失。

---

## 五、正式合并 `main` 与发布 GitHub Release 方案（待您授权后执行）

严格遵守“不擅自修改默认分支、不擅自合并 `main`、不删除历史分支”原则。在您审阅 `release/quantevo-v1` 并授权后，建议按以下步骤完成正式发布：

```bash
# 1. 保留所有历史研发分支不删除，仅将 release/quantevo-v1 合并入 main
git checkout main
git merge --no-ff release/quantevo-v1 -m "release: QuantEvo V1.0 — Autonomous Quantitative Research Agent"
git tag -a v1.0.0 -m "QuantEvo V1.0.0 Release"
git push origin main --tags
```
