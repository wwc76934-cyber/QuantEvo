"""QuantEvo Product UI-01 FastAPI Backend (`apps/server/main.py`).

Loopback-only (`127.0.0.1`) local research workbench server.
Strictly isolated from P05-O research mainline & billing ledgers.
"""
from __future__ import annotations

import asyncio
from datetime import datetime, timezone
import json
from pathlib import Path
import re
from typing import Any
from urllib.parse import unquote

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, PlainTextResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .archives import ArchiveRepository
from .runtime_adapter import PRIMARY_MODEL, RuntimeAdapter
from .store import SessionStore

REPO_ROOT = Path(__file__).resolve().parents[2]
SERVER_DATA = Path(__file__).resolve().parent / "data"
CLIENT_DIST = REPO_ROOT / "apps" / "client" / "dist"


def _utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class CreateSessionReq(BaseModel):
    question: str = Field(..., min_length=1, max_length=4000)
    title: str | None = Field(default=None, max_length=120)
    kind: str = Field(default="draft", pattern="^(draft|archive_view|live)$")
    linked_run_id: str | None = None
    mode: str = Field(default="semi-open", pattern="^(semi-open|controlled|open)$")
    harness: str = Field(default="O", pattern="^(O|N)$")
    model: str = Field(default=PRIMARY_MODEL)
    budget_cny: float = Field(default=1.5, ge=0.1, le=1.5)


class UpdateSessionReq(BaseModel):
    title: str | None = Field(default=None, max_length=120)
    starred: bool | None = None
    archived: bool | None = None
    question: str | None = Field(default=None, max_length=4000)


class AppendMessageReq(BaseModel):
    role: str = Field(default="user", pattern="^(user|assistant|system)$")
    content: str = Field(..., min_length=1, max_length=12000)


class ResearchLaunchReq(BaseModel):
    question: str = Field(..., min_length=6, max_length=4000)
    mode: str = Field(default="semi-open", pattern="^(semi-open|controlled|open)$")
    harness: str = Field(default="O", pattern="^(O|N)$")
    model: str = Field(default=PRIMARY_MODEL)
    budget_cny: float = Field(default=1.5, ge=0.1, le=1.5)
    launch_mode: str = Field(default="draft", pattern="^(draft|live)$")
    session_id: str | None = None
    confirm_budget_awareness: bool = False


class AskReq(BaseModel):
    question: str = Field(..., min_length=1, max_length=1000)


class ExportReq(BaseModel):
    format: str = Field(default="markdown", pattern="^(markdown|json)$")


def create_app(
    *,
    repo_root: Path | None = None,
    data_dir: Path | None = None,
) -> FastAPI:
    root = Path(repo_root) if repo_root else REPO_ROOT
    ddir = Path(data_dir) if data_dir else SERVER_DATA
    ddir.mkdir(parents=True, exist_ok=True)

    store = SessionStore(ddir / "ui01_sessions.sqlite3")
    archives = ArchiveRepository(root)
    runtime = RuntimeAdapter(root, ddir / "personal_lab")

    app = FastAPI(title="QuantEvo Agent Client API", version="0.1.0")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[
            "http://127.0.0.1:5173",
            "http://localhost:5173",
            "http://127.0.0.1:8765",
            "http://localhost:8765",
        ],
        allow_credentials=False,
        allow_methods=["GET", "POST", "PATCH", "DELETE"],
        allow_headers=["Content-Type"],
    )

    @app.get("/api/health")
    def health() -> dict[str, Any]:
        return {
            "status": "ok",
            "service": "quantevo-ui01-server",
            "loopback_only": True,
            "time_utc": _utc(),
        }

    @app.get("/api/capabilities")
    def capabilities() -> dict[str, Any]:
        return runtime.get_capabilities()

    # ---------- Product Sessions (Strictly Isolated from Archive Files) ----------

    @app.get("/api/sessions")
    def list_sessions(
        include_archived: bool = Query(default=False),
        q: str = Query(default=""),
    ) -> dict[str, Any]:
        return {"sessions": store.list_sessions(include_archived=include_archived, query=q)}

    @app.post("/api/sessions")
    def create_session(req: CreateSessionReq) -> dict[str, Any]:
        sess = store.create_session(
            question=req.question,
            title=req.title,
            kind=req.kind,
            linked_run_id=req.linked_run_id,
            mode=req.mode,
            harness=req.harness,
            model=req.model,
            budget_cny=req.budget_cny,
        )
        return {"session": sess}

    @app.get("/api/sessions/{session_id}")
    def get_session(session_id: str) -> dict[str, Any]:
        sess = store.get_session(session_id)
        if not sess:
            raise HTTPException(status_code=404, detail="未找到该研究会话。")
        return {"session": sess}

    @app.patch("/api/sessions/{session_id}")
    def patch_session(session_id: str, req: UpdateSessionReq) -> dict[str, Any]:
        sess = store.update_session(
            session_id,
            title=req.title,
            starred=req.starred,
            archived=req.archived,
            question=req.question,
        )
        if not sess:
            raise HTTPException(status_code=404, detail="未找到该研究会话。")
        return {"session": sess}

    @app.post("/api/sessions/{session_id}/messages")
    def post_session_message(session_id: str, req: AppendMessageReq) -> dict[str, Any]:
        sess = store.append_message(session_id, role=req.role, content=req.content)
        if not sess:
            raise HTTPException(status_code=404, detail="未找到该研究会话。")
        return {"session": sess}

    @app.delete("/api/sessions/{session_id}")
    def delete_session(session_id: str) -> dict[str, Any]:
        ok = store.soft_delete_session(session_id)
        if not ok:
            raise HTTPException(status_code=404, detail="未找到该研究会话。")
        return {
            "deleted": True,
            "session_id": session_id,
            "note": "仅移除了产品会话记录，底层历史研究档案与原始实验证据未受任何影响。",
        }

    # ---------- Real Research Runs & Historical Archives ----------

    @app.get("/api/runs")
    def list_runs(
        stage: str = Query(default=""),
        status: str = Query(default=""),
        q: str = Query(default=""),
    ) -> dict[str, Any]:
        runs = archives.list_runs(stage=stage, status=status, query=q)
        counts: dict[str, int] = {}
        for r in runs:
            code = r["status_info"]["code"]
            counts[code] = counts.get(code, 0) + 1
        return {"total": len(runs), "status_counts": counts, "runs": runs}

    @app.post("/api/research")
    def launch_research(req: ResearchLaunchReq) -> dict[str, Any]:
        try:
            check = runtime.validate_launch_request(
                question=req.question,
                mode=req.mode,
                harness=req.harness,
                model=req.model,
                budget_cny=req.budget_cny,
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

        if req.launch_mode == "draft":
            if req.session_id and store.get_session(req.session_id):
                sess = store.update_session(req.session_id, question=req.question)
            else:
                sess = store.create_session(
                    question=req.question,
                    kind="draft",
                    mode=req.mode,
                    harness=req.harness,
                    model=req.model,
                    budget_cny=req.budget_cny,
                )
            return {
                "launched": False,
                "mode": "draft",
                "session": sess,
                "preflight": check,
                "message": "已保存为本地研究草稿（未产生任何模型费用）。完成环境配置与个人预算授权后即可启动真实研究。",
            }

        # Live paid research request: strictly fail-closed unless ALL readiness & isolation checks pass
        if not req.confirm_budget_awareness:
            raise HTTPException(
                status_code=400,
                detail="启动真实付费研究前需显式确认预算上限与独立审核额外费用提示。",
            )
        if not check["ready"]:
            return JSONResponse(
                status_code=403,
                content={
                    "launched": False,
                    "mode": "live",
                    "preflight": check,
                    "detail": "当前未满足真实付费研究运行条件（默认锁定以保护 P05-O 正式实验与预算）。",
                },
            )

        # Even if personal paid mode were explicitly unlocked by env vars, refuse mixing into P05-O ledger
        raise HTTPException(
            status_code=501,
            detail="独立个人研究运行通道需绑定独立个人账本与隔离工作区；当前版本仅提供只读监控、离线档案、草稿编排与安全预检，严禁写入 P05-O 正式账本。",
        )

    @app.get("/api/runs/{run_id:path}/events")
    async def run_events_sse(run_id: str) -> StreamingResponse:
        rid = unquote(run_id)
        detail = archives.get_run_detail(rid)
        if not detail:
            raise HTTPException(status_code=404, detail=f"未找到研究记录：{rid}")

        async def _stream():
            yield f"event: meta\ndata: {json.dumps({'run_id': rid, 'status': detail['status_info'], 'origin': detail['origin']}, ensure_ascii=False)}\n\n"
            for ev in detail["events"]:
                yield f"event: step\ndata: {json.dumps(ev, ensure_ascii=False)}\n\n"
                await asyncio.sleep(0.01)
            yield f"event: complete\ndata: {json.dumps({'run_id': rid, 'total_events': len(detail['events'])}, ensure_ascii=False)}\n\n"

        return StreamingResponse(_stream(), media_type="text/event-stream")

    @app.get("/api/runs/{run_id:path}/experiments")
    def run_experiments(run_id: str) -> dict[str, Any]:
        rid = unquote(run_id)
        detail = archives.get_run_detail(rid)
        if not detail:
            raise HTTPException(status_code=404, detail=f"未找到研究记录：{rid}")
        return {
            "run_id": rid,
            "roles": detail["roles"],
            "experiments": detail["experiments"],
            "charts": detail["charts"],
        }

    @app.get("/api/runs/{run_id:path}/evidence")
    def run_evidence(run_id: str) -> dict[str, Any]:
        rid = unquote(run_id)
        detail = archives.get_run_detail(rid)
        if not detail:
            raise HTTPException(status_code=404, detail=f"未找到研究记录：{rid}")
        return {
            "run_id": rid,
            "status_info": detail["status_info"],
            "validity_separation": detail["validity_separation"],
            "evidence": detail["evidence"],
        }

    @app.get("/api/runs/{run_id:path}/report")
    def run_report(run_id: str) -> dict[str, Any]:
        rid = unquote(run_id)
        detail = archives.get_run_detail(rid)
        if not detail:
            raise HTTPException(status_code=404, detail=f"未找到研究记录：{rid}")
        return {
            "run_id": rid,
            "title": detail["title"],
            "has_report": bool(detail["report_md"]),
            "report_is_draft": detail["report_is_draft"],
            "status_info": detail["status_info"],
            "report_md": detail["report_md"] or "",
        }

    @app.post("/api/runs/{run_id:path}/ask")
    def run_ask(run_id: str, req: AskReq) -> dict[str, Any]:
        rid = unquote(run_id)
        res = archives.ask_signed_evidence(rid, req.question)
        if not res:
            raise HTTPException(status_code=404, detail=f"未找到研究记录：{rid}")
        return res

    @app.post("/api/runs/{run_id:path}/pause")
    def run_pause(run_id: str) -> dict[str, Any]:
        rid = unquote(run_id)
        detail = archives.get_run_detail(rid)
        if not detail:
            raise HTTPException(status_code=404, detail=f"未找到研究记录：{rid}")
        raise HTTPException(
            status_code=409,
            detail=f"研究「{detail['slug']}」为已封存历史档案（状态：{detail['status_info']['label']}），不支持暂停操作。",
        )

    @app.post("/api/runs/{run_id:path}/resume")
    def run_resume(run_id: str) -> dict[str, Any]:
        rid = unquote(run_id)
        detail = archives.get_run_detail(rid)
        if not detail:
            raise HTTPException(status_code=404, detail=f"未找到研究记录：{rid}")
        raise HTTPException(
            status_code=409,
            detail=f"研究「{detail['slug']}」为只读历史档案，严禁直接续跑或覆盖原始证据；请点击「基于此新建草稿」以独立版本继续研究。",
        )

    @app.post("/api/runs/{run_id:path}/export")
    def run_export(run_id: str, req: ExportReq) -> Any:
        rid = unquote(run_id)
        detail = archives.get_run_detail(rid)
        if not detail:
            raise HTTPException(status_code=404, detail=f"未找到研究记录：{rid}")
        export_dir = ddir / "exports"
        export_dir.mkdir(parents=True, exist_ok=True)
        safe_name = re.sub(r"[^a-zA-Z0-9_-]", "_", rid)
        if req.format == "markdown":
            md = detail["report_md"] or f"# {detail['title']}\n\n> 状态：{detail['status_info']['label']}\n\n研究问题：{detail['question']}\n\n（当前研究尚未生成正式报告。）\n"
            out_path = export_dir / f"{safe_name}.md"
            out_path.write_text(md, encoding="utf-8")
            return PlainTextResponse(
                content=md,
                media_type="text/markdown; charset=utf-8",
                headers={"Content-Disposition": f'attachment; filename="{safe_name}.md"'},
            )
        payload = {
            "exported_utc": _utc(),
            "run_id": rid,
            "title": detail["title"],
            "question": detail["question"],
            "status_info": detail["status_info"],
            "validity_separation": detail["validity_separation"],
            "key_metrics": detail["key_metrics"],
            "experiments": detail["experiments"],
            "evidence_checks": detail["evidence"]["checks"],
            "evidence_gates": detail["evidence"]["gates"],
        }
        out_path = export_dir / f"{safe_name}.json"
        out_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
        return JSONResponse(content=payload)

    @app.get("/api/runs/{run_id:path}")
    def get_run(run_id: str) -> dict[str, Any]:
        rid = unquote(run_id)
        detail = archives.get_run_detail(rid)
        if not detail:
            raise HTTPException(status_code=404, detail=f"未找到研究记录：{rid}")
        return detail

    # Serve built Vite SPA when present
    if CLIENT_DIST.is_dir() and (CLIENT_DIST / "index.html").is_file():
        assets_dir = CLIENT_DIST / "assets"
        if assets_dir.is_dir():
            app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

        @app.get("/{full_path:path}")
        def serve_spa(full_path: str) -> FileResponse:
            if full_path.startswith("api/"):
                raise HTTPException(status_code=404, detail="API endpoint not found")
            candidate = CLIENT_DIST / full_path
            if full_path and candidate.is_file():
                return FileResponse(candidate)
            return FileResponse(CLIENT_DIST / "index.html")

    return app


app = create_app()
