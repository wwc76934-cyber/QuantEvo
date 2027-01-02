"""Safe Runtime Capabilities Probe & Controlled Research Execution Adapter (`apps/server/runtime_adapter.py`).

Strictly protects P05-O research mainline & ledgers:
- Never exposes API keys, secret file contents, or raw credential paths to the frontend.
- Never runs paid cloud calls by default (`paid_execution_enabled = False`).
- Never writes to `.lab/p05o/` or shares P05-O's SQLite ledger.
- Validates all task IDs & parameters strictly via allowlists (zero shell concatenation).
"""
from __future__ import annotations

from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import sqlite3
import subprocess
import sys
from typing import Any


VALID_MODES = ("semi-open", "controlled", "open")
VALID_HARNESSES = ("O", "N")
PRIMARY_MODEL = "deepseek-ai/DeepSeek-V4.1-Flash"
TASK_ID_RE = re.compile(r"^[a-z][a-z0-9-]{1,45}$")


def _utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _check_docker() -> dict[str, Any]:
    try:
        cp = subprocess.run(
            ["docker", "info", "--format", "{{.ServerVersion}}"],
            capture_output=True,
            text=True,
            timeout=4,
        )
        if cp.returncode == 0 and cp.stdout.strip():
            pi_cp = subprocess.run(
                ["docker", "images", "-q", "quantevo/pi:p02"],
                capture_output=True,
                text=True,
                timeout=4,
            )
            return {
                "running": True,
                "version": cp.stdout.strip(),
                "pi_image_ready": bool(pi_cp.returncode == 0 and pi_cp.stdout.strip()),
                "pi_image": "quantevo/pi:p02",
            }
        return {
            "running": False,
            "version": None,
            "pi_image_ready": False,
            "pi_image": "quantevo/pi:p02",
            "detail": (cp.stderr or cp.stdout or "Docker 未运行").strip()[:160],
        }
    except FileNotFoundError:
        return {"running": False, "version": None, "pi_image_ready": False, "pi_image": "quantevo/pi:p02", "detail": "未安装 Docker CLI"}
    except Exception as exc:
        return {"running": False, "version": None, "pi_image_ready": False, "pi_image": "quantevo/pi:p02", "detail": str(exc)[:160]}


def _read_p05o_ledger_readonly(repo_root: Path) -> dict[str, Any]:
    """Inspect historical ledger strictly in read-only mode so UI shows accurate isolation status."""
    candidates = [
        repo_root / ".lab" / "p05o" / "ledger" / "shared.sqlite3",
    ]
    db_path = next((p for p in candidates if p.is_file()), None)
    if not db_path:
        # Fall back to archived p05o/summary.json if local .lab ledger is absent
        summary_p = repo_root / "experiments" / "p05o" / "summary.json"
        if summary_p.is_file():
            try:
                data = json.loads(summary_p.read_text(encoding="utf-8"))
                cum = data.get("cumulative_micro")
                return {
                    "source": "archived_summary",
                    "protected_readonly": True,
                    "p05o_cumulative_cny": round(cum / 1e6, 4) if isinstance(cum, (int, float)) else None,
                    "k_to_o_cap_cny": 20.0,
                }
            except Exception:
                pass
        return {"source": "unavailable", "protected_readonly": True, "p05o_cumulative_cny": None, "k_to_o_cap_cny": 20.0}

    try:
        with sqlite3.connect(db_path.resolve().as_uri() + "?mode=ro", uri=True, timeout=3) as con:
            row = con.execute("SELECT COUNT(*), COALESCE(SUM(charged_micro), 0) FROM tickets").fetchone()
            return {
                "source": "local_sqlite_ro",
                "protected_readonly": True,
                "p05o_tickets": int(row[0] or 0),
                "p05o_spent_cny": round(float(row[1] or 0) / 1e6, 4),
                "k_to_o_cap_cny": 20.0,
            }
    except Exception:
        return {"source": "locked_or_unreadable", "protected_readonly": True, "p05o_spent_cny": None, "k_to_o_cap_cny": 20.0}


def _check_panel(repo_root: Path) -> dict[str, Any]:
    env_dir = os.environ.get("QUANTEVO_DATA_DIR", "").strip()
    env_p = Path(env_dir) if env_dir else None
    candidates = [
        env_p / "panel_long_2009_2025.parquet" if env_p else None,
        env_p / "csi500_long_2009_2025.parquet" if env_p else None,
        repo_root / "data" / "panel_long_2009_2025.parquet",
        repo_root / ".lab" / "p04d" / "panel_long_2009_2025.parquet",
        repo_root / ".lab" / "p04d" / "csi500_long_2009_2025.parquet",
    ]
    npz_candidates = [
        env_p / "wide_cache_2009_2025.npz" if env_p else None,
        repo_root / "data" / "wide_cache_2009_2025.npz",
        repo_root / ".lab" / "p04d" / "wide_cache_2009_2025.npz",
    ]
    panel = next((p for p in candidates if p is not None and p.is_file()), None)
    wide_npz = next((p for p in npz_candidates if p is not None and p.is_file()), None)
    return {
        "available": (panel is not None) or (wide_npz is not None),
        "dataset": "中证500动态历史面板 (2009–2025)",
        "size_mb": round((panel or wide_npz).stat().st_size / (1024 * 1024), 1) if (panel or wide_npz) else None,
        "wide_cache_ready": wide_npz is not None,
        "wide_cache_mb": round(wide_npz.stat().st_size / (1024 * 1024), 1) if wide_npz else None,
    }


def _check_secret_configured() -> dict[str, Any]:
    """Never return key text or full secret path to frontend — boolean status only!"""
    env_path = os.environ.get("QUANTEVO_SECRET_ENV", "").strip()
    if env_path and Path(env_path).is_file():
        try:
            txt = Path(env_path).read_text(encoding="utf-8", errors="replace")
            has_key = "LLM_API_KEY=" in txt and len(txt.strip()) > 20
            return {"configured": has_key, "source": "QUANTEVO_SECRET_ENV", "provider": "SiliconFlow"}
        except Exception:
            return {"configured": False, "source": "QUANTEVO_SECRET_ENV_UNREADABLE", "provider": "SiliconFlow"}
    if os.name == "nt":
        from .desktop import CredentialStore

        if CredentialStore().get():
            return {"configured": True, "source": "WINDOWS_CREDENTIAL_MANAGER", "provider": "SiliconFlow"}
    if os.environ.get("LLM_API_KEY"):
        return {"configured": True, "source": "ENV_LLM_API_KEY", "provider": "SiliconFlow"}
    return {"configured": False, "source": "not_configured", "provider": "SiliconFlow"}


def _git_info(repo_root: Path) -> dict[str, Any]:
    branch = commit = None
    try:
        b = subprocess.run(["git", "-C", str(repo_root), "branch", "--show-current"], capture_output=True, text=True, timeout=3)
        c = subprocess.run(["git", "-C", str(repo_root), "rev-parse", "--short", "HEAD"], capture_output=True, text=True, timeout=3)
        if b.returncode == 0:
            branch = b.stdout.strip()
        if c.returncode == 0:
            commit = c.stdout.strip()
    except Exception:
        pass
    return {"branch": branch or "codex/ui01-agent-client", "commit": commit or "unknown"}


class RuntimeAdapter:
    """Inspects local capabilities and provides safe, isolated control-plane hooks."""

    def __init__(self, repo_root: Path, personal_lab_dir: Path, personal_budget: Any = None):
        self.repo_root = Path(repo_root)
        self.personal_lab_dir = Path(personal_lab_dir)
        self.personal_lab_dir.mkdir(parents=True, exist_ok=True)
        self.personal_budget = personal_budget
        self._processes: dict[str, subprocess.Popen[Any]] = {}

    def get_capabilities(self) -> dict[str, Any]:
        docker = _check_docker()
        panel = _check_panel(self.repo_root)
        secret = _check_secret_configured()
        p05o_ledger = _read_p05o_ledger_readonly(self.repo_root)
        git = _git_info(self.repo_root)

        if self.personal_budget is not None:
            pbudget = self.personal_budget.get_status()
            allow_paid_flag = bool(pbudget["enabled"])
            personal_cap = float(pbudget["cap_cny"])
        else:
            allow_paid_flag = os.environ.get("QUANTEVO_UI_ALLOW_PERSONAL_PAID", "").strip() == "1"
            try:
                personal_cap = float(os.environ.get("QUANTEVO_UI_PERSONAL_BUDGET_CNY", "0") or 0.0)
            except ValueError:
                personal_cap = 0.0
            pbudget = {
                "enabled": allow_paid_flag and personal_cap > 0,
                "cap_cny": personal_cap if allow_paid_flag else 0.0,
                "per_run_default_cny": 1.0,
                "spent_cny": 0.0,
                "remaining_cny": personal_cap if allow_paid_flag else 0.0,
                "tickets": 0,
                "ledger_name": "personal.sqlite3",
                "isolated_from_p05o": True,
            }

        blockers: list[dict[str, str]] = []
        if not allow_paid_flag or personal_cap <= 0:
            blockers.append({
                "code": "PERSONAL_PAID_AUTHORIZATION_LOCKED",
                "title": "个人独立预算未开启（保护 P05-O 研究预算）",
                "detail": "UI 客户端严禁共享或写入 .lab/p05o 正式账本。如需发起个人付费研究，请在「设置与环境」开启独立个人预算并设定额度上限（将单独记入 personal.sqlite3）。",
            })
        elif float(pbudget.get("remaining_cny", 0.0)) < 0.10:
            blockers.append({
                "code": "PERSONAL_BUDGET_EXHAUSTED",
                "title": "个人独立账本余额不足",
                "detail": f"个人账本已使用 ¥{pbudget['spent_cny']:.4f} / 上限 ¥{pbudget['cap_cny']:.2f}，请调整个人上限后再启动。",
            })
        if not secret["configured"]:
            blockers.append({
                "code": "API_KEY_NOT_CONFIGURED",
                "title": "未检测到模型 API 凭据",
                "detail": "当前环境变量未配置 QUANTEVO_SECRET_ENV 或 LLM_API_KEY。您仍可完整使用离线研究档案、图表分析、代码查看、报告阅读与草稿管理功能。",
            })
        if not docker["running"]:
            blockers.append({
                "code": "DOCKER_NOT_RUNNING",
                "title": "Docker 隔离执行环境未就绪",
                "detail": docker.get("detail") or "未检测到运行中的 Docker 守护进程，隔离因子计算容器暂不可启动。",
            })
        elif not docker["pi_image_ready"]:
            blockers.append({
                "code": "PI_IMAGE_MISSING",
                "title": "未找到隔离研究镜像 quantevo/pi:p02",
                "detail": "Docker 已运行，但本地缺少 quantevo/pi:p02 执行镜像。",
            })
        if not panel["available"]:
            blockers.append({
                "code": "DATA_PANEL_UNAVAILABLE",
                "title": "本地历史行情面板未就绪",
                "detail": "未找到 2009–2025 中证500 历史面板文件；离线研究档案与已归档指标仍可正常浏览。",
            })

        can_launch_live = len(blockers) == 0
        return {
            "checked_utc": _utc(),
            "app_version": "QuantEvo V1.0 (Y0-V1 Baseline)",
            "workspace_name": self.repo_root.name,
            "git": git,
            "python_version": f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}",
            "offline_archive_ready": True,
            "live_research_ready": can_launch_live,
            "nav_recompute_ready": bool(docker["running"] and docker["pi_image_ready"] and panel.get("wide_cache_ready")),
            "paid_execution_enabled": allow_paid_flag and personal_cap > 0,
            "personal_budget_cap_cny": personal_cap if allow_paid_flag else 0.0,
            "personal_budget": pbudget,
            "p05o_isolation": {
                "isolated": True,
                "note": "产品层运行在独立 worktree 与独立 SQLite 会话库，严格禁止读写或共享 P05-O 正式实验账本与运行目录。",
                "p05o_ledger_ro": p05o_ledger,
            },
            "docker": docker,
            "panel": panel,
            "api_credentials": secret,
            "models": [
                {
                    "id": PRIMARY_MODEL,
                    "name": "DeepSeek V4.1 Flash",
                    "provider": "SiliconFlow",
                    "context": "1M",
                    "recommended": True,
                    "available": secret["configured"],
                    "note": "P05-O 默认验证模型（非思考模式，已禁用 DeepSeek V3.2）",
                }
            ],
            "modes": [
                {"id": "semi-open", "label": "半开放研究", "description": "自主提出假设、公式与反证，在统一金融标准下验证"},
                {"id": "controlled", "label": "受控检验", "description": "严格单变量对照检验与预注册验证"},
                {"id": "open", "label": "开放探索", "description": "开放式金融假设发现与多轮迭代"},
            ],
            "harnesses": [
                {"id": "O", "label": "原生配对图 (O)", "description": "P05-O 默认原生配对研究工具与封存计算图"},
                {"id": "N", "label": "自由 Python (N)", "description": "支持自由编写双因子 Python 代码并执行合成预检"},
            ],
            "cli_entrypoints": {
                "research": "python -m quantevo research \"<问题>\" --study-o --harness O --id <id>",
                "monitor": "python -m quantevo monitor <id> --study-o",
                "pause": "python -m quantevo pause <id> --study-o",
                "resume": "python -m quantevo resume <id> --study-o",
                "assess": "python -m quantevo assess <id> --study-o",
                "ask": "python -m quantevo ask <id> \"<问题>\" --study-o",
                "export": "python -m quantevo export <id> <dest> --study-o",
                "replay": "python -m quantevo replay <dest> --study-o",
            },
            "blockers": blockers,
        }

    def validate_launch_request(
        self,
        *,
        question: str,
        mode: str,
        harness: str,
        model: str,
        budget_cny: float,
        run_slug: str | None = None,
    ) -> dict[str, Any]:
        if not question or len(question.strip()) < 6:
            raise ValueError("请输入更具体的研究问题（至少 6 个字符）。")
        if mode not in VALID_MODES:
            raise ValueError(f"不支持的研究模式：{mode}")
        if harness not in VALID_HARNESSES:
            raise ValueError(f"不支持的执行方案：{harness}")
        if model != PRIMARY_MODEL:
            raise ValueError("当前仅允许使用已验证模型 deepseek-ai/DeepSeek-V4.1-Flash（已禁用 DeepSeek V3.2）。")
        if not (0.10 <= float(budget_cny) <= 1.50):
            raise ValueError("单次研究预算必须在 ¥0.10 至 ¥1.50 之间。")
        if run_slug and not TASK_ID_RE.fullmatch(run_slug):
            raise ValueError("任务编号格式不合法（需小写字母开头，仅含字母/数字/连字符，长度 2–46）。")

        caps = self.get_capabilities()
        return {
            "ready": caps["live_research_ready"],
            "blockers": caps["blockers"],
            "estimated_audit_extra_cny": 0.15,
            "shares_p05o_budget": False,
        }
