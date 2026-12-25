"""Run with the PACKAGED python: dist/QuantEvo/python/python.exe package_smoke.py <tmp_dir>."""
from pathlib import Path
import sys

from fastapi.testclient import TestClient

from apps.server.desktop import build_app

token = "s" * 32
client = TestClient(build_app(Path(sys.argv[1]), token))
headers = {"x-quantevo-token": token}
body = {"formula": "rank(-rolling_mean(turn, 20))", "period": "validate"}
for path in ("/api/q/evaluate", "/api/q/backtest", "/api/q/leakage-check"):
    r = client.post(path, headers=headers, json=body)
    print(path, r.status_code, "" if r.status_code == 200 else r.text[:300])
print("archives", len(client.get("/api/runs", headers=headers).json()["runs"]))
caps = client.get("/api/capabilities", headers=headers).json()
print("docker", caps.get("docker", {}).get("running"))
