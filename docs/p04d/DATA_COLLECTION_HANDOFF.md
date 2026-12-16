# QuantEvo P04-d — 数据采集与独立私测移交手册（Stage 5 Handoff: T03 & T12）

> **核心说明**：经 Track A 全面盘点（`experiments/p04d/data_inventory.json`），本地 `tscs-alpha` 与 `dfl-csi-alpha` 既有数据已完全覆盖 `2009–2025`（17 年日频量价/换手/估值/流通市值/PIT 申万一级行业/`H00905` 全收益指数）及 `2014Q1–2025Q4`（12 年 `pub_date` PIT 季报财务），**P04-d 全部核心任务均已无阻塞完成，无需强制下载任何新数据**。
>
> 本手册仅针对两项**可选/治理类人工操作**提供即拿即用的 Windows PowerShell 执行说明：
> 1. **可选数据增强（`GAP-01`）**：补齐 `2009Q1–2013Q4` 季报 PIT 财务（ROE/净利同比/现金流），使季报基本面与 2009–2025 量价面板年限完全对齐；
> 2. **独立私测保管验收（`GAP-03`）**：由负责人或独立保管账号对封存私测卷 `qe-p03-private-synthetic` 执行一次性独立验收（Coding Agent 严禁自行挂载或读取私测答案）。

---

## 一、可选数据增强：`GAP-01`（2009Q1–2013Q4 季报 PIT 财务增量采集）

### 1.1 已有数据与缺失对照
- **已有**：`D:\QuantProjects\dfl-csi-alpha\data\incremental\quarterly_reports\20140331.parquet .. 20251231.parquet`（48 期，`pub_date` 100% 非空）。
- **缺失（可选）**：`2009Q1–2013Q4`（20 期），`2009–2013` 目前仅具备日频估值（`pe_ttm, pb_mrq, ps_ttm, float_mv`），缺少季报 `roe`, `gross_margin`, `np_yoy`, `cfo_per_share`。
- **推荐数据源**：BaoStock 免费历史季报接口（`query_profit_data`, `query_growth_data`, `query_cash_flow_data`，与 `tscs-alpha` / `dfl-csi-alpha` 证券代码格式 `sh.600000` 完全一致，无需付费 Token；替代方案：Tushare Pro `fina_indicator`）。
- **预计体积与限速**：仅针对中证500 历史 `1,681` 只股票 × `20` 个季度（约 `33,620` 条查询），单文件约 `0.2 MB`（总计 `< 5 MB`），内置 `0.15s` 限速 + 失败 3 次重试 + **按季度断点续传**（跳过已存在 `.parquet`），预计总耗时约 `15–25` 分钟。
- **目标保存目录**：`D:\QuantProjects\QuantEvo\.lab\p04d\optional_quarterly_2009_2013\`（绝不覆盖 `dfl-csi-alpha` 原始文件）。

### 1.2 依赖安装与 Windows PowerShell 执行命令

```powershell
# 1. 确认 baostock 已安装在 QuantEvo 虚拟环境（如未安装则执行下一行）
D:\QuantProjects\QuantEvo\.lab\env\Scripts\python.exe -m pip install -U baostock

# 2. 执行可断点续传、带限速重试与进度日志的采集脚本（可随时 Ctrl+C 中断并重跑续传）
D:\QuantProjects\QuantEvo\.lab\env\Scripts\python.exe scripts\p04d_optional_fetch_2009_2013_financials.py `
  --start-year 2009 --end-year 2013 `
  --out-dir "D:\QuantProjects\QuantEvo\.lab\p04d\optional_quarterly_2009_2013"

# 3. 采集完成后执行自动数据质量验收（检查文件数、pub_date 非空率、重复键与范围）
D:\QuantProjects\QuantEvo\.lab\env\Scripts\python.exe scripts\p04d_optional_fetch_2009_2013_financials.py `
  --verify-only `
  --out-dir "D:\QuantProjects\QuantEvo\.lab\p04d\optional_quarterly_2009_2013"

# 4. 验收通过后，可选重建 2009-2025 面板以合并 2009-2013 PIT 财务（仅影响本地 .lab 缓存）
D:\QuantProjects\QuantEvo\.lab\env\Scripts\python.exe -m quantevo.p04d.long_panel
```

- 失败标的清单与运行日志自动写入 `D:\QuantProjects\QuantEvo\.lab\p04d\optional_quarterly_2009_2013\fetch_failures.jsonl` 与 `fetch.log`。

### 1.3 另一项商业级可选缺口（`GAP-02`，不建议用免费爬虫伪造）
- 历史日频中证500精确成分股权重与周内临时调整日需 Wind / JoinQuant / 中证指数官方授权接口；本地 `870` 期周频快照 + `H00905` 全收益指数已足以支持当前研究，严禁将非 PIT 单期权重快照 `csindex_latest_weights.parquet` 回填历史。

---

## 二、独立私测保管与一次性验收移交（T12：`qe-p03-private-synthetic`）

在负责人决定对某个通过 Level 1 + Level 2 的候选（或未来合并 `ARM_D + ARM_C` 的候选）执行**正式 H1 盲测准入**时，请使用独立保管者账号在无 Coding Agent 参与的会话中执行：

```powershell
# 1. 先校验候选的控制面 HMAC 证书与文件完整性（确保候选冻结且零篡改）
D:\QuantProjects\QuantEvo\.lab\env\Scripts\python.exe -m scripts.p04d_verify

# 2. 在独立只读沙箱中挂载封存卷 qe-p03-private-synthetic（仅暴露给可信评判进程，绝不向 Proposer/Experience Ledger 写入明文答案或种子）
docker volume inspect qe-p03-private-synthetic

# 3. 记录一次性盲测结果（仅输出汇总通过率、致命违规数与成本比，不落盘逐题隐藏答案），经负责人书面批准后再决定是否更新正式 agents/p04/h0。
```
