# 最小量化研究环境：结构、部署与运行

## 1. 结构

```
quantevo/                     可信层（Agent 只能看到 tools/）
  data/build.py               由 csi500-alpha 原始缓存生成 visible / sealed 两份快照
  data/qlib_provider.py       由快照派生 Qlib 文件 provider（含时点 csi500.txt）
  tools/research.py           研究工具包：取数、标签、IC/RankIC/ICIR、分组、换手、Qlib 表达式
  gateway/server.py           预算网关：代管密钥、按运行限额、记录每次模型请求与响应
  contract.py                 Task / Run / Artifact / Grade 的最小契约与只追加索引
  runners/pi_runner.py        在容器中运行 Pi 研究会话
  runners/rdagent_runner.py   在容器中运行 RD-Agent(Q) fin_factor 原生循环
  grader/exec_factor.py       在断网容器中执行候选因子代码，做前缀不变性和跨股票探针
  grader/grade.py             三个维度分开的独立评测
  trace/normalize.py          把 Pi 与 RD-Agent 轨迹转成同一步骤格式
agents/pi/                    Pi 配置：models.json、quant-research skill、harness v2 扩展
agents/rdagent/               RD-Agent 镜像适配：模板替换、conda 垫片、数据准备
docker/                       sandbox、pi、rdagent 三个镜像
tasks/                        任务定义、夹具；tasks/hidden 为评测专用答案（不挂载）
experiments/p02/              运行记录、评分、安全检查、评测器对照
```

外部组件与版本：Qlib 0.9.7（pyqlib），Pi `@earendil-works/pi-coding-agent@1.10.0`，RD-Agent 源码 `484776c`，MLflow 2.22.5（随 Qlib 使用），模型 SiliconFlow `deepseek-ai/DeepSeek-V3.2`，向量 `BAAI/bge-m3`。

## 2. 一次运行的数据流

```
宿主机 runner ──docker run──▶ Agent 容器（qe-internal 网络，无密钥）
                                 │  /data            visible 快照（只读）
                                 │  /opt/quantevo    工具包（只读）
                                 │  /workspace       本次运行的工作区（可写）
                                 └─HTTP──▶ qe-gateway 容器 ──HTTPS──▶ SiliconFlow
                                             │ 真实密钥只在这里
                                             └ .lab/ledger：每次请求的 token、费用、请求与响应全文
运行结束 ─▶ experiments/p02/runs/<run_id>/{run.json, workspace/, trace/}
         ─▶ grade.py：断网容器内执行 submission/factor.py（可读 sealed）─▶ grade.json
```

## 3. 部署

前提：Windows + Docker Desktop（WSL2），P01 的 `.lab/env`（CPython 3.11.16 + 依赖锁），同级目录 `csi500-alpha/data/raw`。

```powershell
# 1. 数据快照与 Qlib provider（约 3 分钟）
$env:PYTHONPATH = (Get-Location).Path
.lab/env/Scripts/python.exe -m quantevo.data.build
.lab/env/Scripts/python.exe -m quantevo.data.qlib_provider visible
.lab/env/Scripts/python.exe -m quantevo.data.qlib_provider sealed

# 2. 镜像
docker build -t quantevo/sandbox:p02 -f docker/sandbox.Dockerfile .
docker build -t quantevo/pi:p02 -f docker/pi.Dockerfile .
docker build -f docker/rdagent.Dockerfile --build-context rdsrc=.lab/src/RD-Agent -t quantevo/rdagent:p02 .

# 3. 网关。密钥文件放在仓库外，只需两行 LLM_BASE_URL 与 LLM_API_KEY
$env:QUANTEVO_SECRET_ENV = 'D:\QuantProjects\.secrets\quantevo.env'
python scripts/gateway_up.py

# 4. 验收
.lab/env/Scripts/python.exe tests/security/check_sandbox.py
.lab/env/Scripts/python.exe -m pytest tests/test_toolkit.py -q
.lab/env/Scripts/python.exe tests/test_grader_controls.py
```

## 4. 运行与评测

```powershell
# 单次 Pi 运行（harness v2）
.lab/env/Scripts/python.exe -m quantevo.runners.pi_runner --task B_reversal --repeat 1
# RD-Agent(Q) 原生 2 轮
.lab/env/Scripts/python.exe -m quantevo.runners.rdagent_runner --loops 2 --repeat 1
# 顺序批量（内存小，一次只跑一个 Pi）
.lab/env/Scripts/python.exe scripts/p02_batch.py pi:C_open_explore:1 pi:E_review:1
# 评测与轨迹
.lab/env/Scripts/python.exe scripts/p02_postrun.py <run_id>
```

## 5. 研究契约

| 对象 | 存放 | 内容 |
|---|---|---|
| Task | `tasks/tasks.json` | 提示词、预算；评测答案另在 `tasks/hidden/` |
| Run（一次尝试） | `experiments/p02/runs/<run_id>/run.json` 与只追加的 `runs.jsonl` | Agent 名称与版本、模型、温度、镜像 ID、数据清单哈希、工具包与 skill 哈希、git 提交、状态、墙钟时间、模型用量与费用 |
| Artifact | `run.json.artifacts` | 工作区中每个文件的路径、SHA-256、大小、类别 |
| Trace | `trace/sessions/*.jsonl`（Pi 原生）、`trace/steps.jsonl`（统一格式）、`trace/llm_ledger.jsonl`（网关） | 每步工具调用与结果、每次模型调用的 token 与费用 |
| Grade | `grade.json` | 评测器写入；Agent 不能读写 |

规则：失败运行与成功运行一样写入索引；缺失值写 null 并说明原因；评测器只读候选代码的输出 parquet，不加载 pickle；候选代码在没有网络的容器中运行，不能写输入数据和评分代码。MLflow 仍由 Qlib 在 RD-Agent 内部使用；P02 没有另起 MLflow 服务，运行索引用文件即可满足当前规模。

## 6. 预算网关

- 配置 `configs/gateway.json`：全局 40 元封顶；单次 Pi 运行 3 元 / 80 次 / 80 万 token；RD-Agent 6 元 / 1,500 次 / 150 万 token。
- 计价按公开价格上沿：DeepSeek-V3.2 输入 4.5 元、输出 7 元每百万 token，缓存命中也按输入全价计。实际账单应低于台账。
- 被拒绝、失败、超时的调用都计入台账。流式响应缺少 usage 时按保守估计计费，不记为 0。
