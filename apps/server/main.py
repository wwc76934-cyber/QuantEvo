"""QuantEvo Product UI-02 FastAPI Backend (`apps/server/main.py`).

Loopback-only (`127.0.0.1`) local quantitative research agent workbench server.
Strictly isolated from P05-O research mainline & billing ledgers:
- Independent personal budget ledger (`apps/server/data/personal_lab/ledger/personal.sqlite3`)
- Controlled personal research subprocess manager with live SSE, graceful pause & resume
- Zero-cost on-demand genuine daily NAV & drawdown engine (`apps/server/data/nav_cache/`)
- Multi-run comparison & unified factor code diff (`/api/compare`)
- Local research context & CSV schema attachment store (`apps/server/data/attachments/`)
"""
from __future__ import annotations

import asyncio
import base64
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

from quantevo.v1 import BASELINE_ID_V1, EVALUATOR_VERSION_V1, __version__ as V1_VERSION
from quantevo.v1.cases import list_curated_cases, replay_curated_case
from quantevo.v1.config import QuantEvoConfig
from quantevo.v1.consolidation import recompute_historical_consolidation
from quantevo.v1.runtime import QuantEvoRuntime

from .archives import ArchiveRepository
from .attachments import AttachmentStore
from .compare import build_comparison
from .nav_engine import DailyNavEngine
from .personal_runner import PersonalBudgetManager, PersonalJobManager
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
    attachment_ids: list[str] = Field(default_factory=list)


class UpdateSessionReq(BaseModel):
    title: str | None = Field(default=None, max_length=120)
    starred: bool | None = None
    archived: bool | None = None
    question: str | None = Field(default=None, max_length=4000)
    attachment_ids: list[str] | None = None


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
    attachment_ids: list[str] = Field(default_factory=list)
    confirm_budget_awareness: bool = False


class PersonalBudgetUpdateReq(BaseModel):
    enabled: bool
    cap_cny: float = Field(..., ge=0.0, le=200.0)
    per_run_default_cny: float | None = Field(default=None, ge=0.1, le=1.5)


class AttachmentUploadReq(BaseModel):
    filename: str = Field(..., min_length=1, max_length=180)
    content_b64: str = Field(..., min_length=1)


class CompareReq(BaseModel):
    run_ids: list[str] = Field(..., min_length=2, max_length=4)


class NavComputeReq(BaseModel):
    force: bool = False


class AskReq(BaseModel):
    question: str = Field(..., min_length=1, max_length=1000)


class ExportReq(BaseModel):
    format: str = Field(default="markdown", pattern="^(markdown|json)$")


def create_app(
    *,
    repo_root: Path | None = None,
    data_dir: Path | None = None,
    worker_cmd_builder: Any = None,
    bypass_live_env_checks_for_test: bool = False,
) -> FastAPI:
    root = Path(repo_root) if repo_root else REPO_ROOT
    ddir = Path(data_dir) if data_dir else SERVER_DATA
    ddir.mkdir(parents=True, exist_ok=True)

    personal_lab = ddir / "personal_lab"
    store = SessionStore(ddir / "ui01_sessions.sqlite3")
    attachments = AttachmentStore(ddir / "attachments")
    personal_budget = PersonalBudgetManager(personal_lab)
    personal_jobs = PersonalJobManager(
        root,
        personal_lab,
        personal_budget,
        worker_cmd_builder=worker_cmd_builder,
    )
    archives = ArchiveRepository(root)
    nav_engine = DailyNavEngine(root, ddir / "nav_cache")
    runtime = RuntimeAdapter(root, personal_lab, personal_budget=personal_budget)

    def _get_any_run_detail(rid: str) -> dict[str, Any] | None:
        detail = personal_jobs.get_run_detail(rid) if rid.startswith("personal:") else archives.get_run_detail(rid)
        if not detail:
            return None
        cached_nav = nav_engine.get_cached(rid)
        if cached_nav:
            detail["charts"]["has_daily_nav"] = True
            detail["charts"]["daily_nav"] = cached_nav
            detail["charts"]["nav_notice"] = (
                f"已加载本地复算的真实逐日净值曲线（{cached_nav['start_date']} 至 {cached_nav['end_date']}，"
                f"{cached_nav['total_trading_days']} 个交易日，零模型费用，未修改任何历史档案）。"
            )
        return detail

    app = FastAPI(title="QuantEvo V1.0 Research Workbench API", version=V1_VERSION)
    v1_runtime = QuantEvoRuntime(QuantEvoConfig.from_env(work_dir=ddir / "v1_workspace"))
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
            "service": "quantevo-v1-server",
            "version": V1_VERSION,
            "baseline_id": BASELINE_ID_V1,
            "evaluator_version": EVALUATOR_VERSION_V1,
            "loopback_only": True,
            "time_utc": _utc(),
        }

    # ---------- QuantEvo V1.0 Runtime Endpoints (Zero-Fake-Data Offline Demo, Curated Cases & Verification) ----------

    @app.get("/api/v1/cases")
    def v1_list_cases() -> dict[str, Any]:
        return {"cases": list_curated_cases()}

    @app.get("/api/v1/cases/{case_id}")
    def v1_replay_case(case_id: str) -> dict[str, Any]:
        try:
            return replay_curated_case(case_id, repo_root=root)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @app.post("/api/v1/demo")
    def v1_run_demo(payload: dict[str, Any] | None = None) -> dict[str, Any]:
        body = payload or {}
        kw: dict[str, Any] = {}
        for k in ("question", "main_expr", "challenge_expr"):
            if body.get(k):
                kw[k] = str(body[k])
        return v1_runtime.run_offline_demo(**kw)

    @app.post("/api/v1/verify")
    def v1_verify_pair(payload: dict[str, Any]) -> dict[str, Any]:
        main_e = str(payload.get("main_expr") or "").strip()
        chal_e = str(payload.get("challenge_expr") or "").strip()
        if not main_e or not chal_e:
            raise HTTPException(status_code=400, detail="请提供 main_expr 与 challenge_expr。")
        try:
            return v1_runtime.verify_formula_pair(
                main_expr=main_e, challenge_expr=chal_e, use_real_panel=bool(payload.get("use_real_panel", False))
            )
        except Exception as exc:
            raise HTTPException(status_code=400, detail=f"公式核验失败：{exc}") from exc

    @app.get("/api/v1/runs")
    def v1_list_runs() -> dict[str, Any]:
        return {"runs": v1_runtime.list_runs()}

    @app.get("/api/v1/consolidation")
    def v1_consolidation() -> dict[str, Any]:
        return recompute_historical_consolidation(repo_root=root)

    @app.get("/api/capabilities")
    def capabilities() -> dict[str, Any]:
        return runtime.get_capabilities()

    # ---------- Isolated Personal Budget Config (NEVER touches P05-O ledger) ----------

    @app.get("/api/personal-budget")
    def get_personal_budget() -> dict[str, Any]:
        return {"personal_budget": personal_budget.get_status()}

    @app.patch("/api/personal-budget")
    def update_personal_budget(req: PersonalBudgetUpdateReq) -> dict[str, Any]:
        try:
            updated = personal_budget.update_config(
                enabled=req.enabled,
                cap_cny=req.cap_cny,
                per_run_default_cny=req.per_run_default_cny,
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        return {"personal_budget": updated}

    # ---------- Local Research Context & CSV Schema Attachments ----------

    @app.get("/api/attachments")
    def list_attachments() -> dict[str, Any]:
        return {"attachments": attachments.list_attachments()}

    @app.post("/api/attachments")
    def upload_attachment(req: AttachmentUploadReq) -> dict[str, Any]:
        try:
            raw = base64.b64decode(req.content_b64, validate=True)
        except Exception as exc:
            raise HTTPException(status_code=400, detail="附件内容 Base64 解码失败。") from exc
        try:
            item = attachments.save_upload(filename=req.filename, raw=raw)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        return {"attachment": item}

    @app.delete("/api/attachments/{att_id}")
    def delete_attachment(att_id: str) -> dict[str, Any]:
        ok = attachments.delete_attachment(att_id)
        if not ok:
            raise HTTPException(status_code=404, detail="未找到该附件。")
        return {"deleted": True, "id": att_id}

    # ---------- Multi-Run Comparison & Factor Code Diff ----------

    @app.post("/api/compare")
    def compare_runs(req: CompareReq) -> dict[str, Any]:
        unique_ids: list[str] = []
        for rid in req.run_ids:
            clean = unquote(rid).strip()
            if clean and clean not in unique_ids:
                unique_ids.append(clean)
        if len(unique_ids) < 2:
            raise HTTPException(status_code=400, detail="请至少选择两个不同的研究记录进行对比。")
        details: list[dict[str, Any]] = []
        for rid in unique_ids:
            det = _get_any_run_detail(rid)
            if not det:
                raise HTTPException(status_code=404, detail=f"未找到参与对比的研究记录：{rid}")
            details.append(det)
        return build_comparison(details)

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
            attachment_ids=req.attachment_ids,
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
            attachment_ids=req.attachment_ids,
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

    # ---------- Real Research Runs (Personal Isolated + 55 Historical Archives) ----------

    @app.get("/api/runs")
    def list_runs(
        stage: str = Query(default=""),
        status: str = Query(default=""),
        q: str = Query(default=""),
    ) -> dict[str, Any]:
        personal_list = personal_jobs.list_runs()
        archive_list = archives.list_runs(stage=stage, status=status, query=q)

        # Apply same filters to personal runs
        filtered_personal = []
        ql = q.strip().lower()
        for r in personal_list:
            if stage and stage.lower() != "personal":
                continue
            if status and r["status_info"]["code"] != status:
                continue
            if ql and ql not in r["title"].lower() and ql not in r["question"].lower() and ql not in r["slug"].lower():
                continue
            filtered_personal.append(r)

        combined = filtered_personal + ([] if stage.lower() == "personal" else archive_list)
        counts: dict[str, int] = {}
        for r in combined:
            code = r["status_info"]["code"]
            counts[code] = counts.get(code, 0) + 1
        return {"total": len(combined), "status_counts": counts, "runs": combined}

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

        attached_items = attachments.list_attachments(req.attachment_ids) if req.attachment_ids else []

        if req.launch_mode == "draft":
            if req.session_id and store.get_session(req.session_id):
                sess = store.update_session(
                    req.session_id,
                    question=req.question,
                    attachment_ids=req.attachment_ids,
                )
            else:
                sess = store.create_session(
                    question=req.question,
                    kind="draft",
                    mode=req.mode,
                    harness=req.harness,
                    model=req.model,
                    budget_cny=req.budget_cny,
                    attachment_ids=req.attachment_ids,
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
        pbudget = personal_budget.get_status()
        ready_for_launch = (pbudget["enabled"] and pbudget["remaining_cny"] >= req.budget_cny) if bypass_live_env_checks_for_test else check["ready"]
        if not ready_for_launch:
            return JSONResponse(
                status_code=403,
                content={
                    "launched": False,
                    "mode": "live",
                    "preflight": check,
                    "detail": "当前未满足真实付费研究运行条件（默认锁定以保护 P05-O 正式实验与预算）。",
                },
            )

        try:
            run_det = personal_jobs.start_run(
                question=req.question,
                mode=req.mode,
                harness=req.harness,
                model=req.model,
                budget_cny=req.budget_cny,
                attachments=attached_items,
            )
        except PermissionError as exc:
            return JSONResponse(status_code=403, content={"launched": False, "mode": "live", "detail": str(exc)})
        except Exception as exc:
            raise HTTPException(status_code=500, detail=f"启动隔离研究进程失败：{exc}") from exc

        if req.session_id and store.get_session(req.session_id):
            sess = store.update_session(
                req.session_id,
                question=req.question,
                kind="live",
                linked_run_id=run_det["id"],
                attachment_ids=req.attachment_ids,
            )
        else:
            sess = store.create_session(
                question=req.question,
                kind="live",
                linked_run_id=run_det["id"],
                mode=req.mode,
                harness=req.harness,
                model=req.model,
                budget_cny=req.budget_cny,
                attachment_ids=req.attachment_ids,
            )
        return {
            "launched": True,
            "mode": "live",
            "session": sess,
            "run": run_det,
            "message": f"已在独立个人账本下启动研究「{run_det['slug']}」，支持实时监控与安全暂停。",
        }

    @app.get("/api/runs/{run_id:path}/events")
    async def run_events_sse(run_id: str) -> StreamingResponse:
        rid = unquote(run_id)
        if rid.startswith("personal:"):
            if not personal_jobs.get_run_detail(rid):
                raise HTTPException(status_code=404, detail=f"未找到个人研究：{rid}")
            return StreamingResponse(personal_jobs.stream_events(rid), media_type="text/event-stream")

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

    @app.get("/api/runs/{run_id:path}/nav")
    def get_run_nav(run_id: str) -> dict[str, Any]:
        rid = unquote(run_id)
        detail = _get_any_run_detail(rid)
        if not detail:
            raise HTTPException(status_code=404, detail=f"未找到研究记录：{rid}")
        cached = nav_engine.get_cached(rid)
        return {
            "run_id": rid,
            "available": cached is not None,
            "can_recompute": bool(detail.get("code_files")) and nav_engine.is_available()["wide_cache_ready"],
            "daily_nav": cached,
        }

    @app.post("/api/runs/{run_id:path}/nav")
    def compute_run_nav(run_id: str, req: NavComputeReq) -> dict[str, Any]:
        rid = unquote(run_id)
        detail = _get_any_run_detail(rid)
        if not detail:
            raise HTTPException(status_code=404, detail=f"未找到研究记录：{rid}")
        primary_code = next(
            (f["content"] for f in detail.get("code_files") or [] if (f.get("filename") or f.get("name")) == "exp1.py"),
            None,
        )
        if not primary_code or "def compute(" not in primary_code:
            raise HTTPException(status_code=400, detail="当前研究档案未包含可执行的主因子 exp1.py（def compute(d)），无法本地复算逐日净值。")
        archived_ex = (detail.get("key_metrics") or {}).get("excess_1x")
        try:
            payload = nav_engine.compute_or_load(
                run_id=rid,
                code_text=primary_code,
                archived_excess_1x=archived_ex,
                force=req.force,
            )
        except Exception as exc:
            raise HTTPException(status_code=500, detail=f"本地逐日净值复算失败：{exc}") from exc
        return {"run_id": rid, "available": True, "daily_nav": payload}

    @app.get("/api/runs/{run_id:path}/experiments")
    def run_experiments(run_id: str) -> dict[str, Any]:
        rid = unquote(run_id)
        detail = _get_any_run_detail(rid)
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
        detail = _get_any_run_detail(rid)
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
        detail = _get_any_run_detail(rid)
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
        if rid.startswith("personal:"):
            det = personal_jobs.get_run_detail(rid)
            if not det:
                raise HTTPException(status_code=404, detail=f"未找到个人研究：{rid}")
            return {
                "run_id": rid,
                "question": req.question,
                "scope": "隔离个人研究状态与已生成记录（不产生额外模型费用）",
                "evidence": [ev.get("id") for ev in det["events"][-3:]],
                "answer_markdown": (
                    f"**个人研究状态（`{det['slug']}`）**：当前状态为「**{det['status_info']['label']}**」，"
                    f"已执行 {det['calls']} 次模型决策，累计费用 `¥{det['cost_cny']:.4f}`。\n\n"
                    f"- 最新进展：{det['events'][-1]['title'] if det['events'] else '等待执行'}\n"
                    f"- 隔离账本：`personal.sqlite3`（独立于 P05-O）"
                ),
            }
        res = archives.ask_signed_evidence(rid, req.question)
        if not res:
            raise HTTPException(status_code=404, detail=f"未找到研究记录：{rid}")
        return res

    @app.post("/api/runs/{run_id:path}/pause")
    def run_pause(run_id: str) -> dict[str, Any]:
        rid = unquote(run_id)
        if rid.startswith("personal:"):
            try:
                det = personal_jobs.pause_run(rid)
                return {"paused": True, "run": det}
            except FileNotFoundError as exc:
                raise HTTPException(status_code=404, detail=str(exc)) from exc
            except RuntimeError as exc:
                raise HTTPException(status_code=409, detail=str(exc)) from exc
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
        if rid.startswith("personal:"):
            try:
                det = personal_jobs.resume_run(rid)
                return {"resumed": True, "run": det}
            except FileNotFoundError as exc:
                raise HTTPException(status_code=404, detail=str(exc)) from exc
            except PermissionError as exc:
                raise HTTPException(status_code=403, detail=str(exc)) from exc
            except RuntimeError as exc:
                raise HTTPException(status_code=409, detail=str(exc)) from exc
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
        detail = _get_any_run_detail(rid)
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
        detail = _get_any_run_detail(rid)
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
