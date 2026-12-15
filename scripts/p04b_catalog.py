"""Read-only SiliconFlow preflight. No raw account records or credentials are logged."""
import json
import urllib.request
import urllib.error
from quantevo.secrets import load_llm_secret


def catalog():
    secret=load_llm_secret()
    root=secret['LLM_BASE_URL'].rstrip('/')
    if root!='https://api.siliconflow.cn/v1':
        raise ValueError('Wrong provider')
    for suffix in ['/models','/user/info']:
        req=urllib.request.Request(root+suffix,headers={'Authorization':'Bearer '+secret['LLM_API_KEY']})
        try:
            with urllib.request.urlopen(req,timeout=20) as r:
                obj=json.load(r)
        except urllib.error.HTTPError as e:
            print(suffix,e.code)
            continue
        data=obj.get('data') or {}
        if suffix=='/models':
            print('count',len(data))
            print([x['id'] for x in data if any(k in x['id'].lower() for k in ('glm-5','deepseek-v','kimi-k','qwen3.','glm-4.7'))])
        else:
            print('balance available',data.get('totalBalance') is not None)
            if data.get('totalBalance') is not None:
                print('available covers stage cap',float(data['totalBalance'])>=20)
            print('code',obj.get('code'))


if __name__=='__main__':
    catalog()
