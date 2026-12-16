"""One-token grammar decoding. This process gets no panel, oracle, signing key or credentials."""
import sys
import os
import json
import time
from pathlib import Path
import hashlib

os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1')
import torch
import transformers

torch.set_num_threads(4)
rev='91d2aff3f957f99e4c74c962f2f408dcc88a18d8'
path=Path.home()/'.cache/huggingface/hub/models--Qwen--Qwen2-0.5B/snapshots'/rev
tokenizer=transformers.AutoTokenizer.from_pretrained(path,local_files_only=True,trust_remote_code=False)
model=transformers.AutoModelForCausalLM.from_pretrained(path,local_files_only=True,trust_remote_code=False,
    use_safetensors=True,torch_dtype=torch.float32).eval()
with (path/'model.safetensors').open('rb') as f:
    print(json.dumps(dict(rev=rev,weights=hashlib.file_digest(f,'sha256').hexdigest(),torch=torch.__version__,
                          cuda=torch.cuda.is_available(),transformers=transformers.__version__)),flush=True)
for line in sys.stdin:
    p=json.loads(line)
    t=time.monotonic()
    x=tokenizer(p['prompt'],return_tensors='pt')
    ids=[tokenizer.encode(s,add_special_tokens=False) for s in p['choices']]
    if not all(len(i)==1 for i in ids):
        raise ValueError('grammar')
    with torch.inference_mode():
        logits=model(**x,logits_to_keep=1).logits[0,-1]
        filtered=logits[[i[0] for i in ids]].log_softmax(0)
        k=int(filtered.argmax())
    token=ids[k][0]
    print(json.dumps(dict(action=tokenizer.decode([token]),token=token,logp=float(filtered[k]),
        raw_logp=float(logits.log_softmax(0)[token]),inputs=x.input_ids.shape[-1],seconds=time.monotonic()-t)),flush=True)
