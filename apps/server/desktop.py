"""QuantEvo Desktop research service.

Extends the UI-02 app (archives, personal research jobs, attachments) with:
deterministic quant tools, an experiment store, a budget-enforcing model gateway,
Windows Credential Manager storage and a per-launch access token.
"""
from __future__ import annotations

import argparse
from contextlib import closing
import csv
import ctypes
from ctypes import wintypes
from datetime import datetime, timezone
import hashlib
import hmac
import html
import io
import json
import os
from pathlib import Path
import secrets
import sqlite3
import threading
from typing import Any

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse, PlainTextResponse, Response, StreamingResponse
from pydantic import BaseModel, Field

from . import quant_engine as engine
from .main import create_app

CRED_TARGET = "QuantEvo/model-api-key"
DEFAULT_SETTINGS = {
    "base_url": "https://api.siliconflow.cn/v1",
    "model": "deepseek-ai/DeepSeek-V4.1-Flash",
    "price_input": 2.0,
    "price_output": 8.0,
    "max_output_tokens": 4096,
    "context_window": 131072,
    "temperature": 0.3,
    "daily_cap_cny": 2.0,
    "session_cap_cny": 1.0,
    "parallel": 1,
    "data_dir": "",
}
REASONING_RESERVE = 8192


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# ---------- Windows Credential Manager ----------

class _CREDENTIAL(ctypes.Structure):
    _fields_ = [("Flags", wintypes.DWORD), ("Type", wintypes.DWORD), ("TargetName", wintypes.LPWSTR),
                ("Comment", wintypes.LPWSTR), ("LastWritten", wintypes.FILETIME),
                ("CredentialBlobSize", wintypes.DWORD), ("CredentialBlob", ctypes.POINTER(ctypes.c_char)),
                ("Persist", wintypes.DWORD), ("AttributeCount", wintypes.DWORD), ("Attributes", ctypes.c_void_p),
                ("TargetAlias", wintypes.LPWSTR), ("UserName", wintypes.LPWSTR)]


class CredentialStore:
    def __init__(self, target: str = CRED_TARGET):
        self.target = target

    def _api(self):
        return ctypes.WinDLL("advapi32", use_last_error=True)

    def set(self, secret: str) -> None:
        blob = secret.encode("utf-8")
        cred = _CREDENTIAL(Type=1, TargetName=self.target, CredentialBlobSize=len(blob),
                           CredentialBlob=ctypes.cast(ctypes.create_string_buffer(blob, len(blob)),
                                                      ctypes.POINTER(ctypes.c_char)),
                           Persist=2, UserName="QuantEvo")
        if not self._api().CredWriteW(ctypes.byref(cred), 0):
            raise OSError("无法写入 Windows 凭据管理器")

    def get(self) -> str:
        api = self._api()
        ptr = ctypes.POINTER(_CREDENTIAL)()
        if not api.CredReadW(self.target, 1, 0, ctypes.byref(ptr)):
            return ""
        try:
            return ctypes.string_at(ptr.contents.CredentialBlob, ptr.contents.CredentialBlobSize).decode("utf-8")
        finally:
            api.CredFree(ptr)

    def delete(self) -> None:
        self._api().CredDeleteW(self.target, 1, 0)


# ---------- Storage ----------

class Desk:
    def __init__(self, ddir: Path):
        self.dir = ddir
        self.db = ddir / "desktop.sqlite3"
        self.settings_path = ddir / "settings.json"
        self.ledger_lock = threading.Lock()
        self.compute_lock = threading.Lock()
        self.inflight: set[str] = set()
        with closing(self.connect()) as db, db:
            db.executescript("""
            CREATE TABLE IF NOT EXISTS experiments(id TEXT PRIMARY KEY, created TEXT, session_id TEXT, parent_id TEXT,
              kind TEXT, title TEXT, hypothesis TEXT, formula TEXT, period TEXT, cache_key TEXT, result TEXT,
              favorite INTEGER DEFAULT 0);
            CREATE TABLE IF NOT EXISTS reports(id TEXT PRIMARY KEY, created TEXT, session_id TEXT, title TEXT,
              markdown TEXT, experiment_ids TEXT);
            CREATE TABLE IF NOT EXISTS calls(id TEXT PRIMARY KEY, created TEXT, day TEXT, chain TEXT, model TEXT,
              reserved_micro INTEGER, charged_micro INTEGER, input_tokens INTEGER, output_tokens INTEGER, state TEXT);
            """)
            # A crash can leave a reservation open. The request may have been billed, so keep it as spent.
            db.execute("UPDATE calls SET charged_micro=reserved_micro, state='unknown' WHERE state='reserved'")

    def connect(self) -> sqlite3.Connection:
        db = sqlite3.connect(self.db, timeout=20)
        db.row_factory = sqlite3.Row
        return db

    def settings(self) -> dict[str, Any]:
        try:
            saved = json.loads(self.settings_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            saved = {}
        return {**DEFAULT_SETTINGS, **saved}

    def save_settings(self, patch: dict[str, Any]) -> dict[str, Any]:
        merged = {**self.settings(), **{k: v for k, v in patch.items() if k in DEFAULT_SETTINGS and v is not None}}
        self.settings_path.write_text(json.dumps(merged, ensure_ascii=False, indent=2), encoding="utf-8")
        if merged["data_dir"]:
            os.environ["QUANTEVO_DATA_DIR"] = merged["data_dir"]
        return merged

    def experiment(self, eid: str) -> dict[str, Any]:
        with closing(self.connect()) as db:
            row = db.execute("SELECT * FROM experiments WHERE id=?", (eid,)).fetchone()
        if not row:
            raise HTTPException(404, f"找不到实验 {eid}")
        item = dict(row)
        item["result"] = json.loads(item["result"])
        item.pop("cache_key")
        return item

    def add_experiment(self, kind: str, result: dict, *, session_id: str, parent_id: str, title: str,
                       hypothesis: str, cache_key: str) -> dict:
        eid = f"{'f' if kind == 'evaluation' else 'b'}-{secrets.token_hex(4)}"
        with closing(self.connect()) as db, db:
            db.execute("INSERT INTO experiments VALUES(?,?,?,?,?,?,?,?,?,?,?,0)",
                       (eid, now(), session_id, parent_id, kind, title or result["formula"][:40], hypothesis,
                        result["formula"], result["period"], cache_key, json.dumps(result, ensure_ascii=False)))
        return self.experiment(eid)

    def cached(self, cache_key: str) -> dict | None:
        with closing(self.connect()) as db:
            row = db.execute("SELECT result FROM experiments WHERE cache_key=? ORDER BY created DESC", (cache_key,)).fetchone()
        return json.loads(row["result"]) if row else None

    def list_experiments(self, session_id: str = "", query: str = "", favorite: bool = False) -> list[dict]:
        sql, args = "SELECT * FROM experiments WHERE 1=1", []
        if session_id:
            sql += " AND session_id=?"
            args.append(session_id)
        if query:
            sql += " AND (title LIKE ? OR formula LIKE ? OR hypothesis LIKE ?)"
            args += [f"%{query}%"] * 3
        if favorite:
            sql += " AND favorite=1"
        with closing(self.connect()) as db:
            rows = db.execute(sql + " ORDER BY created DESC LIMIT 500", args).fetchall()
        out = []
        for row in rows:
            r = json.loads(row["result"])
            summary = r.get("metrics") or r.get("cost_scenarios", {}).get("1x", {})
            out.append({k: row[k] for k in ("id", "created", "session_id", "parent_id", "kind", "title",
                                             "hypothesis", "formula", "period", "favorite")} | {
                "summary": {k: summary.get(k) for k in ("mean_ic", "nw_t10", "full_ic", "full_ctrl_t10",
                                                         "Ann_Excess", "IR", "MaxDD", "Ann_OneWay_Turnover")}})
        return out

    # ----- money -----

    def spent(self, where: str = "", args: tuple = ()) -> int:
        with closing(self.connect()) as db:
            return int(db.execute(f"SELECT COALESCE(SUM(MAX(charged_micro, CASE state WHEN 'reserved' THEN reserved_micro ELSE 0 END)),0) FROM calls {where}", args).fetchone()[0])


class ModelGateway:
    """OpenAI-compatible proxy. Every chat request is reserved before dispatch and settled after."""

    def __init__(self, desk: Desk, budget: Any, creds: CredentialStore):
        self.desk, self.budget, self.creds = desk, budget, creds

    def usage(self) -> dict[str, Any]:
        s = self.desk.settings()
        cfg = self.budget.get_config()
        chat = self.desk.spent() / 1e6
        research = float(self.budget.get_status()["spent_cny"])
        today = self.desk.spent("WHERE day=?", (now()[:10],)) / 1e6
        with closing(self.desk.connect()) as db:
            row = db.execute("SELECT COUNT(*), COALESCE(SUM(input_tokens),0), COALESCE(SUM(output_tokens),0) FROM calls").fetchone()
        return {"enabled": cfg["enabled"], "cap_cny": cfg["cap_cny"], "per_run_default_cny": cfg["per_run_default_cny"],
                "daily_cap_cny": s["daily_cap_cny"], "session_cap_cny": s["session_cap_cny"],
                "spent_cny": round(chat + research, 4), "chat_cny": round(chat, 4), "research_cny": round(research, 4),
                "today_cny": round(today, 4), "remaining_cny": round(max(0.0, cfg["cap_cny"] - chat - research), 4),
                "calls": row[0], "input_tokens": row[1], "output_tokens": row[2], "tools_cny": 0.0}

    def cost(self, inp: int, out: int) -> int:
        s = self.desk.settings()
        return int(round(inp * s["price_input"] + out * s["price_output"]))  # CNY per Mtok == micro-CNY per token

    def reserve(self, body: dict[str, Any]) -> tuple[str, str]:
        s = self.desk.settings()
        if not self.budget.get_config()["enabled"]:
            raise HTTPException(402, "付费模型调用未开启。请到“设置 → 模型与预算”开启个人预算。")
        if not self.creds.get():
            raise HTTPException(402, "还没有配置 API Key。请到“设置 → 模型与预算”填写。")
        if body.get("model") != s["model"]:
            raise HTTPException(400, f"只允许调用设置里的模型 {s['model']}。")
        first_user = next((m.get("content") for m in body.get("messages", []) if m.get("role") == "user"), "")
        chain = hashlib.sha256(json.dumps(first_user, ensure_ascii=False).encode()).hexdigest()[:16]
        # Two characters per token over the whole payload overstates Chinese and English alike.
        estimate_in = len(json.dumps(body, ensure_ascii=False)) // 2 + 500
        reserve = self.cost(estimate_in, int(body.get("max_tokens") or s["max_output_tokens"]) + REASONING_RESERVE)
        call_id = secrets.token_hex(8)
        with self.desk.ledger_lock:
            u = self.usage()
            amount = reserve / 1e6
            if amount > u["remaining_cny"]:
                raise HTTPException(402, f"预算不足：本次最多需 ¥{amount:.3f}，剩余 ¥{u['remaining_cny']:.3f}。")
            if u["today_cny"] + amount > s["daily_cap_cny"]:
                raise HTTPException(402, f"超过每日上限 ¥{s['daily_cap_cny']:.2f}（今天已用 ¥{u['today_cny']:.3f}）。")
            used = self.desk.spent("WHERE chain=?", (chain,)) / 1e6
            if used + amount > s["session_cap_cny"]:
                raise HTTPException(402, f"超过单个研究会话上限 ¥{s['session_cap_cny']:.2f}（已用 ¥{used:.3f}）。")
            with closing(self.desk.connect()) as db, db:
                db.execute("INSERT INTO calls VALUES(?,?,?,?,?,?,0,0,0,'reserved')",
                           (call_id, now(), now()[:10], chain, body["model"], reserve))
        return call_id, chain

    def settle(self, call_id: str, usage: dict | None, *, billed: bool = True) -> None:
        with closing(self.desk.connect()) as db, db:
            if usage and usage.get("prompt_tokens") is not None:
                inp, out = int(usage["prompt_tokens"]), int(usage.get("completion_tokens") or 0)
                db.execute("UPDATE calls SET charged_micro=?, input_tokens=?, output_tokens=?, state='settled' WHERE id=?",
                           (self.cost(inp, out), inp, out, call_id))
            elif billed:
                db.execute("UPDATE calls SET charged_micro=reserved_micro, state='unknown' WHERE id=?", (call_id,))
            else:
                db.execute("UPDATE calls SET charged_micro=0, state='rejected' WHERE id=?", (call_id,))


# ---------- Exports ----------

def markdown_of(item: dict) -> str:
    r = item["result"]
    lines = [f"# {item['title']}", "", f"- 生成时间：{item['created']}", f"- 公式：`{item['formula']}`",
             f"- 区间：{r.get('period_label')}"]
    if item["hypothesis"]:
        lines.append(f"- 假设：{item['hypothesis']}")
    table = r.get("metrics") or r.get("cost_scenarios", {}).get("1x", {})
    lines += ["", "| 指标 | 值 |", "|---|---|"]
    lines += [f"| {k} | {v} |" for k, v in table.items() if not isinstance(v, (dict, list))]
    lines += ["", "## 限制", *[f"- {n}" for n in r.get("notes", [])]]
    return "\n".join(lines) + "\n"


def csv_of(item: dict) -> str:
    r = item["result"]
    buf = io.StringIO()
    w = csv.writer(buf)
    if item["kind"] == "backtest":
        c = r["curve"]
        keys = ["dates", "nav", "bench_nav", "excess_nav", "drawdown"]
        w.writerow(keys)
        w.writerows(zip(*(c[k] for k in keys)))
    else:
        s = r["series"]
        w.writerow(["month", "rank_ic_mean", "cumulative"])
        w.writerows(zip(s["months"], s["ic_monthly"], s["ic_cumulative"]))
    return "\ufeff" + buf.getvalue()


def export_response(title: str, body: str, ext: str, mime: str) -> Response:
    safe = "".join(c for c in title if c.isalnum() or c in "-_")[:40] or "quantevo"
    return Response(body, media_type=f"{mime}; charset=utf-8", headers={
        "Content-Disposition": f"attachment; filename=\"export.{ext}\"; filename*=UTF-8''{__import__('urllib.parse').parse.quote(safe)}.{ext}"})


def html_of(title: str, md: str) -> str:
    return ("<!doctype html><meta charset=utf-8><title>" + html.escape(title) + "</title>"
            "<body style=\"max-width:760px;margin:40px auto;font:15px/1.75 'Segoe UI','Microsoft YaHei',sans-serif;"
            "white-space:pre-wrap;color:#18181b\">" + html.escape(md) + "</body>")


# ---------- API models ----------

class EvalReq(BaseModel):
    formula: str = Field(max_length=800)
    period: str = "explore"
    hypothesis: str = Field("", max_length=2000)
    title: str = Field("", max_length=120)
    session_id: str = Field("", max_length=80)
    parent_id: str = Field("", max_length=40)
    top_k: int = Field(50, ge=20, le=200)


class ReportReq(BaseModel):
    title: str = Field(max_length=160)
    markdown: str = Field(max_length=200_000)
    session_id: str = Field("", max_length=80)
    experiment_ids: list[str] = Field(default_factory=list, max_length=40)


class CompareIdsReq(BaseModel):
    ids: list[str] = Field(min_length=2, max_length=4)


class SettingsReq(BaseModel):
    base_url: str | None = None
    model: str | None = None
    price_input: float | None = Field(None, ge=0, le=1000)
    price_output: float | None = Field(None, ge=0, le=1000)
    max_output_tokens: int | None = Field(None, ge=256, le=32768)
    context_window: int | None = Field(None, ge=8192, le=1_000_000)
    temperature: float | None = Field(None, ge=0, le=1.5)
    daily_cap_cny: float | None = Field(None, ge=0, le=200)
    session_cap_cny: float | None = Field(None, ge=0, le=200)
    parallel: int | None = Field(None, ge=1, le=2)
    data_dir: str | None = None


class KeyReq(BaseModel):
    api_key: str = Field(max_length=400)


def build_app(data_dir: Path, token: str, *, upstream_transport: Any = None, creds: Any = None,
              repo_root: Path | None = None) -> FastAPI:
    data_dir.mkdir(parents=True, exist_ok=True)
    app = create_app(repo_root=repo_root, data_dir=data_dir)
    # The UI-02 static SPA route is a catch-all; drop it so the routes below are reachable.
    app.router.routes = [r for r in app.router.routes if getattr(r, "path", "") != "/{full_path:path}"]
    desk = Desk(data_dir)
    creds = creds or CredentialStore()
    from .personal_runner import PersonalBudgetManager
    budget = PersonalBudgetManager(data_dir / "personal_lab")
    gateway = ModelGateway(desk, budget, creds)
    if desk.settings()["data_dir"]:
        os.environ["QUANTEVO_DATA_DIR"] = desk.settings()["data_dir"]

    @app.middleware("http")
    async def guard(request: Request, call_next):
        host = (request.headers.get("host") or "").split(":")[0]
        if host not in ("127.0.0.1", "localhost", "testserver"):
            return JSONResponse({"detail": "仅限本机访问"}, 403)
        given = request.headers.get("x-quantevo-token") or request.headers.get("authorization", "").removeprefix("Bearer ")
        if request.url.path != "/api/health" and not hmac.compare_digest(given, token):
            return JSONResponse({"detail": "缺少访问令牌"}, 401)
        # Legacy launch paths call the model with a key from the environment; the gateway budget must allow them first.
        if request.method == "POST" and request.url.path == "/api/research" and not gateway.usage()["remaining_cny"]:
            return JSONResponse({"detail": "个人预算未开启或已用完。"}, 403)
        return await call_next(request)

    # ----- data -----
    @app.get("/api/q/datasets")
    def datasets():
        return {"datasets": [engine.dataset_info()]}

    @app.get("/api/q/fields")
    def fields():
        from quantevo.p05q.grammar import OPERATOR_CATALOG
        return {"fields": engine.FIELD_DOC, "operators": OPERATOR_CATALOG,
                "rules": "公式是单个表达式；rank/neutral/cs_zscore 只能放最外层；只能看当日及以前的数据。"}

    # ----- experiments -----
    def run_cached(kind: str, req: EvalReq, compute) -> dict:
        key = hashlib.sha256(json.dumps([kind, req.formula.replace(" ", ""), req.period, req.top_k,
                                         engine.dataset_info().get("fingerprint")]).encode()).hexdigest()
        with desk.compute_lock:
            result = desk.cached(key)
            reused = result is not None
            if result is None:
                try:
                    result = compute()
                except ValueError as exc:
                    raise HTTPException(400, f"公式或参数无效：{exc}") from exc
                except (RuntimeError, OSError, MemoryError) as exc:
                    raise HTTPException(503, f"本地计算失败：{exc}") from exc
            if result.get("status") != "ok":
                raise HTTPException(422, result.get("message", "数据不足"))
            item = desk.add_experiment(kind, result, session_id=req.session_id, parent_id=req.parent_id,
                                       title=req.title, hypothesis=req.hypothesis, cache_key=key)
        item["reused_computation"] = reused
        return item

    @app.post("/api/q/evaluate")
    def evaluate(req: EvalReq):
        return run_cached("evaluation", req, lambda: engine.evaluate(req.formula, req.period)[0])

    @app.post("/api/q/backtest")
    def backtest(req: EvalReq):
        return run_cached("backtest", req, lambda: engine.backtest(req.formula, req.period, req.top_k))

    @app.post("/api/q/leakage-check")
    def leakage(req: EvalReq):
        """Recompute on a truncated panel: a causal formula gives identical past values."""
        try:
            data, _ = engine.Panel.load()
            run, meta = engine.compile_formula(req.formula)
            with desk.compute_lock:
                full = run(data)
                cut = len(full) - 250
                part = run({k: v.iloc[:cut] for k, v in data.items()})
        except ValueError as exc:
            raise HTTPException(400, str(exc)) from exc
        a, b = full.iloc[:cut].to_numpy(), part.to_numpy()
        diff = int((~((a == b) | (abs(a - b) < 1e-9) | ((a != a) & (b != b)))).sum())
        return {"formula": req.formula, "prefix_invariant": diff == 0, "changed_values": diff,
                "fields": meta["fields"], "lookback_days": meta["lookback"],
                "checked": "删掉最后 250 个交易日后重算，过去的因子值应完全不变。",
                "not_covered": ["数据源本身的回填或修订", "反复试验带来的选择偏差", "财务数据公告时点（本公式语法不提供财务字段）"]}

    @app.get("/api/q/experiments")
    def experiments(session_id: str = "", query: str = "", favorite: bool = False):
        return {"experiments": desk.list_experiments(session_id, query, favorite)}

    @app.get("/api/q/experiments/{eid}")
    def experiment(eid: str):
        return desk.experiment(eid)

    @app.post("/api/q/experiments/{eid}/favorite")
    def favorite(eid: str):
        desk.experiment(eid)
        with closing(desk.connect()) as db, db:
            db.execute("UPDATE experiments SET favorite=1-favorite WHERE id=?", (eid,))
        return desk.experiment(eid)

    @app.delete("/api/q/experiments/{eid}")
    def delete_experiment(eid: str):
        with closing(desk.connect()) as db, db:
            db.execute("DELETE FROM experiments WHERE id=?", (eid,))
        return {"deleted": eid}

    @app.post("/api/q/compare")
    def compare(req: CompareIdsReq):
        return {"experiments": [desk.experiment(i) for i in req.ids]}

    @app.get("/api/q/experiments/{eid}/export")
    def export_experiment(eid: str, format: str = "md"):
        item = desk.experiment(eid)
        if format == "json":
            return export_response(item["title"], json.dumps(item, ensure_ascii=False, indent=2), "json", "application/json")
        if format == "csv":
            return export_response(item["title"], csv_of(item), "csv", "text/csv")
        if format == "py":
            from quantevo.p05q.grammar import compile_graph_q, wrap_compiled_pair_as_compute
            source, _ = compile_graph_q(item["formula"], "rank(hfq_close)" if item["formula"] != "rank(hfq_close)" else "rank(hfq_open)")
            return export_response(item["title"], f"# {item['formula']}\n" + wrap_compiled_pair_as_compute(source), "py", "text/x-python")
        md = markdown_of(item)
        if format == "html":
            return export_response(item["title"], html_of(item["title"], md), "html", "text/html")
        return export_response(item["title"], md, "md", "text/markdown")

    # ----- reports -----
    @app.post("/api/q/reports")
    def add_report(req: ReportReq):
        for i in req.experiment_ids:
            desk.experiment(i)
        rid = f"r-{secrets.token_hex(4)}"
        with closing(desk.connect()) as db, db:
            db.execute("INSERT INTO reports VALUES(?,?,?,?,?,?)",
                       (rid, now(), req.session_id, req.title, req.markdown, json.dumps(req.experiment_ids)))
        return {"id": rid, "title": req.title}

    @app.get("/api/q/reports")
    def reports(session_id: str = ""):
        with closing(desk.connect()) as db:
            rows = db.execute("SELECT id, created, session_id, title FROM reports" +
                              (" WHERE session_id=?" if session_id else "") + " ORDER BY created DESC",
                              (session_id,) if session_id else ()).fetchall()
        return {"reports": [dict(r) for r in rows]}

    def one_report(rid: str) -> dict:
        with closing(desk.connect()) as db:
            row = db.execute("SELECT * FROM reports WHERE id=?", (rid,)).fetchone()
        if not row:
            raise HTTPException(404, "找不到报告")
        return dict(row) | {"experiment_ids": json.loads(row["experiment_ids"])}

    @app.get("/api/q/reports/{rid}")
    def report(rid: str):
        return one_report(rid)

    @app.get("/api/q/reports/{rid}/export")
    def export_report(rid: str, format: str = "md"):
        r = one_report(rid)
        if format == "html":
            return export_response(r["title"], html_of(r["title"], r["markdown"]), "html", "text/html")
        return export_response(r["title"], r["markdown"], "md", "text/markdown")

    # ----- settings, key, spend -----
    @app.get("/api/q/settings")
    def get_settings():
        return {"settings": desk.settings(), "has_key": bool(creds.get()), "usage": gateway.usage(),
                "dataset": engine.dataset_info()}

    @app.patch("/api/q/settings")
    def patch_settings(req: SettingsReq):
        if req.base_url and not (req.base_url.startswith("https://") or req.base_url.startswith("http://127.0.0.1")):
            raise HTTPException(400, "API 地址必须是 https。")
        if req.base_url and req.base_url != desk.settings()["base_url"] and creds.get():
            creds.delete()  # never send a stored key to a new host
        desk.save_settings(req.model_dump())
        return get_settings()

    @app.put("/api/q/key")
    def put_key(req: KeyReq):
        creds.set(req.api_key.strip()) if req.api_key.strip() else creds.delete()
        return {"has_key": bool(creds.get())}

    @app.post("/api/q/test-connection")
    async def test_connection():
        """Lists models. This endpoint is free; no completion is generated."""
        import httpx
        key = creds.get()
        if not key:
            raise HTTPException(400, "先填写并保存 API Key。")
        s = desk.settings()
        try:
            async with httpx.AsyncClient(timeout=20, transport=upstream_transport) as client:
                r = await client.get(s["base_url"].rstrip("/") + "/models", headers={"Authorization": f"Bearer {key}"})
        except httpx.HTTPError as exc:
            raise HTTPException(502, f"连不上模型服务：{type(exc).__name__}。请检查网络或代理。") from exc
        if r.status_code in (401, 403):
            raise HTTPException(400, "API Key 无效。")
        if r.status_code != 200:
            raise HTTPException(502, f"模型服务返回 {r.status_code}。")
        ids = [m.get("id") for m in r.json().get("data", [])]
        return {"ok": True, "model_listed": s["model"] in ids, "models": len(ids)}

    # ----- model gateway -----
    @app.post("/v1/chat/completions")
    async def chat(request: Request):
        import httpx
        body = await request.json()
        s = desk.settings()
        body["max_tokens"] = min(int(body.pop("max_completion_tokens", None) or body.get("max_tokens") or s["max_output_tokens"]), s["max_output_tokens"])
        body.pop("store", None)
        body.pop("n", None)
        if "DeepSeek" in s["model"]:
            body["enable_thinking"] = False
        for m in body.get("messages", []):
            if m.get("role") == "developer":
                m["role"] = "system"
        stream = bool(body.get("stream"))
        if stream:
            body["stream_options"] = {"include_usage": True}
        digest = hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()
        if digest in desk.inflight:
            raise HTTPException(409, "相同请求正在进行中，已拦截重复扣费。")
        call_id, _ = gateway.reserve(body)
        desk.inflight.add(digest)
        client = httpx.AsyncClient(timeout=httpx.Timeout(300, connect=20), transport=upstream_transport)

        async def close():
            desk.inflight.discard(digest)
            await client.aclose()

        try:
            upstream = await client.send(client.build_request(
                "POST", s["base_url"].rstrip("/") + "/chat/completions", json=body,
                headers={"Authorization": f"Bearer {creds.get()}"}), stream=True)
        except (httpx.ConnectError, httpx.ConnectTimeout):
            gateway.settle(call_id, None, billed=False)
            await close()
            return JSONResponse({"error": {"message": "网络中断：连不上模型服务，本次未计费。"}}, 503)
        except httpx.HTTPError:
            gateway.settle(call_id, None)
            await close()
            return JSONResponse({"error": {"message": "模型请求超时，已按预占金额记账。"}}, 504)
        if upstream.status_code != 200:
            await upstream.aread()
            gateway.settle(call_id, None, billed=upstream.status_code >= 500)
            status = upstream.status_code
            await close()
            text = {401: "API Key 无效。", 402: "模型账户余额不足。", 429: "请求过于频繁，稍后再试。"}.get(status, f"模型服务返回 {status}。")
            return JSONResponse({"error": {"message": text}}, status)
        if not stream:
            data = json.loads(await upstream.aread())
            gateway.settle(call_id, data.get("usage"))
            await close()
            return JSONResponse(data)

        async def relay():
            usage = None
            try:
                async for line in upstream.aiter_lines():
                    if line.startswith("data:") and '"usage"' in line:
                        try:
                            usage = json.loads(line[5:]).get("usage") or usage
                        except ValueError:
                            pass
                    yield line + "\n"
            finally:
                gateway.settle(call_id, usage)
                await upstream.aclose()
                await close()

        return StreamingResponse(relay(), media_type="text/event-stream")

    return app


def main() -> None:
    import uvicorn
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, required=True)
    parser.add_argument("--data-dir", required=True)
    args = parser.parse_args()
    token = os.environ.pop("QUANTEVO_TOKEN", "")
    if len(token) < 16:
        raise SystemExit("QUANTEVO_TOKEN missing")
    uvicorn.run(build_app(Path(args.data_dir), token), host="127.0.0.1", port=args.port, log_level="warning")


if __name__ == "__main__":
    main()
