# P01 取证补记

以下为取证日志的摘要，日期为 2026-12-14，未保存账户或请求头。

- 公共仓库浅克隆后以 git log 核对 HEAD，独立 JSON 保存完整 SHA 和提交时区。部分 GitHub 访问发生 reset、超时或 API 429，改从公开仓库页面的 currentOid 获取 5 个缺失快照号。这些条目的 metadata_sha 只表明页面当时指向该版本。研究结论未将它们提升为源码已审或部署成功。
- git ls-remote 核对 Vibe-Trading v0.1.20 为 7ee39fc034287a390dc6e5da4b6095f779660f2b，Qlib v0.9.7 为 da920b7f954f48ab1bb64117c976710de198373e。Vibe 标签 fetch 失败，最初猜测的 research_autopilot_tool.py 路径 404。随后按提交获取官方压缩包，在压缩包内逐个检查 agent/src 下的 Python 文件，实际注册位于 autopilot_tool.py 第 58 行。见[结果与包哈希](vibe-release-probe.json)。保留原始失败探测，避免将路径 404 混同功能下线。
- [公开服务探测](probes-http.json) 只检查数据卡、发布页及少量代码。BaoStock 首页在本机 Python 请求失败，curl 复核 https://baostock.com/ 与 https://www.baostock.com/ 均为退出码 35，HTTP 000，Schannel CRYPT_E_REVOCATION_OFFLINE。未绕过证书验证。网页检索可读页面不能证明本机行情 API 可用。
- pip 的全 wheel 尝试因 gym 缺少可用 wheel 失败，指定 pyqlib 0.9.8 时索引无可用版本。最终 uv 构建 gym 0.26.2，初始锁 191 个包，追加两批各 5 个依赖，最终虚拟环境 uv pip check 为 201 包兼容。另在独立导入路径按 QuantaAlpha 依赖单装 rdagent 0.8.0，未宣称安装了其全部依赖。主机取证和辅助下载使用 Python 3.12.0、requests 2.34.2。首次安装中 uv 报准备 190 个包，该计数与环境中完整的锁文件行数含义不同。
- 所有 git 工作目录仅在本机 .lab/src。打包未包含第三方代码、原始行情、模型配置凭据或用户原项目。报告中的个股代码、哈希及聚合结果用于本地复核，发布或训练前须重新审查数据使用范围。

可复查的部署记录为环境锁、来源、正式实验日志和上述故障摘要。网络请求完整报文、安装过程逐行输出和未计时的临时预检不在交付包内。
