"""Export a small public, non-promoting change ledger. No private scores or answers."""
from quantevo.p03 import OUT, read, save, digest

CASES={
    'H2':dict(failure='运行成功但历史错位',
              sources=['rdagent-C-20261214T154933Z-0324#36','smoke-surge-H0-047ce641'],
              edit='agents/p03/H2.py + optional invocation hint',
              mechanism='自愿比较可见前缀和轴，在提交前发现索引污染',
              risk='占用调用时间，无法排除错公式、窗口和选择偏差'),
    'H3':dict(failure='公式解释与假设方向脱节',
              sources=['C-pi-20261214T153630Z-8f58#71','D-pi-20261215T021556Z-ee90#69'],
              edit='agents/p03/H3.md',
              mechanism='先记方向与反例，用两只股票说明符号和结论',
              risk='额外写入可能挤占交付时间，有例子不保证算对'),
    'H23':dict(failure='实现污染和叙述错误可能并存',
               sources=['rdagent-C-20261214T154933Z-0324#36','C-pi-20261214T153630Z-8f58#79'],
               edit='H2 + H3, no extra instruction',
               mechanism='同时提供数值一致性检查和可证伪声明',
               risk='共享调用预算，互相挤占时间')
}


def main():
    comparison=read(OUT/'comparison.json')
    for arm,entry in CASES.items():
        entry.update(change_id=arm,version='R2',freeze_sha256=digest(OUT/'freeze.json'),
            scope='VOL10, 2022–2023 visible. H3 also amount. Fresh DeepSeek-V3.2 / Pi sessions.',
            uncertainty='Three blocks, correlated outages, shared time period. No private test used.',
            rollback='Launch H0 without optional mount or note. Reject on new violations, no gain, cost >125%, or failed replication.')
        results={}
        for key in ['screen','validation']:
            comp=comparison[key]
            if arm not in comp['groups']:
                continue
            group=comp['groups'][arm]
            base=comp['groups']['H0']
            ids=[x['run'] for x in comparison['runs'] if x['arm']==arm and x['task']==('vol' if key=='screen' else 'amount') and x['run'].startswith('r2-')]
            results[key]=dict(runs=ids,positive=dict(completed=group['valid'],tool_checks_passed=group['check_ok'],
                              notes_before_eval=group['early_note']),negative=dict(missed=group['n']-group['valid'],
                              invalid=group['invalid'],no_more_successes=group['valid']<=base['valid']),
                              cost_delta_cny=round(group['means']['cost']-base['means']['cost'],6),
                              token_delta_mean=round(group['means']['tokens']-base['means']['tokens'],2),
                              **comp['paired'][arm])
        eligible=all(results.get(k,{}).get('gate') for k in ['screen','validation'])
        entry.update(evidence=results,decision='review' if eligible else 'retain_H0',
                     reason='both gates required; no automatic promotion')
    save(OUT/'experience.json',list(CASES.values()))


if __name__=='__main__':
    main()
