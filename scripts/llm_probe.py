"""List models matching a pattern and send one tiny request. Never prints the key."""
import json, sys, time, urllib.request
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parents[1]))
from quantevo.secrets import load_llm_secret

s = load_llm_secret()
base = s["LLM_BASE_URL"].rstrip("/")
hdr = {"Authorization": f"Bearer {s['LLM_API_KEY']}", "Content-Type": "application/json"}
pat = sys.argv[1] if len(sys.argv) > 1 else "deepseek"
req = urllib.request.Request(base + "/models?type=text&sub_type=chat", headers=hdr)
ids = [m["id"] for m in json.load(urllib.request.urlopen(req, timeout=30))["data"]]
print("base host:", base.split("/")[2], "n_models:", len(ids))
print([i for i in ids if pat.lower() in i.lower()])
req = urllib.request.Request(base + "/models?type=embedding", headers=hdr)
print("embed:", [m["id"] for m in json.load(urllib.request.urlopen(req, timeout=30))["data"]][:10])
if len(sys.argv) > 2:
    body = {"model": sys.argv[2], "messages": [{"role": "user", "content": "Reply with the single word OK."}], "max_tokens": 5}
    t = time.time()
    r = json.load(urllib.request.urlopen(urllib.request.Request(base + "/chat/completions", data=json.dumps(body).encode(), headers=hdr), timeout=60))
    print("reply:", r["choices"][0]["message"].get("content"), "usage:", r.get("usage"), "sec:", round(time.time() - t, 2))
