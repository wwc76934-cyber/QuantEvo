"""Print a versioned index of local snapshots. No network or implicit checkout."""
from pathlib import Path
import json,subprocess
root=Path(__file__).resolve().parents[1]
folder=root/'research/source_manifest'
licenses={'QuantaAlpha':'MIT 标记¹','AlphaAgent':'研究使用¹','AlphaBench':'MIT 标记¹',
          'autoresearch':'README 称 MIT¹','QuantitativeFinance-Bench':'CC BY-NC 4.0',
          'rqalpha':'自定义双轨','factorminer':'MIT（网页）','AI-Scientist-v2':'自定义，未准入'}
lines=['# P01 版本索引 · 2026-12-14','',
'仓库名链接到上游，提交链接到具体快照。日期按提交自身时区。发布栏记录抽查时 GitHub latest 接口的返回，空白不代表没有标签。变更日期只能说明近期活动，不能推断长期维护。','',
'|仓库|快照|提交日|发布|许可初筛|证据|测试文件²|','|---|---|---|---|---|---|---:|']
for f in sorted(folder.glob('*.json')):
    d=json.loads(f.read_text('utf8'))
    if not isinstance(d,dict) or not d.get('repo'):continue
    r=d['repo'];name=r.split('/')[-1];url=d['url'];p=root/'.lab/src'/name
    sha=d.get('sha') or d.get('metadata_sha')
    tests='—'
    if d.get('sha'):
        def git(*args):return subprocess.check_output(['git','-C',str(p),*args],text=True,encoding='utf8').strip()
        assert git('rev-parse','HEAD')==sha
        assert not git('status','--porcelain','--untracked-files=no'), name
        tests=str(sum(1 for x in git('ls-files').splitlines() if (x.split('/')[-1].startswith('test_') and x.endswith('.py')) or x.endswith(('.test.ts','.spec.ts'))))
    kind='本地源码' if d.get('sha') else '远端元数据' if sha else '公开访问失败'
    ver=f'[{sha[:10]}]({url}/tree/{sha})' if sha else '—'
    lines.append('|'+ '|'.join([f'[{r}]({url})',ver,d.get('commit_date','—')[:10],d.get('release','—'),licenses.get(name) or d.get('license') or '未确认',f'[{kind}]({f.name})',tests])+'|')
lines.extend(['','¹ 根目录未找到完整独立许可文件。标记来自元数据或 README，保留代码外部使用边界。数据、模型、商标与下游依赖需另查。','',
'² 按跟踪文件名统计 test_*.py、*.test.ts 和 *.spec.ts，仅反映部分测试资产，不能当作通过数或覆盖率。','',
'实验运行 pyqlib 0.9.7，对应 [v0.9.7](https://github.com/microsoft/qlib/tree/da920b7f954f48ab1bb64117c976710de198373e)。Vibe 开发分支另与 [v0.1.20](https://github.com/HKUDS/Vibe-Trading/tree/7ee39fc034287a390dc6e5da4b6095f779660f2b) 对照。两个标签通过 git ls-remote 核对。PyPI 安装包与 git 构建物未做逐文件等价证明。',''])
(folder/'README.md').write_text('\n'.join(lines),encoding='utf8')
