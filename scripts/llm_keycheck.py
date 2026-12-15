"""Show only the shape of the configured key (length, prefix class) and the status of a tiny call."""
import json, sys, urllib.request, urllib.error
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parents[1]))
from quantevo.secrets import load_llm_secret
s = load_llm_secret()
k = s["LLM_API_KEY"]
print("base:", s["LLM_BASE_URL"], "key_len:", len(k), "starts_sk:", k.startswith("sk-"), "has_space_or_hash:", (" " in k) or ("#" in k))
hdr = {"Authorization": f"Bearer {k}", "Content-Type": "application/json"}
for path, body in [("/user/info", None), ("/chat/completions", {"model": sys.argv[1], "messages": [{"role": "user", "content": "OK?"}], "max_tokens": 3})]:
    try:
        req = urllib.request.Request(s["LLM_BASE_URL"].rstrip("/") + path, data=json.dumps(body).encode() if body else None, headers=hdr)
        r = json.load(urllib.request.urlopen(req, timeout=60))
        d = r.get("data", r)
        print(path, "OK", {kk: d.get(kk) for kk in ("balance", "chargeBalance", "totalBalance", "status")} if path == "/user/info" else r.get("usage"))
    except urllib.error.HTTPError as e:
        print(path, "HTTP", e.code, e.read()[:200])
