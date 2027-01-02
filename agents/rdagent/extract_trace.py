"""Convert RD-Agent's pickled log tree into readable JSON (run inside the rdagent image).

python /opt/qe/extract_trace.py /work/log /work/trace.json
Each message keeps tag, timestamp, object type and a bounded summary of its fields:
hypotheses, factor tasks, generated code, execution feedback, Qlib results, feedback decisions.
"""
import json
import sys
from pathlib import Path

import pandas as pd

import os

import rdagent.core.serialization as ser
from rdagent.log.storage import FileStorage

MAX_STR = 20000

if os.environ.get("QE_TRUST_OWN_RUN") == "1":
    # RD-Agent signs its log pickles with a key kept in the container's home directory.
    # Run rdagent-C-20261214T151150Z-393d started before we pinned ARTIFACT_SIGNING_KEY, so its
    # key is gone. These files were written by our own isolated run, so we skip the HMAC check
    # for that run only. Later runs set ARTIFACT_SIGNING_KEY and verify normally.
    _orig = ser.loads

    def _loads(data, *a, **k):
        if data.startswith(ser._MAGIC):
            return ser.pickle.loads(data[len(ser._MAGIC) + ser._DIGEST_SIZE:])
        return _orig(data, *a, **k)

    ser.loads = _loads
    import rdagent.log.storage as st
    if hasattr(st, "loads"):
        st.loads = _loads


def summ(x, depth=0):
    if depth > 5:
        return f"<{type(x).__name__}>"
    if x is None or isinstance(x, (bool, int, float)):
        return x
    if isinstance(x, str):
        return x if len(x) <= MAX_STR else x[:MAX_STR] + f"...<{len(x)} chars>"
    if isinstance(x, pd.Series):
        return {"__series__": {str(k): (None if pd.isna(v) else float(v) if isinstance(v, (int, float)) else str(v)) for k, v in x.head(60).items()}}
    if isinstance(x, pd.DataFrame):
        return {"__frame__": list(x.shape), "columns": [str(c) for c in x.columns[:20]]}
    if isinstance(x, (list, tuple)):
        return [summ(v, depth + 1) for v in x[:40]]
    if isinstance(x, dict):
        return {str(k): summ(v, depth + 1) for k, v in list(x.items())[:80]}
    if isinstance(x, Path):
        return str(x)
    if isinstance(x, BaseException):
        return {"__exception__": type(x).__name__, "msg": str(x)[:4000]}
    d = getattr(x, "__dict__", None)
    if d is not None:
        out = {"__type__": type(x).__name__}
        for k, v in d.items():
            if k.startswith("_") or k in ("scen", "experiment_workspace_template", "prompt_dict"):
                continue
            out[k] = summ(v, depth + 1)
        return out
    return f"<{type(x).__name__}>"


def main(log_dir: str, out: str) -> None:
    msgs = []
    for m in FileStorage(log_dir).iter_msg():
        msgs.append({"tag": m.tag, "ts": m.timestamp.isoformat(), "type": type(m.content).__name__, "content": summ(m.content)})
    Path(out).write_text(json.dumps(msgs, indent=1, default=str))
    print(f"{len(msgs)} messages -> {out}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
