# QuantEvo — Product UI-01 系统架构说明（`UI01_ARCHITECTURE.md`）

## 一、并行开发与工程隔离设计

UI-01 在完全独立的 git worktree 与分支中开发，与 `P05-O` 研究主线零冲突：

- **开发基线提交**：`f11636680d4161faff78a22f704305f189bc465b`（`origin/codex/p05o-quant-research-runtime`，严格包含参考提交 `68b78f49f25447b1e93b56bf1465b89af18e82d9`）
- **独立产品分支**：`codex/ui01-agent-client`
- **目录隔离**：全部产品代码位于 [`apps/server/`](../../apps/server/) 与 [`apps/client/`](../../apps/client/)，不修改任何 `quantevo/p05*` 核心研究代码或历史实验目录 `experiments/`。
- **存储隔离**：产品层会话、收藏、重命名与软删除记录保存于独立 SQLite 数据库 `apps/server/data/ui01_sessions.sqlite3`（已被 `.gitignore` 忽略）。删除或归档 UI 会话仅设置产品层 `deleted=1` 标记，**绝不删除或改动任何底层研究档案与实验证据**。
- **预算与账本隔离**：默认锁定真实付费研究（`paid_execution_enabled = False`），对 P05-O 账本仅采用 SQLite `?mode=ro` 只读查询或读取公开脱敏 `experiments/p05o/summary.json`，绝不向 `.lab/p05o/` 写入任何票据或占用正式实验预算。

---

## 二、分层架构图

```
┌──────────────────────────────────────────────────────────────────────┐
│  Browser / Desktop WebView (http://127.0.0.1:8765)                   │
│  apps/client — React 19 + TypeScript + Vite + Tailwind v4            │
│  ┌────────────┬──────────────────────────┬────────────────────────┐  │
│  │ Sidebar    │ Home / Workspace /       │ ArtifactPanel (7 Tabs) │  │
│  │ Sessions   │ Archive / Settings       │ ECharts · KaTeX · Code │  │
│  └────────────┴──────────────────────────┴────────────────────────┘  │
└───────────────────────────────────┬──────────────────────────────────┘
                                    │ HTTP JSON + SSE (Loopback 127.0.0.1)
┌───────────────────────────────────▼──────────────────────────────────┐
│  apps/server — FastAPI + Uvicorn (Single-User Local Backend)         │
│  ├── main.py            REST API, SSE /events, Static SPA Serving    │
│  ├── store.py           Isolated SQLite Product Session Store        │
│  ├── archives.py        Read-Only P05-K/M/N/O Archive & Ask Adapter  │
│  └── runtime_adapter.py Capability Probe, Safety & Isolation Guard   │
└───────────────┬───────────────────────────────────┬──────────────────┘
                │ Read-Only                         │ Guarded / Allowlisted
┌───────────────▼──────────────────┐  ┌─────────────▼──────────────────┐
│ experiments/p05{k,m,n,o}/runs/*  │  │ Local Runtime Environment      │
│ (Desensitized Signed Archives)   │  │ Docker · Pi · Panel · Secrets  │
└──────────────────────────────────┘  └────────────────────────────────┘
```

---

## 三、后端 API 契约（`apps/server/main.py`）

| 方法与路径 | 功能说明 | 安全与边界约束 |
|---|---|---|
| `GET /api/health` | 本地服务存活探针 | 仅监听 `127.0.0.1` |
| `GET /api/capabilities` | 探测 Docker、Pi 镜像、行情面板、凭据布尔状态、可用模型与 P05-O 只读隔离状态 | 绝不返回密钥明文或凭据路径 |
| `GET/POST/PATCH/DELETE /api/sessions` | 产品层研究草稿与会话管理（搜索、收藏、重命名、归档、软删除） | 仅操作 `ui01_sessions.sqlite3`，不影响原始档案 |
| `GET /api/runs` | 汇总并按真实状态分类 `p05k/m/n/o` 全部历史研究档案 | 只读；保留失败、否决、待复核等真实状态 |
| `GET /api/runs/{id}` | 返回研究详情、过程事件、实验对比、图表数据、源码、证据矩阵与报告 | 严格正则校验 `stage:slug` 防路径穿越 |
| `GET /api/runs/{id}/events` | SSE 事件流，增量推送可审计步骤 | 仅发送真实存在的时间线/实验事件 |
| `GET /api/runs/{id}/experiments` | 返回主因子/反证/回测指标及 ECharts 结构化数据 | 仅返回实测聚合指标，绝不推算逐日净值 |
| `GET /api/runs/{id}/evidence` | 返回 7 项独立审查、联合筛选门槛与失败/否决详情 | 区分因子有效性、策略盈利性与审查状态 |
| `GET /api/runs/{id}/report` | 返回完整研究报告 Markdown 与草稿标识 | 区分终审 `report.md` 与未过审 `raw.md` |
| `POST /api/runs/{id}/ask` | 对已归档研究执行控制端签名证据检索 | 严格对齐 `quantevo ask` 语义，非开放式 LLM 闲聊 |
| `POST /api/runs/{id}/export` | 导出 Markdown 或 JSON 研究摘要包 | 写入独立导出目录，不改动原档案 |
| `POST /api/research` | 创建本地零费用草稿，或对真实付费启动执行前置校验与隔离拦截 | 参数白名单校验；默认 fail-closed 拦截付费运行 |
| `POST /api/runs/{id}/pause` & `resume` | 运行控制适配接口 | 对只读历史档案显式返回 HTTP 409 保护 |

---

## 四、后续与研究主线（P05-O+）协调事项

1. **个人研究独立账本与运行入口**：当前 `quantevo/p05k/pilot.py` 与 `quantevo/p05o/__init__.py` 将 `--study-o` 绑定到 `.lab/p05o/ledger/shared.sqlite3` 及 `P05O_AUTHORIZED` 环境变量。若后续希望在 UI 中直接启动真实个人付费研究，建议在研究主线增加 `--personal-lab <dir>` 与独立个人账本路径参数，使 UI 的 `RuntimeAdapter` 可安全子进程调用而彻底不碰正式实验账本。
2. **逐日净值序列导出**：当前公开脱敏档案仅归档了聚合回测指标（0x/1x/2x 年化超额、IR、Sharpe、换手、Beta）。若后续研究主线在回测回执或导出包中附带脱敏后的逐日组合净值与回撤序列，前端 [`ResearchCharts.tsx`](../../apps/client/src/components/ResearchCharts.tsx) 可直接接入渲染净值与回撤曲线。
3. **桌面端封装接口**：前端全部通过相对路径 `/api/*` 与本地回环后端通信，后端单进程托管静态构建产物，后续可直接封装为 Electron 或 Tauri 应用而无需重写业务逻辑。
