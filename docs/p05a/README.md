# QuantEvo P05-A · 结论与独立验收

**截至 2026-12-16，建议进入独立评审，保留 H0，暂缓 P05-B。** 已在本机跑通模型选择、容器执行、反馈、再次行动、终止和独立程序评分。可冻结合成开发实验，不能宣称模型学会了研究。没有更新权重或使用正式私测资产。

|问题|回答与证据|
|---|---|
|1–3 隔离、金融、锁仓|物理前缀和真实扰动已回归。流动性效应后期减弱，动量组合历史统计可复现，低换手单项更强。479 是 3 只持仓的重复锁定计数。[金融复验](Verified.md)|
|4–5 Harness|可以把计数、剩余预算和统计状态移到控制端，冻结 H_ref 作开发对照。未证实能力增益。ARM_C 仍过不了成本门。[逐场复核](../../experiments/p05a/level2.json)|
|6–7 学什么|工程处理计数、隔离和客观统计。模型优先研究换题后的公式修复与反证后的决策。[机会矩阵](Learning.md)|
|8–10 环境|4 族、8 场真实本地模型、16 场脚本对照。两臂各 0/4，受限菜单只验证反馈闭环和局部能力。[轨迹](../../experiments/p05a/episodes)|
|11–12 训练资格|159 份历史记录均未获正式训练放行。基础设施、缺陷版本和未交付须分开；授权不明全部隔离。[逐行审计](../../experiments/p05a/history.json)|
|13–14 Reward|能否决泄漏及区分诚实负结果，不能证明开放研究价值，仍可能被隐蔽搜索、挑题和模板记忆影响。[对抗与消融](../../experiments/p05a/benchmark.json)|
|15–17 后训练|先验证指令模型与提示，再评估 1.5B 代码模型的修复 SFT、同上下文偏好和可验证在线学习。现机仅 CPU 实跑，GPU 费用为情景估算。[训练可行性](Feasibility.md)|
|18–19 是否启动及移交|不启动。需独立保管人、模型和数据权利、明确训练与资源批准。无需新采集。下文为隔离验收入口。|
|20 下一问题|当动作映射、模板及收益符号都变化时，修复示范能否提高真实纠错率，且在 H0 与 H_ref 都保留？先随机交换菜单与加入无反馈对照，区分读懂证据和位置偏好。|

**费用与边界。** P05-A 模型服务和云算力新增 0 元。继承前期保守估算 54.350677 元，未核供应商最终账单。没有沿用旧授权、联网采集金融数据、向云模型传输研究数据、训练、交易或晋级。结论为开发者复验，组织独立验收待办。

## 本地复现

从仓库根运行。要求项目既有 .lab 环境、固定 Docker 镜像、本地 NovaHarness 以及历史数据权限。模型脚本另用已缓存权重与 CPU 环境。原运行的控制器固定在 89da673，当前分支包含后续完整性修正。使用新的输出目录保存重复采样。金融脚本应在独立复现实例运行，以免覆盖 P05-A 同名派生报告。

~~~powershell
$py = '.\.lab\env\Scripts\python.exe'
$cpu = 'D:\LLM\finfact-lab\.venv\Scripts\python.exe'
& $py -X utf8 -m pytest -q tests --tb=short
& $py -X utf8 -m quantevo.p05a.bindings
& $py -X utf8 -m quantevo.p05a.history
& $py -X utf8 -m quantevo.p05a.rollout $cpu --out .lab/p05a/new-run
& $py -X utf8 -m quantevo.p05a.benchmark
& $cpu -I scripts/p05a_masks.py
~~~

benchmark 和 masks 默认复核随版本发布的 episodes，重复采样另存。开发回归最后一次 64 passed，101.81 秒。每个运行使用新控制密钥和计时，复现目标是观测、动作、统计和裁决，不要求 MAC 和墙钟相同。

已有本地数据环境才执行下列离线重放。依赖相邻 tscs-alpha 项目、.lab/p04d 的既有面板及其清单，不随仓库分发。

~~~powershell
$env:OPENBLAS_NUM_THREADS = '1'
$env:OMP_NUM_THREADS = '1'
$env:MKL_NUM_THREADS = '1'
& $py -X utf8 -m quantevo.p05a.replay
& $py -X utf8 -m quantevo.p05a.portfolio
& $py -X utf8 -m quantevo.p05a.finance
& $py -X utf8 -m quantevo.p05a.precision
& $py -X utf8 -m quantevo.p05a.algebra
~~~

## T21 · 独立保管人操作

[执行入口](../../quantevo/p05a/custody.py)只验证冻结候选的矩阵和前缀，模型版本记录用于溯源，不在隐藏任务上重跑语言模型。已在本机用新建的**合成**目录运行 full 和两次 cut， [汇总](../../experiments/p05a/custody-dev.json) 为 1/1。夹具用人工正确公式，对模型没有正向归因。再次演练需新的空路径。

~~~powershell
& $py -X utf8 -m quantevo.p05a.custody fixture .lab/p05a/fixture-new
~~~

正式执行由独立保管人在与开发、训练、Proposer、Experience Ledger 无共享文件或 Docker 控制权的干净主机完成。只允许已审定镜像，禁外网。使用经复核的代码提交。保管人接收已冻结的 candidate.py 和模型来源文件，核对生成记录、权重哈希与模型版本。数据方另交隐藏输入及答案。现有封存卷的格式与此契约未核对，不可直接假定兼容，不在开发机解封。

1. 在保管人专属目录放 candidate.py（compute(d) 返回日期乘股票矩阵）、model.json（rev 与 weights）、contract.json（metric 为 matrix-v1，fields 是获准列名数组，cuts 是非空内部行号数组）、input.parquet（date、instrument 与获准特征）及 expected.parquet（宽矩阵，日期索引、股票列与排序一致）。不得把答案混入特征。任务、切点和答案只由保管者选择。独立锁定脚本依赖与数据版本。
2. freeze 产生清单与摘要。负责人在运行目录外记录和核准摘要，不能在评分时从可变目录重新取得信任根。下列路径和环境变量由保管人配置。命令不涉及挂载开发者可读的正式卷。

~~~powershell
& $py -X utf8 -m quantevo.p05a.custody freeze $env:QE_CUSTODIAN_CASE
& $py -X utf8 -m quantevo.p05a.custody grade $env:QE_CUSTODIAN_CASE --pin $env:QE_APPROVED_MANIFEST_SHA256
~~~

3. grade 复核绑定，将候选和限定输入放入只读断网 Worker，裁判在外部比较答案和前缀。日志 execution.jsonl 以排他方式创建，记录开始、每个探针、输出摘要、结束及异常类型。保管人保存完整目录及主机私有缓存，禁止发布原始 stdout、答案、逐题结果、日志、耗时与切点。每题仅运行一次，失败交保管者审计。批量汇总 evaluated、passed 后仅按已授权粒度发布，防止反复查询。当前单机测试不能证明组织隔离，尚未进行正式私测或通用 Agent 盲评。

## T22 · 数据移交

复用既有 17 年资产，无阻塞新增项，负责人本轮不需采集。可选缺口为 2009–13 季报、精确逐日成分权重、修订历史、交易状态和公司行为。若未来研究依赖它们，先区分 CFOToOR 与每股经营现金流、分别做公告时点对齐、校验返回码和标的完整性、接入面板并重估工期，再交付续传命令。旧可选脚本本轮未修改或执行。
