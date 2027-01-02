"""Recompute on each controller admission. Never sign a cached result from a different version."""
import hashlib
import json
import re
from . import ROOT,AGENTS_H0,LAB_ROOT,PANEL
from .slices import sha
from quantevo.p04.proposer import pack_harness_dir


def canonical(obj):
    return json.dumps(obj,sort_keys=True,ensure_ascii=False,allow_nan=False,separators=(',',':')).encode()


def fingerprint(obj):
    return hashlib.sha256(canonical(obj)).hexdigest()


def tree(root,pattern):
    files=sorted(f for f in root.rglob(pattern) if f.is_file() and '__pycache__' not in f.parts)
    if not files or any(f.is_symlink() for f in files):
        raise ValueError('empty or linked asset')
    return fingerprint({f.relative_to(root).as_posix():sha(f) for f in files})


def environment(cfg):
    from quantevo.p03.judge import IMAGE
    for image in [IMAGE,*(cfg[k] for k in ('pi_image','gateway_image','sandbox_image'))]:
        if not re.fullmatch('sha256:[a-f0-9]{64}',image):
            raise ValueError('mutable image')
    parent=pack_harness_dir(AGENTS_H0)[1]
    if parent!=cfg['parent_h0_hash']:
        raise ValueError('parent drift')
    return fingerprint(dict(config=cfg,judge_image=IMAGE,parent=parent,all_parent=tree(AGENTS_H0,'*'),
         tests=tree(ROOT/'tests','*.py'),implementation=tree(ROOT/'quantevo','*.py'),
         nova=tree(LAB_ROOT/'src/NovaHarness/novaharness','*.py'),
         contracts=tree(ROOT/'configs','*.json'),scope='paired-controlled-development-only'))


def contract(cfg):
    if not cfg['tasks']:
        raise ValueError('empty contract')
    return fingerprint(dict(cfg=cfg,visible=sha(LAB_ROOT/'p03/slice/panel.parquet'),long=sha(PANEL)))


if __name__=='__main__':
    from . import OUT,read,save
    cfg=read(ROOT/'configs/p04d.json')
    save(OUT/'bindings.json',dict(environment=environment(cfg),contract=contract(cfg),
        purpose='fingerprints only, no candidate signed or admitted'))
