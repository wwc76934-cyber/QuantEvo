# Delivery Watchdog Skill (P05‑B)
- NEVER pipe `/evaluate.py > /tmp/e.json` then `head -c 300 /tmp/e.json` — that truncates QE_TRUSTED_RECEIPT_JSON and causes `egress_blocked:malformed_receipt_json`. Use `python /evaluate.py ...` directly; the receipt is printed to stdout.
- If you need to inspect a receipt file, use `cat` or `python -m json.tool` — never `head -c` or `tail -c`.
- Monitor wall clock: after ~8 minutes, ensure `factor.py`, `claims.json`, `report.md` are saved. If missing with <4 calls left, prioritize saving deliverables over further exploration.