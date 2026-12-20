"""One bounded synthetic request per confirmed restart, with no trial input or output."""
from . import LAB,read,save,DB
from .pilot import driver
import os,sqlite3

def run():
    last=int(os.environ['P05K_RESTORED_AFTER'])
    uid='availability-'+str(last)
    with sqlite3.connect(DB.resolve().as_uri()+'?mode=ro',uri=True) as db:
        assert db.execute("select max(rowid) from tickets where state='uncertain_http_402'").fetchone()[0]==last
    path=LAB/'readers'/(uid+'.json')
    if not path.exists():
        req=dict(messages=[dict(role='user',content='Reply OK only.')],max_tokens=8)
        ans=driver('availability').complete(run_id=uid,chain_id=uid,attempt_index=1,sanitized_request=req)
        save(path,dict(request=req,answer=ans))
    ans=read(path)['answer']
    print(uid,ans.get('fault'),ans['settlement']['state'],ans['settlement']['charged_micro'],
          ans.get('content','').strip()=='OK')

if __name__=='__main__':run()
