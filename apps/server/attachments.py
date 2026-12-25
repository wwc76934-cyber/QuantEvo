"""Safe Local Dataset & Research Context Attachment Store (`apps/server/attachments.py`).

Stores uploaded user context files strictly inside `apps/server/data/attachments/`.
- Accepts `.md`, `.txt`, `.py`, `.csv`, `.json` up to 5 MB.
- For `.csv`, extracts ONLY structural schema metadata (row/column counts, column names,
  numeric column count, inferred date bounds) so raw row-level security panels are never
  injected into external LLM prompts.
"""
from __future__ import annotations

import ast
import csv
from datetime import datetime, timezone
import hashlib
import io
import json
from pathlib import Path
import re
import secrets
from typing import Any


ALLOWED_EXTENSIONS = {".md", ".txt", ".py", ".csv", ".json"}
MAX_FILE_BYTES = 5 * 1024 * 1024  # 5 MB
SAFE_NAME_RE = re.compile(r"[^a-zA-Z0-9._\-\u4e00-\u9fff]+")


def _utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _sanitize_filename(name: str) -> str:
    base = Path(name or "untitled.txt").name.strip()
    cleaned = SAFE_NAME_RE.sub("_", base).strip("._")
    return cleaned[:96] or "attachment.txt"


def _analyze_bytes(ext: str, raw: bytes) -> dict[str, Any]:
    text = raw.decode("utf-8", errors="replace")
    lines = text.splitlines()

    if ext == ".csv":
        reader = csv.reader(io.StringIO(text))
        header = next(reader, [])
        columns = [c.strip() for c in header if c is not None][:30]
        row_count = 0
        date_col_idx = next(
            (i for i, c in enumerate(header) if any(k in c.lower() for k in ("date", "time", "dt", "trade_date"))),
            None,
        )
        date_min: str | None = None
        date_max: str | None = None
        numeric_hits = [0] * min(len(header), 30)
        sample_checked = 0
        for row in reader:
            row_count += 1
            if sample_checked < 200:
                sample_checked += 1
                for idx in range(min(len(row), len(numeric_hits))):
                    val = row[idx].strip()
                    if val:
                        try:
                            float(val)
                            numeric_hits[idx] += 1
                        except ValueError:
                            pass
            if date_col_idx is not None and date_col_idx < len(row):
                dv = row[date_col_idx].strip()
                if dv:
                    if date_min is None or dv < date_min:
                        date_min = dv
                    if date_max is None or dv > date_max:
                        date_max = dv

        numeric_cols = [
            columns[i] for i in range(len(columns)) if sample_checked > 0 and numeric_hits[i] >= max(1, sample_checked // 2)
        ]
        summary = f"CSV 数据表 · {row_count} 行 × {len(header)} 列"
        if date_min and date_max:
            summary += f" · 时间范围 {date_min} ~ {date_max}"
        return {
            "kind": "csv_dataset",
            "rows": row_count,
            "cols": len(header),
            "columns": columns,
            "numeric_columns": numeric_cols[:20],
            "date_range": [date_min, date_max] if date_min and date_max else None,
            "summary": summary,
            "privacy_note": "仅向研究上下文提供字段结构与样本规模摘要，不向外部模型外发行级明细数据。",
        }

    if ext == ".py":
        funcs: list[str] = []
        syntax_ok = True
        syntax_error: str | None = None
        try:
            tree = ast.parse(text)
            funcs = [n.name for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)][:20]
        except SyntaxError as exc:
            syntax_ok = False
            syntax_error = f"L{exc.lineno}: {exc.msg}"
        summary = f"Python 脚本 · {len(lines)} 行"
        if funcs:
            summary += f" · 函数: {', '.join(funcs[:5])}"
        if not syntax_ok:
            summary += f" · 语法警告 ({syntax_error})"
        return {
            "kind": "python_code",
            "lines": len(lines),
            "functions": funcs,
            "syntax_ok": syntax_ok,
            "syntax_error": syntax_error,
            "summary": summary,
            "preview": "\n".join(lines[:14])[:480],
        }

    if ext == ".json":
        try:
            parsed = json.loads(text)
            if isinstance(parsed, dict):
                keys = list(parsed.keys())[:20]
                summary = f"JSON 对象 · {len(parsed)} 个顶层字段 ({', '.join(keys[:5])})"
            elif isinstance(parsed, list):
                keys = []
                summary = f"JSON 列表 · {len(parsed)} 条元素"
            else:
                keys = []
                summary = f"JSON 值 ({type(parsed).__name__})"
            return {
                "kind": "json_document",
                "valid_json": True,
                "top_keys": keys,
                "lines": len(lines),
                "summary": summary,
                "preview": text[:400],
            }
        except Exception as exc:
            return {
                "kind": "json_document",
                "valid_json": False,
                "error": str(exc)[:160],
                "lines": len(lines),
                "summary": f"JSON 解析告警 · {len(lines)} 行",
                "preview": text[:400],
            }

    # .md / .txt
    clean_excerpt = " ".join(ln.strip() for ln in lines[:8] if ln.strip())[:360]
    return {
        "kind": "markdown_note" if ext == ".md" else "text_note",
        "lines": len(lines),
        "chars": len(text),
        "summary": f"{'Markdown 研究笔记' if ext == '.md' else '文本参考'} · {len(lines)} 行 · {len(text)} 字符",
        "preview": clean_excerpt,
    }


class AttachmentStore:
    """Manages local user attachments isolated inside `data_dir/attachments/`."""

    def __init__(self, base_dir: Path):
        self.base_dir = Path(base_dir)
        self.base_dir.mkdir(parents=True, exist_ok=True)
        self.index_path = self.base_dir / "index.json"

    def _load_index(self) -> list[dict[str, Any]]:
        if not self.index_path.is_file():
            return []
        try:
            data = json.loads(self.index_path.read_text(encoding="utf-8"))
            return data if isinstance(data, list) else []
        except Exception:
            return []

    def _save_index(self, items: list[dict[str, Any]]) -> None:
        self.index_path.write_text(json.dumps(items, indent=2, ensure_ascii=False), encoding="utf-8")

    def save_upload(self, *, filename: str, raw: bytes) -> dict[str, Any]:
        safe_name = _sanitize_filename(filename)
        ext = Path(safe_name).suffix.lower()
        if ext not in ALLOWED_EXTENSIONS:
            raise ValueError(f"暂不支持该文件格式（{ext or '无后缀'}）；当前支持：{', '.join(sorted(ALLOWED_EXTENSIONS))}")
        if not raw:
            raise ValueError("上传文件为空。")
        if len(raw) > MAX_FILE_BYTES:
            raise ValueError(f"文件体积超过上限（最大 {MAX_FILE_BYTES // (1024 * 1024)} MB）。")

        att_id = f"att-{secrets.token_hex(5)}"
        stored_name = f"{att_id}_{safe_name}"
        stored_path = self.base_dir / stored_name
        stored_path.write_bytes(raw)

        sha = hashlib.sha256(raw).hexdigest()
        analysis = _analyze_bytes(ext, raw)
        item = {
            "id": att_id,
            "filename": safe_name,
            "stored_name": stored_name,
            "ext": ext,
            "size_bytes": len(raw),
            "sha256": sha[:16],
            "uploaded_utc": _utc(),
            "analysis": analysis,
        }
        items = self._load_index()
        items.insert(0, item)
        self._save_index(items)
        return item

    def list_attachments(self, ids: list[str] | None = None) -> list[dict[str, Any]]:
        items = self._load_index()
        if ids is None:
            return items
        wanted = set(ids)
        return [x for x in items if x["id"] in wanted]

    def get_attachment(self, att_id: str) -> dict[str, Any] | None:
        for x in self._load_index():
            if x["id"] == att_id:
                return x
        return None

    def delete_attachment(self, att_id: str) -> bool:
        items = self._load_index()
        target = next((x for x in items if x["id"] == att_id), None)
        if not target:
            return False
        fp = self.base_dir / target["stored_name"]
        fp.unlink(missing_ok=True)
        self._save_index([x for x in items if x["id"] != att_id])
        return True
