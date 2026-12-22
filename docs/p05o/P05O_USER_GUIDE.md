# 使用与复算

在仓库根目录、已配置的项目 Python 环境中操作。需要现有的 Pi 与计算镜像、Docker Desktop、受控行情面板和本地密钥管理。GitHub 只提供脱敏资料。缺少原面板时，可以运行纯计算测试，无法独立还原真实行情回测。

## 无付费请求

```powershell
python -m pytest -q tests/test_p05o.py
python -m quantevo.p05o.smoke
python -m quantevo.p05o.integration
python -m quantevo.p05o.offline
python -m quantevo research --study-o --help
```

smoke 在模拟模型回复下检查工具可见性、暂停与重复终止。integration 仅用合成面板和脚本回复。offline 读取 N 的五份历史记录并在合成面板预检。它们都不计为真实自主研究。

## 真实入口

下列调用会使用现有付费账户。须先取得 P05-O 独立费用授权、确认外发范围并配置 QUANTEVO_SECRET_ENV 指向本机已有的凭证文件。不得将密钥直接写入命令或 Git。正式批次和个人探索共用阶段上限，不要在正式对照前运行额外问题。

```powershell
$env:P05O_AUTHORIZED='5.97'
python -m quantevo.p05o.batch
python -m quantevo.p05o.diagnostics
python -m quantevo score --study-o
python -m quantevo.p05o.summary
```

batch 按 [design.json](../../experiments/p05o/design.json) 两路启动，每场经统一入口传入纯自然语言题面。已完成的组跳过，部分中断保留原记录。先核查账本和错误，禁止另起同题抽样。diagnostics 只在全部十二场产生工程记录后可启动。评分前应完成独立盲重建与审查，独立审计在 experiments/p05o/source_audit.json 中按任务绑定提交指纹、结论、理由和经复核的修订。未完成复核的阶段评分不能当成最终成功。

单独研究时使用新编号，例如下列示意命令，不属于正式任务。

```powershell
python -m quantevo research "近期日内价格路径与次周相对收益有关吗？请自行提出并检验竞争解释。" --study-o --harness O --id my-study
python -m quantevo monitor my-study --study-o
python -m quantevo assess my-study --study-o
python -m quantevo ask my-study "主项和反证的分期表现如何？" --study-o
python -m quantevo export my-study .lab/p05o/exports/my-study --study-o
python -m quantevo replay .lab/p05o/exports/my-study --study-o
```

monitor 只查进度，ask 从已提交的签名记录取数。assess 核验单项，export 输出带文件指纹的副本，replay 要求原有面板与隔离环境。若需自由 Python，改用 --harness N，增加 --preflight-plan 即为 B。改变已封存方法必须另给 --id、--supersedes 和至少十字的 --reason。暂停与恢复用 pause 和 resume 加原编号及 --study-o，恢复可能继续计费。所有命令均沿用本地账本，禁止清空账本或对失败任务换号重跑。
