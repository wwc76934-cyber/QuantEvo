# QuantEvo

**面向量化金融研究的自主科研 Agent 系统 · Autonomous Quantitative Research Agent**

[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-18181b.svg)](pyproject.toml)
[![Release](https://img.shields.io/badge/version-1.0.0--rc-0f766e.svg)](docs/release/V1_RELEASE_NOTES.md)
[![License: MIT](https://img.shields.io/badge/license-MIT-3f3f46.svg)](LICENSE)
[![Offline CI](https://img.shields.io/badge/offline_demo-zero_api_key-2563eb.svg)](#快速开始零密钥离线体验)

[English Overview (README_EN.md)](README_EN.md) · [真实研究案例](docs/cases/CASE_01_LOW_VOLATILITY_AND_COSTS.md) · [数据准备协议](docs/DATA_PROTOCOL.md) · [科研归档与复算](docs/research_archive/README.md) · [结项与面试指南](docs/portfolio/INTERVIEW_AND_CLOSING_GUIDE.md) · [V1.0 发布说明](docs/release/V1_RELEASE_NOTES.md)

---

## 一、项目定位与解决的实际问题

通用 Coding Agent 直接应用于量化金融研究时，普遍存在四类致命可信性缺陷：

1. **隐蔽的未来信息泄漏**：回测未做物理时间截断、缺少 Purge 间隙、使用当前成分股回填全历史，或引入全样本标准化。
2. **公式定义与数值漂移**：混淆收盘至收盘与纯日内收益、将截断算子 `negative(x) = max(-x, 0)` 误作取相反数 `-x`，或擅自更改统计窗口与分母。
3. **样本内过拟合选拔**：仅按探索集回测收益排序，导致 Agent 把用户原始研究假设替换为样本内偶然高 IC 变体。
4. **研究报告幻觉与自相矛盾**：正负号写反、把五项标准风格控制误称为“已执行竞争项联合控制”，甚至同一份报告前一段声明主/对照同为负、后一段却宣称“两者方向不同”仍通过模型自审。

**QuantEvo V1.0** 通过**推理平面与可信裁决平面严格解耦**，使大模型能够在受控量化环境中自主提出假设与竞争解释、执行双引擎独立数值核验、开展多成本回测、识别并修复研究错误，最终交付**每一项数字、方向对比与结论边界均可程序追溯**的结构化中文研究报告。

---

## 二、核心能力与应用价值

- **自然语言端到端研究**：支持**指定假设验证**、**开放式自主因子探索**、**不可验证任务诚实拒答**与**历史研究归档导出**，无需理解任何内部研发阶段代号。
- **双引擎独立数值 Oracle + 前缀因果性检测**：所有主因子与竞争对照均同时经由编译计算图引擎与纯 NumPy 独立 AST 逐日遍历 Oracle 交叉复核（误差 `< 1e-8`），并执行尾部物理截断前缀因果检验。
- **程序锁定事实与 9 项确定性可信防线**：程序直接生成签名实测表、主/对照方向关系与控制边界，结合实体作用域校验、AST 端点/截断语义检测、跨论断矛盾拦截与容错加固审核器，从根源阻断报告幻觉。
- **严谨预算与异常治理**：内置原子 SQLite 微元级账本、HTTP 429 阶梯退避、HTTP 402/401/403 立即熔断与断点恢复，单次完整多轮研究费用低至 **`¥0.07`**。
- **双模式开箱即用**：**Mode 1（Offline Demo）** 零 API Key、零私有数据即可跑通端到端合成研究、历史案例回放与公式核验；**Mode 2（Live Research）** 配置凭据与授权面板即可开展真实自主量化研究。

---

## 三、产品界面与真实演示截图

QuantEvo 提供与 V1.0 运行时无缝集成的本地 Web/桌面工作台（`quantevo ui`），支持浅色纯白与深色双主题，展示全部真实研究过程、公式代码、分期与波动状态 RankIC、0x/1x/2x 交易成本情景及可导出中文报告（严禁使用虚构数据）：

| 浅色工作台：研究轨迹与结构化中文报告 | 深色工作台：实证图表、费用情景与签名证据检索 |
| :---: | :---: |
| ![QuantEvo 浅色工作台与结构化报告](docs/assets/workbench-light-report.png) | ![QuantEvo 深色图表与费用分析](docs/assets/workbench-dark-charts.png) |

---

## 四、整体系统架构与 Agent 研究流程

### 4.1 分层系统架构

```mermaid
flowchart LR
    U["用户 / 量化研究员"] --> CLI["统一 CLI (quantevo) & 本地 Web 工作台 (apps/server + client)"]
    CLI --> RT["QuantEvo V1.0 Research Runtime (冻结基线 Y0-V1)"]

    subgraph P1["推理与规划平面（固定基础模型 DeepSeek-V4.1-Flash）"]
        RT --> PLAN["任务理解 / 模式识别 / 缺字段拒答"]
        PLAN --> LOOP["多轮研究树探索（假设 + 竞争对照 + 错误修复）"]
        LOOP --> DRAFT["结构化研究论断撰写 (JSON Claims)"]
    end

    subgraph P2["确定性计算与可信裁决平面（独立代码执行）"]
        DSL["白名单量化 DSL 编译引擎"] --> ORA["独立纯 NumPy AST Oracle (< 1e-8) + 前缀因果检验"]
        ORA --> BT["物理切分 + Purge 间隙 + 0x/1x/2x 向量化回测"]
        BT --> SEL["公开意图优先候选选拔 (S2 / S1)"]
        SEL --> CRED["确定性事实表 + 实体作用域 + 跨论断核验 + 独立语义审核"]
    end

    LOOP <--> DSL
    BT --> DRAFT
    DRAFT --> CRED
    CRED --> REP["可信中文研究报告 (.md / .json) & 签名回执"]
```

### 4.2 单次研究任务执行流程

```mermaid
flowchart TD
    A["输入自然语言研究目标"] --> B{"数据字段可得性预检"}
    B -- "缺失北向/L2/财报等字段" --> R["诚实拒答（标注缺失观测，禁止编造代理）"]
    B -- "字段齐全" --> C["探索集 2010–2019：生成主因子与竞争对照"]
    C --> D["预检（语法/量纲/方向/窗口/新颖性）→ 失败则自主修复"]
    D --> E["执行双引擎计算 + 风格残差 + 0x/1x/2x 回测，写入研究树"]
    E --> F{"预算与早停决策"}
    F -- "继续迭代" --> C
    F -- "结束探索" --> G["意图保持选拔 (S2/S1) → 验证集 2020–2022 独立复核"]
    G --> H["（可选单次开封）封存留出集 2023–2025 最终测量"]
    H --> I["程序生成签名事实与方向对比表 + 模型撰写结构化论断"]
    I --> J["V1.0 确定性可信核验 + 独立扁平 JSON 语义审核 → 交付报告"]
```

---

## 五、端到端真实研究案例（零事后挑选，可离线复验）

全部案例均基于动态中证500真实历史面板与封存签名回执，不美化负面结果，均可通过 `quantevo replay <case_id>` 零费用复验：

| 案例 | 研究主题 | 核心实证与机制亮点 | 详细报告 |
| :--- | :--- | :--- | :--- |
| **案例一** | **日内低波动效应、隔夜竞争对比与交易成本** | 13 日日内振幅在 717 天留出期呈现显著负向预测（`RankIC = -0.05541, t = -6.24`，五项风格控制残差 `-0.02631, t = -5.11`），与隔夜低波动方向一致（`+0.03321, t = +4.85`）；揭示 11.13x 换手下 `2.72%/年`（1x）与 `5.34%/年`（2x）费用侵蚀 | [CASE_01](docs/cases/CASE_01_LOW_VOLATILITY_AND_COSTS.md) |
| **案例二** | **Agent 自主纠错** *(含受控故障注入标注)* | 主案例 `yc1` **`[受控故障注入]`** 注入错误 5 日对照窗口，Agent 经停机复查后调用 `control_repair` 保持主项不变、修复至 21 日同窗对照并完成 711 日验证（费用 `¥0.0677`）；伴随无注入自然案例 `y06` 展示执行前自主修正多余负号 | [CASE_02](docs/cases/CASE_02_AUTONOMOUS_SELF_CORRECTION.md) |
| **案例三** | **开放式自主因子研究与科学反思** | 开放主题“成交活跃度 × 尾部风险”下，Agent 自主经 3 轮演化（乘积 → 60 日 Spearman 秩相关 → 15 日平滑与 Pearson 对照），将换手由 `13.12x` 降至 `8.51x`，诚实报告留出期负超额并公开事后语义审计局限 | [CASE_03](docs/cases/CASE_03_OPEN_ENDED_FACTOR_RESEARCH.md) |

---

## 六、量化数据、回测方法与可信核验

- **样本物理隔离**：探索集（`2010–2019`）、验证集（`2020–2022`）与单次开封封存留出集（`2023–2025`）在加载阶段即物理截断未来行，区间之间设置 Purge 间隔；信号严格基于 `t` 日收盘前可得信息，于 `t+1` 日开盘执行，前瞻收益标签为 `open(t+6)/open(t+1)-1`。
- **风格控制边界透明**：`partial_ic` 控制行业、对数流通市值与滚动 Beta；`full_ic` 控制行业、对数流通市值、`ret5`、`vol10` 与 `low_turn60`；**主因子与竞争因子分别独立测量，报告严禁将风格控制冒充竞争项联合控制**。
- **独立向量化回测引擎**：V1.0 内置零外部私有目录依赖的 Top-K 等权双周再平衡回测引擎（`quantevo/v1/config.py`），统一报告 `0x / 1x / 2x` 三档交易费用年化超额、年化换手、最大回撤、夏普比率与 IR。
- **确定性可信核验（`E_V1-1.0`）**：修复历史实测中暴露的全部 9 类发布阻塞缺陷，包括主/对照原始 IC 实体错绑、同/反向对比错误（确定性拦截真实历史 `y11` 矛盾）、收盘/日内端点混淆（`x08`）、`negative()` 截断语义误解（`yb`）、未做联合控制宣称增量（`x01/x14/x15`）、零节点完成表述冲突（`x07`）与审核 JSON 附加字段异常（`y10`）。

---

## 七、关键实证结果摘要（独立复算可复现）

> 详细数据、统计检验、预算台账与实验性研究完整记录见 [Research Archive](docs/research_archive/README.md) 与 [historical_consolidation_v1.json](experiments/v1/historical_consolidation_v1.json)。

- **稳定生产基线确立（`Y0-V1`）**：在 12 道未曝光冻结可答任务上，统一证据隔离基线 `Y0` 实现 **`10/12 (83.3%)`** 可靠交付（单份交付成本仅 **`¥0.0693`**）+ **`2/2`** 正确拒答；相比之下，未经验证的自动经验注入组出现显著负迁移（`1/12`，六重校正 `p = 0.0234`）。因此 V1.0 冻结 `Y0-V1` 为正式基线，**默认关闭自动经验学习、在线记忆更新与自主 Harness RSI**。
- **意图保持选拔独立复算**：对跨越三轮真实实验的 **130 条含合格候选的历史冻结轨迹**（来自 38 道去重题目 × 多实验臂的**轨迹回放**，非 130 道独立题目成功率）独立重算：纯探索回测排序（`S0`）保留 **`111/130 (85.38%)`**，简单首候选保护（`S1`）与公开意图优先（`S2`）均保留 **`130/130 (100.0%)`**；其中 `S2` 在受控故障注入纠错任务中进一步保留了修复后的合法候选。
- **V1.0 离线工程验收全通**：全新冻结的 **20 道可答任务** `20/20` 通过双引擎编译与严格契约校验，**10/10 项真实故障注入与报告真实性回归测试**（含 `y11` 真实报告矛盾拦截）全部通过；全新临时虚拟环境安装验证全通。全新 27 题/51 场云端实时终验已准备就绪并预算控制在 **`< ¥10`**（待独立授权后执行）。

---

## 八、快速开始（零密钥离线体验）

### 安装（Python 3.11+）

```bash
git clone https://github.com/wwc76934-cyber/QuantEvo.git
cd QuantEvo
pip install -e ".[dev]"
```

### Mode 1：离线演示与复验（无需 API Key、无需私有行情数据）

```bash
# 1. 环境与配置自检
quantevo doctor

# 2. 一键运行端到端合成数据研究演示（双引擎 Oracle + 前缀因果 + 0x/1x/2x 回测 + 中文报告）
quantevo demo

# 3. 零成本离线回放三份真实封存研究案例
quantevo replay
quantevo replay case1-low-volatility-cost
quantevo replay case2-autonomous-self-correction
quantevo replay case3-open-ended-factor-research

# 4. 独立验证任意主/反证公式对的编译、双引擎数值一致性与前缀因果性
quantevo verify \
  --main "neutral(-rolling_std(safe_div(hfq_close, hfq_open) - 1, 20))" \
  --challenge "neutral(-rolling_std(safe_div(hfq_open, lag(hfq_close, 1)) - 1, 20))"

# 5. 运行全量历史复算与 V1.0 离线验收测试
quantevo audit
pytest -q tests/test_v1_release.py
```

### Mode 2：接入模型与授权数据运行真实研究

1. 复制 `.env.example` 为 `.env`，填入您的模型凭据 `QUANTEVO_API_KEY` 与授权数据目录 `QUANTEVO_DATA_DIR`（数据格式详见 [docs/DATA_PROTOCOL.md](docs/DATA_PROTOCOL.md)）。
2. 启动真实自主研究或本地 Web 工作台：

```bash
# 启动实时自主研究（默认单次硬预算 ¥1.00，原子 SQLite 账本保护）
quantevo research "检验动态中证500中20日日内低波动效应，并以同窗隔夜低波动为竞争对照"

# 查询历史运行并导出 Markdown / JSON 报告
quantevo list
quantevo export <run_id> --out report.md

# 启动本地 Web/桌面工作台（需安装 UI 依赖：pip install -e ".[ui]"）
quantevo ui
# 访问 http://127.0.0.1:8765（仅监听本机回环地址）
```

---

## 九、项目目录导航

```text
QuantEvo/
├── quantevo/
│   ├── v1/                  # V1.0 正式运行主线（config / credibility / runtime / cli / cases / consolidation / acceptance）
│   ├── p05q/                # 白名单量化 DSL 编译器、独立 AST 数值 Oracle、原子账本与 LLM 客户端
│   ├── p05t/                # 统一物理切分评估器与安全熔断基础设施
│   ├── p05v/ p05w/ p05x/ p05y/  # 意图契约、公开意图选拔、X1.2 独立审核与 Y0 基线组件
│   └── p03/ .. p05u/        # 历史科研与实验性 RSI/记忆归档代码（默认不启用）
├── apps/
│   ├── server/              # 本地 FastAPI 后端（集成 /api/v1/* 与历史研究档案）
│   └── client/              # React 19 + TypeScript + ECharts + KaTeX 科研工作台前端
├── docs/
│   ├── cases/               # 三份面试展示级真实研究案例报告
│   ├── portfolio/           # 项目结项报告与技术面试准备手册
│   ├── research_archive/    # P01–P05-Y 完整演进、能力清单与独立复算
│   ├── release/             # V1.0 发布说明、已知问题与合并方案
│   ├── assets/              # 真实工作台截图
│   └── DATA_PROTOCOL.md     # 零私有数据协议与授权行情格式规范
├── experiments/v1/          # V1.0 离线复算、验收校验与预算估算机器可读 JSON
├── tests/test_v1_release.py # V1.0 可信性、运行时、历史复算与后端集成回归测试
├── pyproject.toml           # 正式 Python 包定义与 `quantevo` CLI 入口
└── .env.example             # 环境变量配置模板（无真实密钥）
```

---

## 十、研究限制与风险声明

- **非投资建议声明**：QuantEvo 是面向量化研究工程化与 AI Agent 可信评测的开源研究平台，**不构成任何投资建议、收益承诺或实盘交易指令**。
- **数据与回测边界**：Mode 1 离线演示基于确定性合成数据；历史实证案例仅覆盖特定样本期间（2023–2025 封存窗口），且回测采用固定双边费率模型，未包含市场冲击成本、流动性容量与融券限制。
- **验收状态透明**：当前 V1.0 已完成全部离线工程验收、真实故障注入回归与全新环境安装验证；全新 27 题/51 场云端实时模型终验已在 [V1_RELEASE_NOTES.md](docs/release/V1_RELEASE_NOTES.md) 中完成预算核算（`< ¥10`），待独立预算授权后执行。

---

## 十一、开源依赖与致谢

感谢以下优秀开源项目为 QuantEvo 提供坚实基础：
- 核心科学计算与数据栈：[NumPy](https://numpy.org/)、[Pandas](https://pandas.pydata.org/)、[SciPy](https://scipy.org/)
- 量化研究与 Agent 架构参考：[Qlib](https://github.com/microsoft/qlib)、[RD-Agent](https://github.com/microsoft/RD-Agent)、[NovaHarness](https://github.com/NashnovaResearch/NovaHarness)
- 工作台与可视化栈：[FastAPI](https://fastapi.tiangolo.com/)、[React](https://react.dev/)、[Vite](https://vite.dev/)、[Apache ECharts](https://echarts.apache.org/)、[KaTeX](https://katex.org/)、[Lucide](https://lucide.dev/)

本项目源码基于 [MIT License](LICENSE) 开源。
