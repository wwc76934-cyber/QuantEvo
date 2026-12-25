# QuantEvo Product UI-02 — 视觉纯白重构与核心能力升级报告

## 1. 升级定位与分支信息

- **产品分支**：`codex/ui02-client-upgrade`（基于 UI-01 交付提交 `9e4c050063feb7595441462a0ea5bf07aacf7c2c` 演进）
- **并行隔离承诺**：继续运行于独立 product worktree，零修改 `quantevo/`、`experiments/` 与 `.lab/p05o/`；本次开发、复算与浏览器验证全程产生模型费用 **¥0.00**。

---

## 2. 本阶段完成的 4 项核心升级

### 2.1 纯白极简浅色主视觉（Antigravity / Codex 桌面端风格）

彻底移除了 UI-01 的暖米色背景（`#FAF9F6` / `#F2F1EC`）与青绿色强调色（`#0F5C58`），重构为高克制的极简纯白桌面端色彩系统：

- **主画布与卡片表面**：纯白 `#FFFFFF`，侧边栏采用极浅中性灰 `#FAFAFA` 搭配 `#E9E9EC` 细线分割。
- **单色墨黑主交互**：品牌标识（`BrandMark`）、主按钮（`--accent: #18181B` / `--accent-fg: #FFFFFF`）与图表主系列均采用极简黑灰体系，消除视觉噪点。
- **克制语义徽章**：`StatusBadge` 改为纯白底 + 细边框 + `6px` 语义色点，仅在财务损益、回撤与审计未通过处保留必要的红绿提示。
- **同步优化深色主题**：深色模式同步统一为沉稳单色黑曜石体系（`#0F1012` / `#141518` / `#18191D` + `#FAFAFA` 反白主按钮）。

### 2.2 独立个人预算账本与实时暂停/恢复运行通道

- 新增 [personal_runner.py](../../apps/server/personal_runner.py) 与 [personal_worker.py](../../apps/server/personal_worker.py)，将个人产品运行的账本与工作目录完全隔离于 `apps/server/data/personal_lab/ledger/personal.sqlite3` 及 `personal_lab/runs/`，并在子进程启动时主动剥离 `P05O_*` 等研究主线授权变量，物理杜绝误触 `.lab/p05o/`。
- 新增 `GET / PATCH /api/personal-budget` 与「设置与环境」内的**个人独立预算账本**配置面板，默认仍保持 fail-closed 锁定（`enabled=false`、`cap_cny=0`），防止零确认意外扣费。
- 打通 `POST /api/research`（个人实时启动）、`GET /api/runs/personal:{slug}/events`（增量 SSE 实时事件流）、`POST /pause`（写入 `pause` 检查点哨兵安全暂停，不强杀）与 `POST /resume`（从检查点恢复）。
- 同步修复本地数据探测路径，准确识别 `panel_long_2009_2025.parquet`（165.3 MB）与 `wide_cache_2009_2025.npz`（503.3 MB）。

### 2.3 零模型费用真实逐日净值与动态回撤曲线引擎

- 新增 [nav_engine.py](../../apps/server/nav_engine.py) 与 `GET / POST /api/runs/{id}/nav`：直接复用 QuantEvo 原生 `--network none --read-only` Docker 隔离因子计算器（`quantevo/pi:p02`）与 TS-CSNet V2 双周 Top-50 回测引擎（通过 `observer` 钩子采集完整逐日序列），计算结果只写入本地缓存 `apps/server/data/nav_cache/`，绝不修改历史档案。
- 实测 `p05k:h1-e1`（2017-01-09 至 2025-12-31，2,182 个交易日）：本地复算 1x 年化超额 `-9.695%`、IR `-1.500` 与 `audit.json` 归档 `-9.69%` 完全一致（`consistent_with_archive = true`），并精确计算策略最大回撤 `-67.14%`（2024-09-13）与超额最大回撤 `-61.06%`（2025-03-06）。
- 在 `ResearchCharts` 中直接渲染**策略累计净值 vs 中证500全收益基准与超额净值曲线**及**动态回撤曲线（Underwater Drawdown）**，并在未缓存档案上提供一键「本地复算逐日净值与回撤 (¥0.00)」入口。

### 2.4 多版本研究对比（指标 + 源码 Diff）与本地研究附件导入

- 新增 [compare.py](../../apps/server/compare.py)、`POST /api/compare` 与独立页面 [CompareView.tsx](../../apps/client/src/pages/CompareView.tsx)：支持从左侧导航「研究对比」、档案表多选勾选或工作台一键对比 2–4 项研究，展示核心实证指标及 `B − A` 差值、分期 Rank IC 叠加对比图、独立审计门禁对照表以及主因子代码 `unified_diff` 逐行差异视图（支持一键复制 Diff）。
- 新增 [attachments.py](../../apps/server/attachments.py) 与 `/api/attachments` 接口，正式开放首页输入框「附件」按钮（支持 `.md` / `.txt` / `.py` / `.csv` / `.json`，上限 5 MB）：对 `.csv` 仅解析行列数、列名、数值列与时间跨度摘要，**绝不向外部模型外发行级明细**；对 `.py` 执行 AST 语法与函数签名提取，并支持随会话持久化与随时移除。

---

## 3. 自动化测试与真实浏览器验收

- **后端 `pytest`**：`tests/test_ui01_server.py` **7 / 7 通过**（含 UI-01 全部 4 项回归 + 多版本对比与 Diff + 本地 CSV 脱敏解析与扩展名拦截 + 个人独立账本及真实子进程暂停/恢复/SSE 全链路生命周期验证）。
- **前端 `vitest` & 生产构建**：`src/App.test.tsx` **4 / 4 通过**，`tsc -b && vite build` 零错误。
- **真实浏览器审校（1440×900，纯白浅色 & 深色）**：`0` HTTP 请求失败，`0` 控制台/页面报错，并在截图复核中即时修复了对比表负费用符号格式（`-¥0.0393`）与选择器截断样式。

---

## 4. UI-02 实测截图

### 4.1 纯白研究首页（含已解锁本地附件入口）

![UI-02 纯白研究首页](./screenshots/ui02_01_home_purewhite.png)

### 4.2 工作空间实证图表 — 真实 2017–2025 逐日净值与动态回撤曲线（`p05k:h1-e1`）

![UI-02 真实逐日净值与回撤曲线](./screenshots/ui02_02_workspace_nav_purewhite.png)

### 4.3 研究版本对比 — 核心指标、差值与分期 Rank IC 叠加图

![UI-02 研究版本对比指标](./screenshots/ui02_03_compare_metrics_purewhite.png)

### 4.4 研究版本对比 — 独立审计门禁矩阵与主因子源码 Unified Diff

![UI-02 审计门禁与源码 Diff](./screenshots/ui02_04_compare_diff_purewhite.png)

### 4.5 设置与环境 — 独立个人预算账本（`personal.sqlite3`）与宽表缓存探测

![UI-02 设置与个人预算账本](./screenshots/ui02_05_settings_purewhite.png)

### 4.6 单色黑曜石深色主题 — 研究对比页

![UI-02 深色模式研究对比](./screenshots/ui02_06_compare_dark.png)
