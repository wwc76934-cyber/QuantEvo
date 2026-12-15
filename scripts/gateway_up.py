"""Start the budget gateway container. The key goes from the secret file into this
process's environment and into the container by name only (never on a command line)."""
import os
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from quantevo.secrets import load_llm_secret  # noqa: E402

NAME, NET, IMAGE, PORT = "qe-gateway", "qe-internal", "python:3.12-slim", 18080
LEDGER = ROOT / ".lab" / "ledger"


def sh(*a, check=True, **k):
    return subprocess.run(list(a), check=check, capture_output=True, text=True, **k)


def main():
    env = dict(os.environ, **load_llm_secret())
    if NET not in sh("docker", "network", "ls", "--format", "{{.Name}}").stdout.split():
        sh("docker", "network", "create", "--internal", NET)
    sh("docker", "rm", "-f", NAME, check=False)
    LEDGER.mkdir(parents=True, exist_ok=True)
    sh("docker", "run", "-d", "--name", NAME, "--restart", "unless-stopped",
       "-e", "LLM_API_KEY", "-e", "LLM_BASE_URL",
       "-e", "QE_GATEWAY_CONFIG=/config/gateway.json", "-e", "QE_LEDGER_DIR=/ledger",
       "-v", f"{ROOT / 'quantevo' / 'gateway'}:/app:ro",
       "-v", f"{ROOT / 'configs' / 'gateway.json'}:/config/gateway.json:ro",
       "-v", f"{LEDGER}:/ledger",
       "-p", f"127.0.0.1:{PORT}:8080", "--memory", "256m", "--cpus", "1",
       IMAGE, "python", "/app/server.py", env=env)
    sh("docker", "network", "connect", NET, NAME)
    for _ in range(30):
        try:
            print(urllib.request.urlopen(f"http://127.0.0.1:{PORT}/health", timeout=2).read().decode())
            return
        except Exception:
            time.sleep(1)
    print(sh("docker", "logs", NAME, check=False).stderr[-2000:])
    raise SystemExit("gateway did not come up")


if __name__ == "__main__":
    main()
