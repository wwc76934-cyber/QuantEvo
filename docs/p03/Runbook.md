# P03 复核入口

所有命令在仓库根目录执行，使用 P02 的本地 Python 环境。公开仓库不分发市场面板、密钥、供应商原始请求、完整会话或独立测试卷。旧 SHA256SUMS 约束 P01 文件，故保留原首页，P03 入口是 [阶段报告](P03_Report.md)。

## 离线检查

完整 Git 历史可用时执行以下命令。核对冻结文件请关闭自动换行转换，保留原始字节。完整构造还要求与 P02 一致的授权输入及本地镜像。

```powershell
python scripts/verify.py
python -m pytest -q tests/test_toolkit.py tests/test_p03.py tests/test_p03_evidence.py
python -m scripts.p03_verify
```

本机另执行 `python scripts/verify.py --data` 及 `python -m scripts.p03_verify --local` 对照本机原始账本。后者重建 accounting.json。P02 的 test_grader_controls.py 直接作为脚本运行会回写历史文件，不用于 P03。复核 P03 反例时在新副本执行 `python -m quantevo.p03.controls`，会生成新计时记录。

## 构造与重放

1. 依 [P02 数据说明](../p02/Data_and_Boundaries.md)准备 v1 visible 与已暴露历史，在隔离副本运行 `python -m quantevo.p03.data`。输入、派生文件与切片哈希分别见 data.json 和 freeze.json。切片只保留 2022 年起。重新冻结时在空的 P03 输出目录做，已有清单拒绝覆盖。
2. `python -m scripts.p03_replay` 复核历史贡献与索引问题，`python -m scripts.p03_statistics` 运行合成及年度对照，`python -m scripts.p03_windows` 对比完整和不完整窗口。年度比较仅描述已有样本。
3. 需要 Docker 的计算使用 judge.py 指定的本地只读镜像。运行 `python -m scripts.p03_open` 前需已重建 .lab/p03/slice，已归档的 trial1.py.txt 可直接用于离线断网复算。复核任一固定题可调用 judge.audit，输入已归档的 factor.py 字节、可见切片、任务 kind、grade.cuts 和 independent。新评估使用新切点，已有 grade 不重写。
4. .lab/src/NovaHarness 固定为 [86983a3](https://github.com/NashnovaResearch/NovaHarness/tree/86983a3b6a4fea2191ffa719022cbeb767397e4f)，参考[论文](https://arxiv.org/abs/2612.07186)。执行 `python -m scripts.p03_nova`、`python -m scripts.p03_compare` 和 `python -m scripts.p03_experience`。比较只需公开投影，scripts.p03_trace 是从本机私有运行目录生成投影的步骤。
5. 私测初始化已完成，不属于常规复核。scripts.p03_private 仅供新独立保管环境一次性使用，不在任何研究镜像内操作私测。

## 冻结和调用边界

|批次|源码提交|清单|用途|
|---|---|---|---|
|预跑|6bec2f4|[freeze-smoke](../../experiments/p03/freeze-smoke.json)|成交量单场，发现连接关闭和流式结算时序问题|
|R1|251c4a1|[freeze-r1](../../experiments/p03/freeze-r1.json)|连接关闭显式告知，先结算再发 DONE。开放任务和首个区组，受中断，保留全部结果|
|R2|9604049|[freeze](../../experiments/p03/freeze.json)|所有组共用 evaluate.py、尽早交付提示和 UTF-8 读取。达到本地限制改为 403，标明 limit 和 breaker。并发上限由 5 降至 4。正式比较只用本批|

每场 run.json 的 freeze 是清单文件字节 SHA256。清单锁定 Pi 1.10.0、模型别名、配置、工具、扩展、代理、参考公式、数据及计划。Pi 采用镜像默认系统提示、新 agent-dir、无跨场记忆、无额外技能或 MCP，工具限 bash/read/edit/write。P02 Bash 扩展保留，默认 45 秒，显式最长 67.5 秒。独立内部 Docker 网络、每会话 2 CPU 和 2 GiB，外层限时 600 秒。代理仅转发指定聊天模型，n=1，温度 0.5，输出上限 3,072。模型服务端权重版本、随机种子和供应商缓存不可固定。镜像 ID 是本机内容标识，不保证另一主机能直接拉取。

**付费入口仅说明已执行操作。** 研究入口采用 `python -m quantevo.p03.run start stop`，其中 start/stop 代指零起整数半开区间。需已授权账户、QUANTEVO_SECRET_ENV 指向已有本地配置，以及跨批次共享的原始 P02 和 P03 账本。不能在缺账的新副本照搬历史授权。预跑 [0,1)，R1 和 R2 均先从 [1,20) 启动，发生基础设施故障停止发新任务，在途任务保留。R1 完成索引 1 至 5，R2 首次完成 1 至 9，续跑 [10,20) 在 13 后中止，验证按剩余区组两场一批。执行次序可对照每场时间戳。scripts.p03_grade_completed 与启动进程分离，无模型调用，仅消费已结束的 R2 产物。

### 费用核对

- 沿用 P02 模型估价，输入 4.5、输出 7 元/百万 Token，缓存不打折，逐请求向上取整至微元。参考[供应商计价页](https://www.siliconflow.cn/pricing)。这是预算口径，实际账单、账户余额和供应商临时调价无法由网关独立证明。
- 运行身份为随机短期令牌，网关按其哈希查只读授权，服务密钥不进研究会话。SQLite BEGIN IMMEDIATE 在转发前同时核单场、同任务和全阶段已结算与在途预留。每请求先占 134,144 Token 和 0.611328 元。成功按完整 usage 结算。异常或缺计量保留上界并熔断，超时不自动退款。预算不足以再预留一整次时可提前停止。
- 单场 14 次、30 万 Token、1.45 元，同任务 220 次、300 万、10 元，P03 共 360 次、650 万、20 元，并受历史累计 40 元限制。计划场数乘单场最坏值可能超过阶段上限，以共享事务为准。P02 历史按 17.389469 元计，未充值。既有 P02 服务不得同时开展另一个独立付费任务，共享限额只覆盖接入本账本的运行。
- 网关不重试。客户端本地拒绝也可能出现在 usage.json，run.calls 含落盘拒绝，forwarded 仅计有 ticket 的请求。R1 达 14 次后的四次客户端请求均为本地 429，未转发。R2 改本地 403。熔断后的无票拒绝还可能只见 trace.errors。正常退出与研究交付分别看 status、delivered、grade。
- 现场确认所有授权撤销、无在途请求后，scripts.p03_account 仅对审阅过的断连和连接拒绝按最高值结清，写 charge-票号.json，前后请求数、费用及 Token 预占不变。无同票重发，未覆盖 401/402/429 或未知故障。首个上游断连为 #73，第二次为 #169，第三批为 #184、185、187、188。连通性探测是匿名 GET，401 只说明端点可达，不能说明下次推理一定成功。
- 验证区组实际按 [14,16)、[16,18)、[18,20) 分批，最后一对中的 #250 连接拒绝，按相同上限结清后停止。没有抽掉失败样本或重试替换。复核缺失窗口可用 `python -m scripts.p03_counterfactual`，只改内存中的单个参数，不回写候选。原生输出保留末尾空格和换行，因子 SHA256 按原始字节核验。
