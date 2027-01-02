# QuantEvo P04-d — 可信修复、确认性 RSI、16 年策略与奖励原型技术详情

## 一、Track B：最小可信修复与验证汇总（`tests/test_p04d.py` 6/6 全通）

1. **全字段外发边界 V2（`quantevo/p04d/egress_v2.py` + `gateway_d.py`）**：
   - 在转发至上游模型前扫描请求 JSON 全部顶层字段（含 `user`, `metadata`, `tools`, `extra_body`），拦截任何 `SH/SZ` 代码、原始行情行或密钥引用；
   - 将非回执 `bash` 输出（如 `/checks/trials_reconcile.py` 的 `OK:`/`FAIL:`）转为封闭结构化 JSON 状态码（如 `{"trusted_feedback": true, "kind": "check_mismatch", "declared_trials": 4, "evaluation_count": 3}`），彻底阻断任意文本借 `OK:` 前缀透传；
   - **剩余诚实边界**：Pi 交互式 `bash` 仍持有指向本地外发网关的短时 `QE_RUN_KEY`（无外网路由、无法接触 HMAC 密钥或上游 API Key），而不可信 `factor.py` 在独立无网无凭据 `worker_p04` / `worker_p04d_long` 容器中执行。
2. **证据层级与中间污染传播 DAG（`quantevo/p04d/evidence_tiers.py`）**：
   - 明确区分加密回执真实性（HMAC）与研究有效性 6 级状态：`EXECUTION_VALID` → `CAUSALITY_CHECKED` → `EXPLORATORY` / `CONFIRMATORY`、`INVALID`、`UNVERIFIED`；
   - 基于 `.qe_archive/experiments.jsonl` 的 `parent_experiment_id`/`prior_ref` 构建依赖图，自动将上游 `INVALID` 中间实验的污染状态传播至所有下游决策节点。
3. **控制面 HMAC-SHA256 候选证书（`quantevo/p04d/cert_hmac.py`）**：
   - 宿主机 `.lab/p04d/control/cert_hmac.key` 签发，绑定 `parent_harness_hash`, `candidate_harness_hash`, `verifier_version`, `runtime_env_digest`, `data_task_contract_hash` 与准入状态，并在加载前实时重算候选目录哈希（1 字节篡改或环境变更立即失败闭环）。
4. **BookV3 经验安全边界审计（`experiments/p04d/book_v3_empirical_audit.json`）**：
   - P04-c `240/240` 与 P04-d `662/662` 共 **`902/902` 已结算请求零上界突破**（P04-c `actual/reserved` 中位数 `0.186`、最大 `0.3136`）；明确将其界定为**经验安全估计而非数学上界**，并规定超额时全额实记实际费用并立即触发超限熔断。

---

## 二、Track C：门控 Proposer 与 E1 / E2 / E3 确认性 RSI 完整数据

### 2.1 T10 完成一致性门控 Proposer 对照（`experiments/p04d/stage2a_diagnosis_proposer.json`）

| 运行 | 模型 | 协议与轮次 | 费用（元） | 真实写盘 | 非法 `final` 拦截 | 最终状态与认证 |
|---|---|---|---:|---|---:|---|
| `M1` | `GLM-5.3-Flash` | 自定义循环 12 轮 | `0.1599` | 是（3 文件） | `0` | 轮次耗尽未及运行公测 |
| `M2` | `GLM-5.3` | 自定义循环 12 轮 | `2.2248`（`13.9×`） | **是（3 文件，彻底消除 P04-c 幻觉提交）** | `0` | 轮次耗尽未及运行公测 |
| `M1-r2` | `GLM-5.3-Flash` | 自定义拼接 18 轮 | `0.1992` | 否（历史膨胀 143k tok 触发 600s 超时） | `0` | `deadline_exceeded` |
| **`M1-nova`** | **`GLM-5.3-Flash`** | **NovaHarness 原生 `Agent`（紧凑观察窗口）** | **`0.1078`** | **是（`skills/budget_and_verdict.md`）** | **`0`** | **`ARM_C`（`d15f842f`）18/18 + Gate 3 + HMAC 全通** |

### 2.2 E1（Level 1）与 E3（Level 2）严格 AB/BA 顺序平衡对照（36 场 = 18 对）

| 实验层级与任务 | H0 有效完成 (95% CI) | `ARM_C` (`d15f842f`) 有效完成 (95% CI) | 不一致配对 (H0:CAND) / McNemar p | 保守费用比 (CAND/H0) | 实测 Token 比 / 耗时比 | `ARM_C` 机制触发 |
|---|---|---|---|---|---|---|
| **E1 Level 1**（6 区组 × `{amount_dev, open_liquidity_dev}`，24 场） | `10/12 (83.3%)` `[0.552, 0.953]` | **`12/12 (100.0%)`** `[0.758, 1.000]` | `0 : 2` (`p = 0.50`) | **`0.6934×`** (`0.594` vs `0.856` 元) | `0.689×` / `0.663×` | **`12/12 (100%)`** |
| **E3 Level 2**（2 区组 × `{amihud_val, vol_ratio_val, open_vol_rev_val}`，12 场） | `3/6 (50.0%)` `[0.188, 0.812]` | **`4/6 (66.7%)`** `[0.300, 0.903]` | `0 : 1` (`p = 1.00`) | `1.8473×`* (`0.441` vs `0.239` 元) | **`0.895×`** / **`0.650×`** | **`6/6 (100%)`** |
| **E1 + E3 合并（36 场）** | `13/18 (72.2%)` | **`16/18 (88.9%)`** | **`0 : 3`** | **`0.9447×`** (`1.034` vs `1.095` 元) | — | **`18/18 (100%)`** |

> *注：E3 中 `ARM_C` 的 `ce6160d7` 出现 1 笔瞬时断连不确定票据（保守计费 `~0.23` 元），在实测 Token 更少（`-10.5%`）、耗时更短（`-35.0%`）的前提下抬高了保守成本比，严格两级准入保持 `rejected_level2 -> retain_H0`。此外 E1 `open_liquidity_dev` 上 `ARM_C` 平均独立信号探索数为 `1.67`（vs `H0` `2.17`），存在轻微探索收敛权衡。

### 2.3 E2 四臂机制对照与 14 vs 20 次预算交互（`experiments/p04d/e2_four_arm_budget_interaction.json`）

| 臂别 | 14 次调用有效完成（4 场） | 14 次调用 `trial_discrepancy` | 14 次调用裁决错误 | 14 次总费（元） | 20 次调用有效完成（`open_liquidity_dev` 2 场） | 20 次总费（元） |
|---|---:|---:|---:|---:|---:|---:|
| `H0`（人工申报基线） | `2/4`（`open_liquidity` `2/2`） | `1/4` | `0/4` | `0.2463` | `2/2` | `0.1385` |
| `BE959E32`（仅核对脚本） | `1/4`（2 场 `agent_limit`） | `1/4` | `0/4` | `0.4671` | `1/2`（仍 1 场 `agent_limit`） | `0.3145` |
| `ARM_C`（核对+预算/裁决技能） | `1/4`（1 超时 1 耗尽） | `1/4` | `0/4` | `0.5109` | **`2/2`**（`2/2` 触发检查） | **`0.0968`** |
| **`ARM_D`（运行时自动同步客观计数）** | `2/4`（`open_liquidity` `2/2`） | **`0/4`** | **`0/4`** | `0.3780` | — | — |

> 注：`E2-14` 的 `open_falsify_dev`（4 臂 × 2 块 = 8 场）中，全部 7 场已交付运行均取得 `verdict_ok = True`（零 `opposes` 误判），但因任务提示未要求写 `notes.md` 而评测器硬性校验 `has_notes = True` 导致 `process.passed = False`；故该任务上最具辨别力的指标为 `trial_discrepancy`（`ARM_D` `0/2` vs `H0` `1/2`、`ARM_C` `1/2`、`BE959E32` 1 场未交付）。

---

## 三、Track D：16 年长周期因子复核与 TS-CSNet V2 最小策略回测（2017–2025 vs `H00905`）

| 策略 / 因子 | 来源 | 16 年 RankIC (`NW t`) | 2017–2025 年化收益 | 年化超额 vs `H00905` | 信息比率 IR | 最大回撤 MaxDD | 单边年化换手 |
|---|---|---:|---:|---:|---:|---:|---:|
| **`Agent_open_multifactor_16y`（波动率调节 230d 动量）** | **LLM 自主发现（`b25ee50d`）** | `+0.02778` (`+4.94`) | — | **`+6.52%`** | **`+0.564`** | — | **`3.64×`** |
| `LowTurn20_SingleFactor`（低 20 日换手） | 本地确定性基线 | `+0.04648` (`+8.42`) | `+6.18%` | `+2.84%` | `+0.189` | `-36.5%` | `4.68×` |
| `EW_4Factor_LowTurnover`（`EP+BP-vol60-turn20`） | 本地确定性基线 | `+0.04581` (`+6.33`) | `+4.92%` | `+1.62%` | `+0.067` | `-35.5%` | `3.41×` |
| `CSI500_EqualWeight_Baseline`（中证500 等权） | 基准对照 | — | `+3.48%` | `+0.22%` | `+0.026` | `-41.2%` | `0.85×` |
| `Agent_open_strategy_16y`（低换手复合） | LLM 自主发现（`cab5794f`） | — | — | `+0.12%` | `-0.045` | — | `7.39×` |
| `RollingRidge_6Factor_Purged`（3y 滚动 + 10d Purge） | 本地确定性基线 | `+0.04087` (`+6.90`) | `+2.18%` | `-1.03%` | `-0.129` | `-40.9%` | `9.14×` |
| `LowLiqInstab_Raw_Top50`（流动性不稳定原始） | 16 年复核基线 | `-0.04236` (`-13.45`) | `+1.57%` | `-1.63%` | `-0.255` | `-43.3%` | `18.08×` |
| `Agent_open_liq_16y`（10d 对数成交额波动） | LLM 自主运行（`1f4cf633`） | `-0.02352` (`-8.84`) | — | `-3.73%` | `-0.596` | — | `21.73×` |
| `LowLiqInstab_Neutralized_Top50`（全中性化残差） | 16 年复核基线 | `-0.01397` (`-6.22`) | `-5.85%` | `-8.81%` | `-1.467` | `-63.8%` | `17.11×` |

> **严谨性声明**：以上全部为复用 `tscs_alpha.v2.backtest.run_v2_backtest` 的探索性历史模拟回测（采用线性费率 10bps 买 / 15–20bps 卖与周频成分股快照，2022–2025 为已暴露历史，不含大资金市场冲击），**不构成实盘收益宣称**。
