# QuantEvo P05-F 研究工作台使用指南 (`P05F_USER_GUIDE.md`)

本指南覆盖 [quantevo/__main__.py](file:///C:/Users/18137/.gemini/antigravity/worktrees/QuantEvo/human_supervised_rsi/quantevo/__main__.py) 与 [quantevo/p05f/cli.py](file:///C:/Users/18137/.gemini/antigravity/worktrees/QuantEvo/human_supervised_rsi/quantevo/p05f/cli.py) 提供的完整 CLI 入口（在仓库根目录、使用项目虚拟环境执行）。

---

## 一、启动前环境与预算预检（零云端费用）

```powershell
# 检查本地预算状态、模型禁用策略与三项解锁条件
python -m quantevo preflight

# 附加零计费 GET /v1/models 核验 DeepSeek-V4.1-Flash 实时在线状态
python -m quantevo preflight --check-catalog
```

---

## 二、自然语言启动自主量化研究

当负责人完成三项确认（10 元授权、供应商限额/上界确认、聚合统计外发范围确认）后，单条命令即可无人值守完成规划、写码、评估、反证、回测与报告交付：

```powershell
python -m quantevo research "研究中证500股票中低换手与动量组合的收益来源，并验证其独立预测价值" `
  --arm B1 `
  --authorize-paid-cny 10.0 `
  --provider-cap-confirmed `
  --egress-scope signed_aggregate_only `
  --egress-scope-confirmed
```

- 可选 `--arm B0|B1|S|B3`（默认 `B1`）、`--name <自定义会话ID>`。
- 若本机存在合法兼容 OpenAI SSE 接口的现代本地模型服务，可通过 `--endpoint http://127.0.0.1:<port>/v1` 启动独立离线实验（零云端费用，结果单独标注）。
- 若需人工/助手协作模式，可指定 `--mode operator_assisted_run`（与自主运行严格分表统计）。

---

## 三、查看进度、恢复、报告、追问与资产导出

```powershell
# 1. 查看研究进度、假设与已完成实验、剩余调用/时长/金额、900s 检查点及控制面验收状态
python -m quantevo status <run_id>

# 2. 中断后跨进程恢复（严格保持单调 query_index、已验历史回执与剩余预算）
python -m quantevo resume <run_id> --authorize-paid-cny 10.0 --provider-cap-confirmed --egress-scope signed_aggregate_only --egress-scope-confirmed

# 3. 查看完整研究报告（顶部附控制面 acceptance_status 核验横幅）
python -m quantevo report <run_id>

# 4. 追问历史研究（自动重验父会话全部 HMAC 回执并拦截篡改 claims.json）
python -m quantevo follow <run_id> "拆解零费用与一倍费用下的收益差距，并复核行业暴露" `
  --authorize-paid-cny 10.0 --provider-cap-confirmed --egress-scope signed_aggregate_only --egress-scope-confirmed

# 5. 列出工作区全部研究资产 / 导出可复现代码与脱敏回执包
python -m quantevo assets <run_id>
python -m quantevo export <run_id> --dest .\exports\<run_id>
```

---

## 四、运行 P1 6 场 Harness 对照试点与离线复验

```powershell
# 查看 P1 试点预检状态
python -m quantevo pilot preflight --check-catalog

# 解除三项阻塞后执行冻结的 6 场交错试点（Task 1: B0->B1->S; Task 2: S->B1->B0）
python -m quantevo pilot run --authorize-paid-cny 10.0 --provider-cap-confirmed --egress-scope signed_aggregate_only --egress-scope-confirmed

# 零云端费用的 P05-F 离线测试与端到端校验
python -m pytest -q tests/test_p05f.py
python -m scripts.p05f_verify
```
