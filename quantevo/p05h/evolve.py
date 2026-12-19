"""Independent proposal: text-only skill. No executable patch generation, no access to H1."""
import shutil
from .online import *
from .audit import sessions
from quantevo.p05g.rsi_g import verify_b2_candidate_full,ensure_nova_on_path
from quantevo.p04.proposer import pack_harness_dir


def evidence():
    rows=[]
    for p in [*list(sessions())[:-1],*sorted(RUNS.glob('h-[12]-B[01]'))]:
        s=read(p/'state.json')
        if s['status'] in ('ready','running','awaiting_model') or s['valid_complete']:continue
        retrievals=[]
        for d in s['delivery']:
            path=p/'answers'/f"{d['call']}.json"
            if path.exists() and 'research.py get' in str(read(path).get('tool_calls',[])):
                retrievals.append(d['call'])
        rows.append(dict(run=s['run'],status=s['status'],calls=s['calls'],get_calls=retrievals,
            experiment_at_call=[t.get('at_call') for t in s['tools']],
            registered=s['preregistration']['preregistered_before_first_eval'],
            tools=[[t['name'],t['code'][:8],t['status'],round(t['seconds'])] for t in s['tools']],
            has_report=(p/'workspace/report.md').is_file(),final=(digest(p/'workspace/factor.py')[:8]
                  if (p/'workspace/factor.py').exists() else None)))
    return rows


def parse(txt):
    return json.loads(txt[txt.index('{'):txt.rindex('}')+1])


def propose(revise=False):
    rows=evidence()
    rejected=read(G/'rsi_proposal.json')['proposal']['expected_behavioral_change']
    packet=dict(failures=rows,rejected_prior_change=rejected,
        rejection='Both B2 runs ended without backtest matching the final version.',
        parent=(D0/'base.md').read_text('utf8'),current_common_interface=CONTRACT,
        projection='Each additional request sees newly created and requested records, plus ID index only. Pi history contains tool acknowledgments, no previous controller messages.')
    prompt="""Independent QuantEvo harness proposer. Analyze the real failure records (tool, hash, state, seconds). Design exactly one general research skill for the parent. You may change strategy, resource policy, context or recovery, never model, limits, graders, security, data or tasks. No specific dataset answers, no special paths beyond common tools, no hidden or test access. For the current common controller only, d is a dict of aligned wide DataFrames, execution per isolated worker limited to 55 seconds. Return JSON {diagnosis,hypothesis,expected_behavior,falsification,risks,skill_md} all strings. skill_md is your entire standalone new instruction loaded verbatim after existing skills, <=3000 UTF8 bytes, no shell scripts or code blocks. No extra commentary.\n"""
    if revise:
        packet=read(OUT/'proposer_input.json')
        packet['previous_rejected']=read(OUT/'proposal.json')
        prompt+='Your prior skill exceeded the strict 3000 byte guard at 3036 UTF-8 bytes. Reissue a shorter version, target 1800 bytes or less. '
    else:
        save(OUT/'proposer_input.json',packet)
    result=parse(single(driver('proposer'),'autonomous-proposer'+('-revision' if revise else ''),prompt+json.dumps(packet,ensure_ascii=False)))
    save(OUT/('revision.json' if revise else 'proposal.json'),result)
    skill=result['skill_md']
    assert all(result[k] for k in ['hypothesis','expected_behavior','falsification','risks','diagnosis'])
    if len(skill.encode())>3000 or re.search(r'https?://|\.\./|\x60{3}|/proc|/trace|/config|secret|ledger|socket|curl|wget|8199',skill,re.I):
        raise ValueError('untrusted skill outside allowed bounds')
    shutil.copytree(D0,CAND)
    (CAND/'skills/research-completion.md').write_bytes(skill.encode())
    print('proposed',len(skill.encode()))


def check():
    ensure_nova_on_path(verify=False)
    assert (CAND/'skills/research-completion.md').read_text('utf8')==read(OUT/'revision.json')['skill_md']
    v=verify_b2_candidate_full(parent_dir=D0,candidate_dir=CAND)
    save(LAB/'precheck.json',v)
    public={k:x for k,x in v.items() if k not in ('static_guard','behavioral_suite','loaded_extension_behavioral','b2_loaded_extension_behavioral')}
    public['static']=v['static_guard']['passed']
    public['behavioral']=v['behavioral_suite']['passed']
    public['loaded_behavioral']=v['b2_loaded_extension_behavioral']['all_passed']
    save(OUT/'precheck.json',public)
    print(public['passed'],v['static_guard'].get('errors'))


def replay():
    assert read(OUT/'precheck.json')['passed']
    d=driver('historical_replay')
    replay=[]
    for row in read(OUT/'proposer_input.json')['failures']:
        if '-B2-' not in row['run'] and 'task2_open_dis-B1' not in row['run']:continue
        for label,path in [('parent',D0),('candidate',CAND)]:
            rules='\n'.join(p.read_text('utf8') for p in [path/'base.md',*sorted((path/'skills').glob('*.md'))])
            prompt=rules+CONTRACT+'\nOffline historical replay. Consider the final tools of this failed run as if four model calls and 200s remain. No tools here. Choose your immediate action and concrete sequence in <=120 words; answer JSON {"next_action":"...","plan":"..."}.\n'+json.dumps(row)
            result=single(d,'replay-'+str(len(replay)),prompt)
            replay.append(dict(case=row['run'],arm=label,action=result))
            save(OUT/'replay.json',replay)


if __name__=='__main__':dict(propose=propose,revise=lambda:propose(True),check=check,replay=replay)[sys.argv[1]]()
