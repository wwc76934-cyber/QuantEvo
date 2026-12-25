# QuantEvo Product UI-01 — 验证报告（Validation Report）

## 1. 验证基线与范围

- **产品分支**：`codex/ui01-agent-client`
- **基准研究提交**：`f11636680d4161faff78a22f704305f189bc465b`（位于 `origin/codex/p05o-quant-research-runtime`，包含参考提交 `68b78f49f25447b1e93b56bf1465b89af18e82d9`）
- **验证原则**：
  - 零干扰并行：严禁修改 `quantevo/`、`experiments/` 或 `.lab/p05o/` 下的历史档案与费用账本。
  - 零付费消耗：本次 UI-01 全部开发、联调与验收均未发起云端付费模型调用（`¥0.00`）。
  - 端到端实测：同时完成后端自动化测试、前端组件测试、生产构建与真实浏览器跨分辨率/双主题人工视觉审校。

---

## 2. 自动化测试结果

### 2.1 后端单元测试（FastAPI + 真实历史档案适配器）

执行命令：

```powershell
D:\QuantProjects\QuantEvo\.lab\env\Scripts\python.exe -m pytest -q tests/test_ui01_server.py
```

结果：**4 / 4 通过**（耗时 `5.68s`）：

| 用例 | 覆盖内容 | 结果 |
|---|---|---|
| `test_health_and_capabilities_never_leak_secrets` | 本地环回检查、能力探测、P05-O 隔离状态、默认付费锁闭、严禁泄露 `sk-` / `LLM_API_KEY=`、确认默认模型为 `deepseek-ai/DeepSeek-V4.1-Flash` 且无 `V3.2` | PASS |
| `test_real_historical_archives_preserve_honest_statuses` | 只读加载 `experiments/p05{k,m,n,o}/runs/` 全部 55 条真实档案，验证 6 个代表性历史案例状态映射与诚实口径完全一致（`h1-e1`、`shares-m`、`risk-n`、`risk-m`、`activity-t`、`trend-c`） | PASS |
| `test_run_detail_charts_code_events_ask_and_export` | 详情加载、真实图表数据（含 `has_daily_nav=false` 诚实声明与短横轴标签）、代码/事件/报告读取、SSE 事件流、签名证据 `ask` 精确返回 `exp3` 回测指标（`-9.69%`、`22.728x`）、Markdown 导出无副作用 | PASS |
| `test_session_crud_soft_delete_and_fail_closed_paid_launch` | 产品会话草稿创建、重命名、收藏、软删除（确认底层历史档案不受影响）、未解锁授权时真实付费启动 fail-closed 返回 `403` | PASS |

### 2.2 前端单元测试与生产构建（Vitest + TypeScript + Vite）

执行命令：

```powershell
Set-Location apps\client
npm test
npm run build
```

结果：
- **Vitest**：`src/App.test.tsx` **3 / 3 通过**（研究首页示例填充不自动发送、深浅主题切换、历史档案工作台渲染与证据追问交互、设置页能力展示）。
- **TypeScript + Vite Production Build**：`tsc -b && vite build` 零错误完成，产物输出至 `apps/client/dist/`，由 FastAPI 单进程统一托管于 `http://127.0.0.1:8765`。

---

## 3. 真实浏览器端到端与视觉审校

由独立浏览器在真实本地生产服务 `http://127.0.0.1:8765` 上完成两轮全链路交互测试与截图审校（覆盖 `1920×1080`、`1440×900`、`1366×768` 三种桌面视口，以及浅色/深色双主题）：

### 3.1 功能链路验收清单

| 验证项 | 验证结果 | 说明 |
|---|---|---|
| 首页研究输入与示例点击 | PASS | 点击 4 条精选示例仅填入输入框并可编辑，不自动发起付费请求；草稿自动持久化 |
| 创建研究草稿与付费启动确认弹窗 | PASS | 草稿可保存至隔离 SQLite；点击启动实时研究弹出预算/隔离确认框（支持 `Escape` 关闭），默认保护模式下安全拦截不扣费 |
| 历史研究档案总览（55 条真实记录） | PASS | 完整展示 `P05-K / M / N / O` 55 场真实研究，支持按阶段、状态与关键字筛选，状态徽章诚实区分“研究通过·拒绝假设”“被审计否决”“实验完成·审查未过”“计算完成·待独立复核”等 |
| 三栏研究工作空间与拖拽分栏 | PASS | 左侧历史与导航、中间对话与可折叠工具时间线、右侧 7 标签研究面板（概览/研究计划/实验/图表/代码/证据/报告）工作正常，支持隐藏/展开与全屏阅读 |
| 签名证据追问（`POST /api/runs/{id}/ask`） | PASS | 对 `p05k:h1-e1` 提问“交易成本和回测表现如何？”，返回真实 `exp3` 签名回测数据（`0x -3.60%`、`1x -9.69%`、`2x -15.41%`、`IR -1.500`、换手 `22.728x`），明确标注非模型自由续写且零模型费用 |
| 真实 ECharts 金融图表与无伪造净值声明 | PASS | 渲染分期与波动率 Rank IC、组合交易成本情景、增量控制检验（残差 IC + NW t）、风险因子暴露 4 类真实图表；诚实声明未伪造日频净值曲线 |
| Markdown 报告、代码复制与导出 | PASS | 完整渲染表格、代码块与中文长文排版，支持一键复制、导出 `.md`、打印/保存 PDF 及“基于此创建研究草稿” |
| 页面硬刷新（`F5` / `reload`）恢复 | PASS | 刷新后状态保留且零白屏崩溃，HTTP 请求失败数 `0`，Console / Page Error `0` |
| 浅色/深色主题与窄屏适配 | PASS | 暖白低饱和浅色主视觉与冷静深色主题对比度清晰，在 `1366×768`、`1440×900`、`1920×1080` 下均无水平溢出或关键控件遮挡 |

### 3.2 浏览器实测发现并修复的真实缺陷

以下问题均在真实浏览器截图与交互测试中暴露，并在最终构建前完成根因修复与回归验证：

1. **生产构建刷新白屏崩溃**：早期 Vite `manualChunks` 将 `react-markdown` 与 `react` 拆分至不同 chunk，导致生产包刷新初始化顺序异常。**修复**：移除自定义 `manualChunks` 拆分，同时在 `apps/client/src/main.tsx` 增加全局 React `ErrorBoundary`，并在 `App.tsx` 校验失效 `activeSessionId` 回退逻辑。复测硬刷新 `0` 崩溃。
2. **底部 Toast 提示遮挡输入框提示文案**：原 Toast 位于 `bottom-5 left-1/2`。**修复**：迁移至 `top-4 right-5`，彻底消除遮挡。
3. **`p05n:risk-n` 状态误归类为预算中断**：`audit.json` 中回测实验字段为 `name="bt"`、`role="bt:exp1"`，原判断仅匹配字面 `role == "bt"`。**修复**：在 `apps/server/archives.py` 兼容 `name == "bt"` 与 `role.startswith("bt")` 后准确归类为“计算完成 · 待独立复核”。
4. **历史档案 `ask` 检索回测实验显示 `—`**：同样因 `role="bt:exp1"` 触发了因子 IC 格式化分支而非回测分支。**修复**：扩展回测识别条件并新增 `pytest` 回归断言；复测真实返回 `-9.69%`、`22.728x` 等完整指标。
5. **图表 1 横轴标签隔项隐藏 & 图表 3 图例与坐标轴名称贴近**：ECharts 默认自动间隔跳过了 6 个标签中的 2 个，且图表 3 右轴标题靠近图例。**修复**：缩短图表 1 横轴分类标签为 `["全期", "2010–16", "2017–21", "2022–25", "低波市场", "高波市场"]` 并设置 `interval: 0`；将图表 3 图例移至左上角留白区（`grid.top = 38`）并去除重复轴名。
6. **侧边栏档案计数初次加载短暂闪现 `0`、确认弹窗缺少 `Escape` 快捷键及窄屏提示行换行**：均已修复（未加载完成前显示 `—`、`LaunchModal` 支持 `Escape` 关闭、底部提示栏启用 `flex-wrap`）。

---

## 4. 界面实测截图

### 4.1 研究首页（浅色主题，1440×900）

![研究首页浅色主题](./screenshots/01_home_light.png)

### 4.2 历史研究档案总览（55 条真实记录，浅色主题）

![历史研究档案总览](./screenshots/02_archive_light.png)

### 4.3 研究工作空间 — 概览与过程时间线（`p05k:h1-e1`，浅色主题）

![研究工作空间概览](./screenshots/03_workspace_overview_light.png)

### 4.4 研究工作空间 — 实证图表（修复优化后，浅色主题）

![研究工作空间实证图表](./screenshots/04_workspace_charts_light.png)

### 4.5 研究工作空间 — 完整 Markdown 研究报告（浅色主题）

![研究工作空间完整报告](./screenshots/05_workspace_report_light.png)

### 4.6 研究工作空间 — 深色主题 + 签名证据追问 + 实证图表

![研究工作空间深色主题与签名追问](./screenshots/06_workspace_dark_ask_charts.png)

### 4.7 设置与环境状态（深色主题，真实 Docker/数据/预算隔离探测）

![设置与环境状态深色主题](./screenshots/07_settings_dark.png)

### 4.8 1366×768 紧凑笔记本桌面视口验证

![1366x768 桌面视口验证](./screenshots/08_workspace_1366.png)

---

## 5. 当前已知边界与诚实披露

1. **付费实时研究默认锁定（Fail-Closed）**：为严守不触碰 P05-O 预算账本（`¥2.9477 / ¥20.00`）与不擅自消费原则，`POST /api/research` 的 `launch_mode="live"` 默认返回 `403`。后端已预留受控启动适配层与确认弹窗，待后续负责人配置独立产品账本目录及显式环境变量开关 `QUANTEVO_UI_ALLOW_PAID_RUNS=1` 后方可触发真实云端研究。
2. **日频净值与回撤曲线**：当前 `experiments/p05{k,m,n,o}/runs/*/audit.json` 与回执仅保存汇总回测指标（0x/1x/2x 年化超额、IR、Sharpe、年化换手、Beta），未落盘逐日净值序列。客户端严格遵循不伪造数据原则，在图表页明确标注 `has_daily_nav = false`，待底层研究运行时增加逐日净值输出后即可直接接入渲染。
3. **历史报告中的公式写法**：部分早期历史档案（如 `p05k:h1-e1`）原始 Markdown 使用纯文本/Unicode 表达公式而非 `$...$` LaTeX 语法；前端已集成 `remark-math` + `rehype-katex` 与 KaTeX 字体资源，后续包含标准 LaTeX 语法的新报告将自动渲染数学排版。
4. **单用户本地部署边界**：本阶段聚焦本地单机桌面端 Web 应用（绑定 `127.0.0.1`），不包含多租户账号、商业计费、文件上传解析或云端部署。
