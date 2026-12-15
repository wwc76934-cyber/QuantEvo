"""One-shot synthetic acceptance assets. Host gets no generated task, seed, key or score."""
import sys


def generate():
    import os
    import secrets
    import numpy as np
    from pathlib import Path
    os.umask(0o077)
    rng=np.random.default_rng(secrets.randbits(256))
    folder=Path('/vault/test')
    folder.mkdir(mode=0o700,exist_ok=False)
    # Distinct economies with independent sign, missing histories, late listings and nulls.
    # Stored in the vault only. Inspect by a separate custodian after candidate lock.
    for _ in range(12):
        n,m=rng.integers(240,420),rng.integers(55,95)
        day=np.arange(n)[:,None]
        observed=(day>=rng.integers(0,80,size=m)) & (rng.random((n,m))>.01)
        close=np.where(observed,100*np.exp(rng.normal(0,.015,(n,m)).cumsum(axis=0)),np.nan)
        length=int(rng.integers(6,19))
        returns=np.diff(np.log(close),axis=0)
        oracle=np.full_like(close,np.nan)
        for i in range(length,n):
            oracle[i]=returns[i-length:i].std(axis=0)*np.sqrt(252)
        sign=rng.choice([-1,0,1])
        target=sign*oracle+rng.normal(0,.12,(n,m))
        name=folder/(secrets.token_hex(16)+'.npz')
        np.savez(name,close=close,window=length,target=target,oracle=oracle,sign=sign)
        with np.load(name,allow_pickle=False) as saved:
            assert np.isfinite(saved['oracle']).sum()>1000 and saved['target'].shape==close.shape
    assert len(list(folder.glob('*.npz')))==12


def provision():
    from quantevo.p03.judge import IMAGE
    from pathlib import Path
    import subprocess
    name='qe-p03-private-synthetic'
    if name not in subprocess.check_output(['docker','volume','ls','-q'],text=True).splitlines():
        subprocess.run(['docker','volume','create',name],check=True,stdout=subprocess.DEVNULL)
    subprocess.run(['docker','run','--rm','--network','none','--log-driver','none','--read-only',
                    '--user','0','--cap-drop','ALL','--security-opt','no-new-privileges','--memory','512m',
                    '-v',f'{name}:/vault','-v',f'{Path(__file__).resolve()}:/make.py:ro',
                    IMAGE,'python','-IB','/make.py','generate'],check=True,stdout=subprocess.DEVNULL,
                   stderr=subprocess.DEVNULL,timeout=120)
    print('Synthetic private volume initialized, no test consumed.')


if __name__=='__main__':
    generate() if sys.argv[1:]==['generate'] else provision()
