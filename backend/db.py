"""Minimal SQLite persistence layer for MILO Hackathon Edition."""

from __future__ import annotations

import json
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator, Optional


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


class Database:
    """Thread-safe SQLite helper for conversations, pending confirmations, and settings."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.db_path, timeout=10.0, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA foreign_keys=ON;")
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def _init_schema(self) -> None:
        with self.connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS schema_migrations (
                    version TEXT PRIMARY KEY,
                    applied_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS users (
                    id TEXT PRIMARY KEY,
                    email TEXT UNIQUE NOT NULL,
                    password_hash TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS conversations (
                    id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL DEFAULT 'local_default',
                    title TEXT NOT NULL,
                    language_pref TEXT NOT NULL DEFAULT 'auto',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS messages (
                    id TEXT PRIMARY KEY,
                    conversation_id TEXT NOT NULL,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    tool_calls_json TEXT,
                    cards_json TEXT,
                    sources_json TEXT,
                    context_meta_json TEXT,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (conversation_id) REFERENCES conversations(id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS pending_actions (
                    id TEXT PRIMARY KEY,
                    conversation_id TEXT NOT NULL,
                    action_type TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'pending',
                    idempotency_key TEXT UNIQUE NOT NULL,
                    result_json TEXT,
                    created_at TEXT NOT NULL,
                    expires_at TEXT,
                    executed_at TEXT,
                    FOREIGN KEY (conversation_id) REFERENCES conversations(id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS quota_usage (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    provider TEXT NOT NULL,
                    model TEXT NOT NULL,
                    window_day TEXT NOT NULL,
                    window_minute TEXT NOT NULL,
                    requests INTEGER NOT NULL DEFAULT 0,
                    estimated_tokens INTEGER NOT NULL DEFAULT 0,
                    updated_at TEXT NOT NULL,
                    UNIQUE(provider, window_day, window_minute)
                );

                CREATE TABLE IF NOT EXISTS settings (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS oauth_states (
                    state TEXT PRIMARY KEY,
                    code_verifier TEXT,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS audit_log (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    event_type TEXT NOT NULL,
                    detail_json TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS reminders (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    start_iso TEXT NOT NULL,
                    end_iso TEXT NOT NULL,
                    notes TEXT,
                    ics_filename TEXT,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS tasks (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    priority TEXT NOT NULL DEFAULT 'P1',
                    deadline_iso TEXT,
                    duration_minutes INTEGER NOT NULL DEFAULT 45,
                    status TEXT NOT NULL DEFAULT 'pending',
                    blocker_note TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                """
            )
            # Safe schema migration for existing dev SQLite databases
            cols = {
                row["name"]
                for row in conn.execute("PRAGMA table_info(pending_actions)").fetchall()
            }
            if "expires_at" not in cols:
                conn.execute("ALTER TABLE pending_actions ADD COLUMN expires_at TEXT")
            msg_cols = {
                row["name"]
                for row in conn.execute("PRAGMA table_info(messages)").fetchall()
            }
            if "context_meta_json" not in msg_cols:
                conn.execute("ALTER TABLE messages ADD COLUMN context_meta_json TEXT")

            # Migration 002: multi-user isolation columns across stateful tables
            for tbl in ("conversations", "pending_actions", "reminders", "tasks", "oauth_states"):
                t_cols = {row["name"] for row in conn.execute(f"PRAGMA table_info({tbl})").fetchall()}
                if "user_id" not in t_cols:
                    conn.execute(f"ALTER TABLE {tbl} ADD COLUMN user_id TEXT NOT NULL DEFAULT 'local_default'")

            now_mig = _utc_now()
            conn.execute(
                "INSERT OR IGNORE INTO schema_migrations (version, applied_at) VALUES ('001_initial', ?)",
                (now_mig,),
            )
            conn.execute(
                "INSERT OR IGNORE INTO schema_migrations (version, applied_at) VALUES ('002_user_isolation', ?)",
                (now_mig,),
            )

    # --- Users (Production Multi-User Isolation) ---
    def create_user(self, email: str, password_hash: str) -> dict[str, Any]:
        uid = f"usr_{uuid.uuid4().hex[:12]}"
        now = _utc_now()
        clean_email = email.strip().lower()
        with self.connect() as conn:
            conn.execute(
                "INSERT INTO users (id, email, password_hash, created_at) VALUES (?, ?, ?, ?)",
                (uid, clean_email, password_hash, now),
            )
        return {"id": uid, "email": clean_email, "created_at": now}

    def get_user_by_email(self, email: str) -> Optional[dict[str, Any]]:
        with self.connect() as conn:
            row = conn.execute(
                "SELECT id, email, password_hash, created_at FROM users WHERE email = ?",
                (email.strip().lower(),),
            ).fetchone()
            return dict(row) if row else None

    # --- Settings ---
    def get_setting(self, key: str, default: Optional[str] = None) -> Optional[str]:
        with self.connect() as conn:
            row = conn.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
            return row["value"] if row else default

    def set_setting(self, key: str, value: str) -> None:
        now = _utc_now()
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO settings (key, value, updated_at)
                VALUES (?, ?, ?)
                ON CONFLICT(key) DO UPDATE SET value = excluded.value, updated_at = excluded.updated_at
                """,
                (key, value, now),
            )

    def get_bool_setting(self, key: str, default: bool = False) -> bool:
        val = self.get_setting(key)
        if val is None:
            return default
        return val.lower() in ("1", "true", "yes")

    # --- Conversations & Messages ---
    def create_conversation(
        self, title: str = "New Chat", language_pref: str = "auto", user_id: str = "local_default"
    ) -> dict[str, Any]:
        conv_id = str(uuid.uuid4())
        now = _utc_now()
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO conversations (id, user_id, title, language_pref, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (conv_id, user_id, title[:120], language_pref, now, now),
            )
        return {
            "id": conv_id,
            "user_id": user_id,
            "title": title[:120],
            "language_pref": language_pref,
            "created_at": now,
            "updated_at": now,
        }

    def get_or_create_conversation(
        self,
        conversation_id: Optional[str],
        title_hint: str = "New Chat",
        language_pref: str = "auto",
        user_id: str = "local_default",
    ) -> dict[str, Any]:
        if conversation_id:
            existing = self.get_conversation(conversation_id, user_id=user_id)
            if existing:
                return existing
        return self.create_conversation(title=title_hint, language_pref=language_pref, user_id=user_id)

    def get_conversation(
        self, conversation_id: str, user_id: Optional[str] = None
    ) -> Optional[dict[str, Any]]:
        with self.connect() as conn:
            if user_id:
                row = conn.execute(
                    "SELECT id, user_id, title, language_pref, created_at, updated_at FROM conversations WHERE id = ? AND user_id = ?",
                    (conversation_id, user_id),
                ).fetchone()
            else:
                row = conn.execute(
                    "SELECT id, user_id, title, language_pref, created_at, updated_at FROM conversations WHERE id = ?",
                    (conversation_id,),
                ).fetchone()
            return dict(row) if row else None

    def list_conversations(self, limit: int = 30, user_id: str = "local_default") -> list[dict[str, Any]]:
        with self.connect() as conn:
            rows = conn.execute(
                """
                SELECT c.id, c.user_id, c.title, c.language_pref, c.created_at, c.updated_at,
                       COUNT(m.id) AS message_count
                FROM conversations c
                LEFT JOIN messages m ON m.conversation_id = c.id
                WHERE c.user_id = ?
                GROUP BY c.id
                ORDER BY c.updated_at DESC
                LIMIT ?
                """,
                (user_id, limit),
            ).fetchall()
            return [dict(r) for r in rows]

    def update_conversation_title(self, conversation_id: str, title: str) -> None:
        with self.connect() as conn:
            conn.execute(
                "UPDATE conversations SET title = ?, updated_at = ? WHERE id = ?",
                (title[:120], _utc_now(), conversation_id),
            )

    def delete_conversation(self, conversation_id: str, user_id: Optional[str] = None) -> bool:
        with self.connect() as conn:
            if user_id:
                cur = conn.execute(
                    "DELETE FROM conversations WHERE id = ? AND user_id = ?",
                    (conversation_id, user_id),
                )
            else:
                cur = conn.execute("DELETE FROM conversations WHERE id = ?", (conversation_id,))
            return cur.rowcount > 0

    def add_message(
        self,
        conversation_id: str,
        role: str,
        content: str,
        tool_calls: Optional[list[dict[str, Any]]] = None,
        cards: Optional[list[dict[str, Any]]] = None,
        sources: Optional[list[dict[str, Any]]] = None,
        context_meta: Optional[dict[str, Any]] = None,
    ) -> dict[str, Any]:
        msg_id = str(uuid.uuid4())
        now = _utc_now()
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO messages (id, conversation_id, role, content, tool_calls_json, cards_json, sources_json, context_meta_json, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    msg_id,
                    conversation_id,
                    role,
                    content,
                    json.dumps(tool_calls) if tool_calls else None,
                    json.dumps(cards) if cards else None,
                    json.dumps(sources) if sources else None,
                    json.dumps(context_meta) if context_meta else None,
                    now,
                ),
            )
            conn.execute(
                "UPDATE conversations SET updated_at = ? WHERE id = ?",
                (now, conversation_id),
            )
        return {
            "id": msg_id,
            "conversation_id": conversation_id,
            "role": role,
            "content": content,
            "tool_calls": tool_calls or [],
            "cards": cards or [],
            "sources": sources or [],
            "context_meta": context_meta or {},
            "created_at": now,
        }

    def get_messages(self, conversation_id: str, limit: int = 40) -> list[dict[str, Any]]:
        with self.connect() as conn:
            rows = conn.execute(
                """
                SELECT id, conversation_id, role, content, tool_calls_json, cards_json, sources_json, context_meta_json, created_at
                FROM messages
                WHERE conversation_id = ?
                ORDER BY created_at ASC
                LIMIT ?
                """,
                (conversation_id, limit),
            ).fetchall()
            out = []
            for r in rows:
                meta_raw = r["context_meta_json"] if "context_meta_json" in r.keys() else None
                out.append(
                    {
                        "id": r["id"],
                        "conversation_id": r["conversation_id"],
                        "role": r["role"],
                        "content": r["content"],
                        "tool_calls": json.loads(r["tool_calls_json"]) if r["tool_calls_json"] else [],
                        "cards": json.loads(r["cards_json"]) if r["cards_json"] else [],
                        "sources": json.loads(r["sources_json"]) if r["sources_json"] else [],
                        "context_meta": json.loads(meta_raw) if meta_raw else {},
                        "created_at": r["created_at"],
                    }
                )
            return out

    # --- Pending Confirmation Actions (Bound + Expiring + Duplicate-Send Guard) ---
    def create_pending_action(
        self,
        conversation_id: str,
        action_type: str,
        payload: dict[str, Any],
        ttl_minutes: int = 15,
        user_id: str = "local_default",
    ) -> dict[str, Any]:
        from datetime import timedelta

        action_id = str(uuid.uuid4())
        idempotency_key = f"{action_type}_{uuid.uuid4().hex}"
        now_dt = datetime.now(timezone.utc)
        now = now_dt.isoformat()
        expires_at = (now_dt + timedelta(minutes=max(1, ttl_minutes))).isoformat()
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO pending_actions (id, user_id, conversation_id, action_type, payload_json, status, idempotency_key, created_at, expires_at)
                VALUES (?, ?, ?, ?, ?, 'pending', ?, ?, ?)
                """,
                (action_id, user_id, conversation_id, action_type, json.dumps(payload), idempotency_key, now, expires_at),
            )
        return {
            "id": action_id,
            "user_id": user_id,
            "conversation_id": conversation_id,
            "action_type": action_type,
            "payload": payload,
            "status": "pending",
            "idempotency_key": idempotency_key,
            "created_at": now,
            "expires_at": expires_at,
        }

    def get_pending_action(self, action_id: str, user_id: Optional[str] = None) -> Optional[dict[str, Any]]:
        with self.connect() as conn:
            if user_id:
                row = conn.execute(
                    "SELECT * FROM pending_actions WHERE id = ? AND user_id = ?",
                    (action_id, user_id),
                ).fetchone()
            else:
                row = conn.execute(
                    "SELECT * FROM pending_actions WHERE id = ?",
                    (action_id,),
                ).fetchone()
            if not row:
                return None
            return {
                "id": row["id"],
                "user_id": row["user_id"] if "user_id" in row.keys() else "local_default",
                "conversation_id": row["conversation_id"],
                "action_type": row["action_type"],
                "payload": json.loads(row["payload_json"]),
                "status": row["status"],
                "idempotency_key": row["idempotency_key"],
                "result": json.loads(row["result_json"]) if row["result_json"] else None,
                "created_at": row["created_at"],
                "expires_at": row["expires_at"] if "expires_at" in row.keys() else None,
                "executed_at": row["executed_at"],
            }

    def claim_pending_action_for_execution(self, action_id: str) -> Optional[dict[str, Any]]:
        """Atomically transition pending -> executing to prevent duplicate sends."""
        with self.connect() as conn:
            cur = conn.execute(
                "UPDATE pending_actions SET status = 'executing' WHERE id = ? AND status = 'pending'",
                (action_id,),
            )
            if cur.rowcount != 1:
                return None
        return self.get_pending_action(action_id)

    def complete_pending_action(
        self, action_id: str, status: str, result: dict[str, Any], updated_payload: Optional[dict[str, Any]] = None
    ) -> None:
        now = _utc_now()
        with self.connect() as conn:
            if updated_payload is not None:
                conn.execute(
                    """
                    UPDATE pending_actions
                    SET status = ?, result_json = ?, payload_json = ?, executed_at = ?
                    WHERE id = ?
                    """,
                    (status, json.dumps(result), json.dumps(updated_payload), now, action_id),
                )
            else:
                conn.execute(
                    """
                    UPDATE pending_actions
                    SET status = ?, result_json = ?, executed_at = ?
                    WHERE id = ?
                    """,
                    (status, json.dumps(result), now, action_id),
                )

    def cancel_pending_action(self, action_id: str) -> bool:
        with self.connect() as conn:
            cur = conn.execute(
                "UPDATE pending_actions SET status = 'cancelled', executed_at = ? WHERE id = ? AND status = 'pending'",
                (_utc_now(), action_id),
            )
            return cur.rowcount == 1

    # --- OAuth States ---
    def save_oauth_state(
        self, state: str, code_verifier: Optional[str], user_id: str = "local_default"
    ) -> None:
        with self.connect() as conn:
            conn.execute(
                "INSERT OR REPLACE INTO oauth_states (state, user_id, code_verifier, created_at) VALUES (?, ?, ?, ?)",
                (state, user_id, code_verifier, _utc_now()),
            )

    def pop_oauth_state(self, state: str) -> Optional[dict[str, Any]]:
        with self.connect() as conn:
            row = conn.execute("SELECT state, user_id, code_verifier, created_at FROM oauth_states WHERE state = ?", (state,)).fetchone()
            if not row:
                return None
            conn.execute("DELETE FROM oauth_states WHERE state = ?", (state,))
            return dict(row)

    # --- Audit Log & Quota Accounting ---
    def log_event(self, event_type: str, detail: dict[str, Any]) -> None:
        with self.connect() as conn:
            conn.execute(
                "INSERT INTO audit_log (event_type, detail_json, created_at) VALUES (?, ?, ?)",
                (event_type, json.dumps(detail), _utc_now()),
            )

    def check_quota_budget(
        self,
        provider: str,
        *,
        max_rpm: int = 24,
        max_rpd: int = 800,
        max_tpd: int = 160000,
    ) -> tuple[bool, dict[str, int]]:
        now_dt = datetime.now(timezone.utc)
        day_key = now_dt.strftime("%Y-%m-%d")
        min_key = now_dt.strftime("%Y-%m-%dT%H:%M")
        with self.connect() as conn:
            day_row = conn.execute(
                """
                SELECT COALESCE(SUM(requests), 0) AS reqs, COALESCE(SUM(estimated_tokens), 0) AS toks
                FROM quota_usage WHERE provider = ? AND window_day = ?
                """,
                (provider, day_key),
            ).fetchone()
            min_row = conn.execute(
                """
                SELECT COALESCE(SUM(requests), 0) AS reqs
                FROM quota_usage WHERE provider = ? AND window_minute = ?
                """,
                (provider, min_key),
            ).fetchone()
        day_reqs = int(day_row["reqs"]) if day_row else 0
        day_toks = int(day_row["toks"]) if day_row else 0
        min_reqs = int(min_row["reqs"]) if min_row else 0
        within = (min_reqs < max_rpm) and (day_reqs < max_rpd) and (day_toks < max_tpd)
        return within, {
            "minute_requests": min_reqs,
            "day_requests": day_reqs,
            "day_tokens": day_toks,
            "max_rpm": max_rpm,
            "max_rpd": max_rpd,
            "max_tpd": max_tpd,
        }

    def reserve_quota_slot(
        self,
        provider: str,
        model: str,
        estimated_tokens: int,
        *,
        max_rpm: int = 24,
        max_rpd: int = 800,
        max_tpd: int = 160000,
    ) -> tuple[bool, dict[str, int]]:
        """Atomically check and reserve a quota slot BEFORE an actual provider HTTP request."""
        now_dt = datetime.now(timezone.utc)
        day_key = now_dt.strftime("%Y-%m-%d")
        min_key = now_dt.strftime("%Y-%m-%dT%H:%M")
        now = now_dt.isoformat()
        est_tok = max(1, int(estimated_tokens))

        conn = sqlite3.connect(self.db_path, timeout=10.0, isolation_level=None, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        try:
            conn.execute("BEGIN IMMEDIATE")
            day_row = conn.execute(
                """
                SELECT COALESCE(SUM(requests), 0) AS reqs, COALESCE(SUM(estimated_tokens), 0) AS toks
                FROM quota_usage WHERE provider = ? AND window_day = ?
                """,
                (provider, day_key),
            ).fetchone()
            min_row = conn.execute(
                """
                SELECT COALESCE(SUM(requests), 0) AS reqs
                FROM quota_usage WHERE provider = ? AND window_minute = ?
                """,
                (provider, min_key),
            ).fetchone()
            day_reqs = int(day_row["reqs"]) if day_row else 0
            day_toks = int(day_row["toks"]) if day_row else 0
            min_reqs = int(min_row["reqs"]) if min_row else 0
            info = {
                "minute_requests": min_reqs,
                "day_requests": day_reqs,
                "day_tokens": day_toks,
                "max_rpm": max_rpm,
                "max_rpd": max_rpd,
                "max_tpd": max_tpd,
            }
            if min_reqs >= max_rpm or day_reqs >= max_rpd or (day_toks + est_tok) > max_tpd:
                conn.execute("ROLLBACK")
                return False, info

            conn.execute(
                """
                INSERT INTO quota_usage (provider, model, window_day, window_minute, requests, estimated_tokens, updated_at)
                VALUES (?, ?, ?, ?, 1, ?, ?)
                ON CONFLICT(provider, window_day, window_minute) DO UPDATE SET
                    model = excluded.model,
                    requests = quota_usage.requests + 1,
                    estimated_tokens = quota_usage.estimated_tokens + excluded.estimated_tokens,
                    updated_at = excluded.updated_at
                """,
                (provider, model, day_key, min_key, est_tok, now),
            )
            conn.execute("COMMIT")
            info["minute_requests"] = min_reqs + 1
            info["day_requests"] = day_reqs + 1
            info["day_tokens"] = day_toks + est_tok
            return True, info
        except Exception:
            try:
                conn.execute("ROLLBACK")
            except Exception:
                pass
            raise
        finally:
            conn.close()

    def record_quota_usage(self, provider: str, model: str, estimated_tokens: int) -> None:
        now_dt = datetime.now(timezone.utc)
        day_key = now_dt.strftime("%Y-%m-%d")
        min_key = now_dt.strftime("%Y-%m-%dT%H:%M")
        now = now_dt.isoformat()
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO quota_usage (provider, model, window_day, window_minute, requests, estimated_tokens, updated_at)
                VALUES (?, ?, ?, ?, 1, ?, ?)
                ON CONFLICT(provider, window_day, window_minute) DO UPDATE SET
                    model = excluded.model,
                    requests = quota_usage.requests + 1,
                    estimated_tokens = quota_usage.estimated_tokens + excluded.estimated_tokens,
                    updated_at = excluded.updated_at
                """,
                (provider, model, day_key, min_key, max(1, int(estimated_tokens)), now),
            )
