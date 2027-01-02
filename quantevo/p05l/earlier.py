"""Use the original J packets to measure whether the new progress guard would fire."""
import tempfile
from pathlib import Path
from quantevo.p05j import LAB as J
from quantevo.p05k.history import trace,boundaries
from quantevo.p05i.audit import require
from quantevo.p05i.finalize import publish
from . import OUT,LAB,read,save
from .isolation import probes
from .recovery import observe


def run():
    rows=trace()
    require(rows==read(OUT.parent/'p05k/forensics.json')['trace'],'history drift')
    original=J/'runs/j-drawdown'
    with tempfile.TemporaryDirectory(dir=LAB) as td:
        root=Path(td)
        ws=root/'workspace'
        ws.mkdir()
        s=dict(tools=[])
        for r in rows:
            i=r['call']
            path=f'answers/{i}.json'
            save(root/path,read(original/path))
            code=(original/f"receipts/exp{2 if i==5 else 3}.py").read_text('utf8')
            (ws/'factor.py').write_text(code,encoding='utf8')
            s['calls']=i
            observe(root,s)
            if s.get('draft_stop'):break
    src=lambda i:(original/f'receipts/exp{i}.py').read_text('utf8')
    result=dict(verified_actions=len(rows),last_original=rows[-1]['call'],
        hypothetical_stop=s.get('stop_reason'),after=s['calls'],
        incomplete_window=probes(src(2),src(1)),bad_axis=probes(src(3),src(1)),
        downside_boundaries=boundaries())
    publish(OUT/'earlier.json',result)
    print(result['after'],result['incomplete_window'],result['bad_axis'])


if __name__=='__main__':run()
