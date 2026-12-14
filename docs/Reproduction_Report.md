# 真实复现、失败记录与成本

**验收层级**　Windows 本地完成计算组件、研究记录往返和部分上游测试。没有完整模型驱动的候选 Agent 运行。不能从组件通过率推断自动研究成功率，亦没有进行模型对决、实盘或论文业绩复现。

## 环境和实验口径

- 复用本机 CPython 3.11.16，uv 0.12.17 建立项目专用 `.lab/env`。用源码路径导入确切模块，QuantaAlpha 轨迹单独从 `.lab/qa-pin` 加载 rdagent 0.8.0，RD-Agent 的 bandit 及读取脚本来自仓库 HEAD。不是三个完整应用的联合安装。节点版本 v22.23.2、Git 2.55.0.windows.3。Docker Desktop Linux 管道不可达，未改变系统服务。
- 依赖初次限定全 wheel，gym 无可用轮子；GitHub latest v0.9.8 在本次索引无对应可安装包。允许构建 gym，改用 [PyPI](https://pypi.org/project/pyqlib/) 实际解析的 pyqlib 0.9.7。保留[初始环境](../configs/requirements.lock)、[最终环境](../configs/requirements-final.lock)。NumPy 1.26.4、pandas 2.2.3、SciPy 1.17.1、MLflow 2.22.5。初步文件抽查使用系统 Python 3.12.0、pandas 3.1.1、NumPy 2.5.4、PyArrow 26.0.1，正式结果来自虚拟环境。
- [约束](../configs/protocol.json) 在共同实验前写入。单次 240 秒，累计脚本 1,200 秒，上限六次面板比较。限制 BLAS/OpenMP 并发至 1、Qlib kernels=1，未对操作系统进程树强制 cgroup 配额。[调度脚本](../scripts/audit.py) 不传账户配置，重定向 HOME，超时记录失败。这是受控组件试验，不是运行不可信代码的安全沙箱。
- 真实面板由[只读转换器](../research/experiments/panel.py)生成，见[数据报告](Data_Feasibility.md)。没有调用远端行情或模型服务。人类未在运行中改结果，研究者介入包括指定任务、编写适配、锁定依赖、排错和解释。日志保留运行时间、告警和失败栈，部分绝对路径脱敏。

## 共同任务

[compare.py](../research/experiments/compare.py) 在 t 日收盘后以连续六个有效收盘计算 `C(t)/C(t−5)−1`，比较 `O(t+2)/O(t+1)−1`。每个开发年度删除越界标签，前期历史可用于特征预热。无前向补价，成对有值才排名。日截面至少 5 个，逐日等权报告 Spearman 均值。无信号方向翻转、调参或训练。两段均属已见开发数据，第二段不具备严格盲测含义。

|区间|天数|有效对|日均 Rank IC，SciPy|Qlib|日 IC 标准差，SciPy|
|---|---:|---:|---:|---:|---:|
|2023|240|17,944|−0.008835|−0.008815|0.198777|
|2024|240|14,748|−0.012234|−0.012209|0.254864|

负均值没有提供该方向有效的证据。不作显著性、可交易性或反向因子主张。短窗口、序列相关、删失及已见数据使简单独立样本推断不可靠。**这里测试计算与反馈保真。**

1. 原始 float64 走 pandas 分组前移参照与 SciPy 每日相关。QuantaAlpha DELAY + Vibe `compute_ic_series` 相对参照在 1e−12 容差内一致。Qlib 通过真实文件 provider 执行表达式，标签单独传给外部评测，未作为因子。Qlib 的 `calc_ic` 与 Vibe 在同一 Qlib 输出上也逐日一致。
2. [逐日结果](../research/results/20261214T115644Z-compare/daily.csv) 与 [汇总](../research/results/20261214T115644Z-compare/components.json) 显示，Qlib 对 float64 的信号和标签最大误差约 1.71×10⁻⁷ 与 1.68×10⁻⁷。秩有并列或近邻时差异放大，68 日的 IC 偏差大于 1e−12，最大 0.0019745。[事后精度消融](../research/results/20261214T120129Z-probes/probes.json) 中只降信号精度改变 26 天，只降标签改变 43 天，同时降为 float32 改变 68 天，与 Qlib 不同天数为 0。由此应固定输入精度、舍入及并列秩规则。
3. 前缀检查对 QuantaAlpha 截断矩阵，对 Qlib 缩短查询结束日，均与全窗同期相同。后者底层数据仍完整，不能证明物理隔离。DELAY 负期被拒，DELTA 负期能得到未来差值。此为负向接口测试，未计入收益。Vibe 时序静态检查识别了专门构造的一次 shift，不能据此声称全策略安全。
4. Qlib 单独在 2023-01-04 至 03-31 做 58 日管道诊断。初始资金 100 万，TopkDropout 10/2，下一会话开盘、名义买 5 bp 卖 15 bp、最低 5，only_tradable 开启，涨跌停阈值关闭，000905 收盘收益为基准。实际每天产生非零成本。[逐日诊断](../research/results/20261214T115644Z-compare/diagnostic.csv) 用来测试字段传递。缺完整涨跌停、开盘流动性、历史费率、冲击、T+1 处置及公司行为核验，组合净值和开盘标签端点也不同。不可将诊断当收益评测。
5. 取 `return − bench − cost` 调原生 risk_analysis，显式 N=238。整理为标准 Qlib 工作流键，同时附该季度截至 3 月 29 日的 IC、IR 等，不是完整 qrun 自动训练。原生 [RD 提取结果](../research/results/20261214T115644Z-compare/feedback.json) 丢掉 annualized_return。追加[Recorder 复验](../research/experiments/record.py)，把同一份真实报告和指标写入新实验，运行原版 read_exp_res.py，确认 [CSV](../research/results/20261214T120352Z-record/qlib_res.csv) 保留原值，[解析后](../research/results/20261214T120352Z-record/record.json) arr 仍为 0。输入 −0.27225 仅为短区间按 238 线性缩放的字段样本。
6. [附加探针](../research/experiments/probes.py) 将两段真实指标写入 QuantaAlpha 轨迹再加载，两条记录均恢复且“成功”均为否。NovaHarness 仅实际运行开关分配。QBench 及 Vibe 单测按原始文件运行，含上游自建夹具，未充当真实行情。详见[评测说明](Benchmark_RSI.md)。

## 运行账本

时间为 UTC，详见同名 JSON。脚本外的网络检索、依赖安装、资料预检和写作未计入实验秒数。第一次环境准备日志显示 190 个包准备约 4 分 20 秒。未计电费、带宽、磁盘摊销或本对话服务成本。

|运行 ID（点击原始日志）|秒|结果|
|---|---:|---|
|[115644](../research/traces/20261214T115644Z-compare.log)|37.609|共同任务及回测完成，发现反馈缺陷|
|[115735](../research/traces/20261214T115735Z-compare.log)|28.313|新工作目录重跑，daily、diagnostic 和输入清单逐字节相同|
|[120129](../research/traces/20261214T120129Z-probes.log)|32.297|精度定位、轨迹和开关探针成功，QBench 11/11、Vibe 因子测试 3/3|
|[120352](../research/traces/20261214T120352Z-record.log)|29.594|Qlib→MLflow→RD 读取 9 项指标、58 行一致，后续解析缺陷复现|
|[120422](../research/traces/20261214T120422Z-labtest.log)|18.750|失败。Vibe 即便走 local 输入也在 benchmark 模块导入 yfinance，两项夹具报错|
|[120621](../research/traces/20261214T120621Z-labtest.log)|123.703|补 yfinance 1.8.0 等依赖，未改测试，成本冻结与 walk-forward 原版用例 2/2 通过|
|[121054](../research/traces/20261214T121054Z-coverage.log)|5.672|事后审计 101 份快照，核实提前截断与成分调出关联|

共 **275.938 秒**，按脚本退出码为 6/7，共同任务 2/2。重复同一固定种子的计算不估计随机 Agent 方差。Qlib 有 future 日历回退至当前日历、common_infra 初始化警告，gym 有停维提示。窗口前后有预留日，输出覆盖已核，未证明无限外推安全。第三方模型名、温度与单价均不适用，**0 次调用、0 实验 token、0 元新增服务费**。不代表自动研究费用为零。

## 阻塞与未覆盖

未获明确的外部模型调用预算，没有使用已有账户或密钥。未运行自主提出假设、生成代码、多轮失败修复、模型联合搜索、正式盲测、完整 QF Oracle 或 NovaHarness RSI。缺独立 Linux 执行隔离、冻结评测机和经授权的完整行情。没有上游项目的完整安装成功率、长周期稳定性或模型间比较。克隆及版本核查中的失败留在[版本索引](../research/source_manifest/README.md)，HTTP 元数据成功不当作运行证据。
