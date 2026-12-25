"""SQLite product session store strictly isolated from QuantEvo research ledgers and archives.

Deleting or archiving a UI session NEVER modifies or deletes any file under `experiments/` or `.lab/`.
"""
from __future__ import annotations

from contextlib import closing
from datetime import datetime, timezone
import json
from pathlib import Path
import secrets
import sqlite3
from typing import Any


def _utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class SessionStore:
    def __init__(self, db_path: Path):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _init_db(self) -> None:
        with closing(sqlite3.connect(self.db_path, timeout=15)) as db, db:
            db.execute(
                """CREATE TABLE IF NOT EXISTS sessions (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    question TEXT NOT NULL,
                    kind TEXT NOT NULL DEFAULT 'draft',
                    linked_run_id TEXT,
                    mode TEXT NOT NULL DEFAULT 'semi-open',
                    harness TEXT NOT NULL DEFAULT 'O',
                    model TEXT NOT NULL DEFAULT 'deepseek-ai/DeepSeek-V4.1-Flash',
                    budget_cny REAL NOT NULL DEFAULT 1.5,
                    starred INTEGER NOT NULL DEFAULT 0,
                    archived INTEGER NOT NULL DEFAULT 0,
                    deleted INTEGER NOT NULL DEFAULT 0,
                    messages_json TEXT NOT NULL DEFAULT '[]',
                    attachments_json TEXT NOT NULL DEFAULT '[]',
                    created_utc TEXT NOT NULL,
                    updated_utc TEXT NOT NULL
                )"""
            )
            cols = {r[1] for r in db.execute("PRAGMA table_info(sessions)").fetchall()}
            if "attachments_json" not in cols:
                db.execute("ALTER TABLE sessions ADD COLUMN attachments_json TEXT NOT NULL DEFAULT '[]'")

    def _row_to_dict(self, row: sqlite3.Row) -> dict[str, Any]:
        return {
            "id": row["id"],
            "title": row["title"],
            "question": row["question"],
            "kind": row["kind"],
            "linked_run_id": row["linked_run_id"],
            "mode": row["mode"],
            "harness": row["harness"],
            "model": row["model"],
            "budget_cny": float(row["budget_cny"]),
            "starred": bool(row["starred"]),
            "archived": bool(row["archived"]),
            "messages": json.loads(row["messages_json"] or "[]"),
            "attachment_ids": json.loads(row["attachments_json"] or "[]") if "attachments_json" in row.keys() else [],
            "created_utc": row["created_utc"],
            "updated_utc": row["updated_utc"],
        }

    def list_sessions(self, *, include_archived: bool = False, query: str = "") -> list[dict[str, Any]]:
        q = query.strip().lower()
        with closing(sqlite3.connect(self.db_path, timeout=15)) as db:
            db.row_factory = sqlite3.Row
            sql = "SELECT * FROM sessions WHERE deleted = 0"
            if not include_archived:
                sql += " AND archived = 0"
            sql += " ORDER BY starred DESC, updated_utc DESC"
            rows = [self._row_to_dict(r) for r in db.execute(sql).fetchall()]
        if q:
            rows = [
                r for r in rows
                if q in r["title"].lower() or q in r["question"].lower() or q in str(r.get("linked_run_id") or "").lower()
            ]
        return rows

    def get_session(self, session_id: str) -> dict[str, Any] | None:
        with closing(sqlite3.connect(self.db_path, timeout=15)) as db:
            db.row_factory = sqlite3.Row
            row = db.execute("SELECT * FROM sessions WHERE id = ? AND deleted = 0", (session_id,)).fetchone()
            return self._row_to_dict(row) if row else None

    def create_session(
        self,
        *,
        question: str,
        title: str | None = None,
        kind: str = "draft",
        linked_run_id: str | None = None,
        mode: str = "semi-open",
        harness: str = "O",
        model: str = "deepseek-ai/DeepSeek-V4.1-Flash",
        budget_cny: float = 1.5,
        messages: list[dict[str, Any]] | None = None,
        attachment_ids: list[str] | None = None,
    ) -> dict[str, Any]:
        sid = f"s-{secrets.token_hex(5)}"
        now = _utc()
        clean_q = question.strip()
        auto_title = (title or "").strip() or (clean_q[:32] + ("…" if len(clean_q) > 32 else ""))
        init_msgs = messages if messages is not None else [
            {"id": f"m-{secrets.token_hex(4)}", "role": "user", "content": clean_q, "created_utc": now}
        ]
        atts = list(attachment_ids or [])
        with closing(sqlite3.connect(self.db_path, timeout=15)) as db, db:
            db.execute(
                """INSERT INTO sessions
                   (id, title, question, kind, linked_run_id, mode, harness, model, budget_cny, starred, archived, deleted, messages_json, attachments_json, created_utc, updated_utc)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 0, 0, 0, ?, ?, ?, ?)""",
                (
                    sid, auto_title, clean_q, kind, linked_run_id, mode, harness, model,
                    float(budget_cny), json.dumps(init_msgs, ensure_ascii=False), json.dumps(atts, ensure_ascii=False), now, now,
                ),
            )
        return self.get_session(sid)  # type: ignore[return-value]

    def update_session(
        self,
        session_id: str,
        *,
        title: str | None = None,
        starred: bool | None = None,
        archived: bool | None = None,
        question: str | None = None,
        linked_run_id: str | None = None,
        kind: str | None = None,
        attachment_ids: list[str] | None = None,
    ) -> dict[str, Any] | None:
        cur = self.get_session(session_id)
        if not cur:
            return None
        now = _utc()
        atts = list(attachment_ids) if attachment_ids is not None else cur.get("attachment_ids", [])
        with closing(sqlite3.connect(self.db_path, timeout=15)) as db, db:
            db.execute(
                """UPDATE sessions SET
                    title = ?, question = ?, kind = ?, linked_run_id = ?, starred = ?, archived = ?, attachments_json = ?, updated_utc = ?
                   WHERE id = ? AND deleted = 0""",
                (
                    title.strip() if title is not None else cur["title"],
                    question.strip() if question is not None else cur["question"],
                    kind if kind is not None else cur["kind"],
                    linked_run_id if linked_run_id is not None else cur["linked_run_id"],
                    int(starred) if starred is not None else int(cur["starred"]),
                    int(archived) if archived is not None else int(cur["archived"]),
                    json.dumps(atts, ensure_ascii=False),
                    now,
                    session_id,
                ),
            )
        return self.get_session(session_id)

    def append_message(self, session_id: str, *, role: str, content: str, meta: dict[str, Any] | None = None) -> dict[str, Any] | None:
        cur = self.get_session(session_id)
        if not cur:
            return None
        now = _utc()
        msgs = list(cur["messages"])
        msgs.append({
            "id": f"m-{secrets.token_hex(4)}",
            "role": role,
            "content": content,
            "meta": meta or {},
            "created_utc": now,
        })
        with closing(sqlite3.connect(self.db_path, timeout=15)) as db, db:
            db.execute(
                "UPDATE sessions SET messages_json = ?, updated_utc = ? WHERE id = ? AND deleted = 0",
                (json.dumps(msgs, ensure_ascii=False), now, session_id),
            )
        return self.get_session(session_id)

    def soft_delete_session(self, session_id: str) -> bool:
        """Soft-delete UI session ONLY; never touches any underlying research files or archives."""
        with closing(sqlite3.connect(self.db_path, timeout=15)) as db, db:
            cur = db.execute("UPDATE sessions SET deleted = 1, updated_utc = ? WHERE id = ? AND deleted = 0", (_utc(), session_id))
            return cur.rowcount > 0
