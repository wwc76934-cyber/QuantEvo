"""Run with the actual pinned Docker image. A missing Docker engine must fail this suite."""
import pytest
from quantevo.p03.controls import sample
from quantevo.p04 import diagnostics as d, judge as j
from quantevo.p04.attribution import build_quant_diagnosis_session

CODE=b"""import os, pathlib
def compute(data):
    assert not any(os.path.exists(p) for p in ['/var/run/docker.sock','/sealed','/ledger','/vault','/grader','/experiments'])
    assert not os.listdir('/workspace') and not os.path.ismount('/workspace')
    assert not {'QE_RUN_KEY','LLM_API_KEY','QUANTEVO_SECRET_ENV'} & set(os.environ)
    assert os.getuid()!=0
    assert set(os.listdir('/sys/class/net'))=={'lo'}
    assert os.statvfs('/').f_flag & os.ST_RDONLY
    assert set(data)=={'volume','hfq_close','hfq_open','amount','tradable','in_csi500'}
    v=data['volume']
    return v/v.rolling(20).mean()
"""


def test_fail_closed(monkeypatch):
    assert not hasattr(j,'_local_test_worker')
    with pytest.raises(PermissionError):
        d.check_prefix_leakage(CODE,sample(),use_docker=False)
    with pytest.raises(PermissionError):
        j.audit_factor_p04(CODE,sample(),'surge',[72],use_docker_worker=False)
    def unavailable(*a,**kw):
        raise OSError('no worker')
    monkeypatch.setattr(j.subprocess,'Popen',unavailable)
    with pytest.raises(OSError):
        d.check_prefix_leakage(CODE,sample())


def test_isolated_diagnostics_and_patch(tmp_path):
    p=sample()
    fp=tmp_path/'factor.py'
    fp.write_bytes(CODE)
    session=build_quant_diagnosis_session(runs_map={},factor_files={'F':fp},harness_source='',panel=p)
    assert 'error' in session._call('quant_prefix_check',{'use_docker':False})
    assert session._call('quant_prefix_check',{'cut_idx':70})['prefix_stable']
    result=d.check_single_point_patch(CODE,p,'rolling(20)','rolling(12)','surge')
    assert result['orig_matches_oracle'] and not result['patched_matches_oracle']
    with pytest.raises(ValueError):
        j.worker_p04(CODE.replace(b'return v/',b'os.write(1,b"fake"); return v/'),p)
