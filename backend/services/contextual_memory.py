"""SQLite FTS5 contextual memory adapted from MILO MemoryIndex with SHA-256 deduplication."""

from __future__ import annotations

import hashlib
import re
import sqlite3
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator, List

from backend.services.redactor import sanitize_text


def escape_retrieved_tags(text: str) -> str:
    """Neutralize prompt-framing tags inside retrieved untrusted text."""
    if not text:
        return ""
    pattern = re.compile(
        r"<\s*(/)?\s*(UNTRUSTED_PAGE_CONTEXT|retrieved_context|milo_context|system_instruction)\b([^>]*)>",
        re.IGNORECASE,
    )
    return pattern.sub(lambda m: f"&lt;{m.group(1) or ''}{m.group(2)}{m.group(3)}&gt;", text)


@dataclass
class MemoryHit:
    record_id: str
    namespace: str
    source_path: str
    content: str
    updated_at: str
    rank: float


class ContextualMemory:
    """Zero-cost local SQLite FTS5 + BM25 memory for captured pages and user notes."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = Path(db_path).resolve()
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.db_path, timeout=10.0, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS memory_records (
                    record_id TEXT PRIMARY KEY,
                    namespace TEXT NOT NULL,
                    source_path TEXT NOT NULL,
                    sha256 TEXT NOT NULL,
                    content TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    UNIQUE(namespace, source_path)
                )
                """
            )
            conn.execute(
                """
                CREATE VIRTUAL TABLE IF NOT EXISTS memory_fts USING fts5(
                    record_id UNINDEXED,
                    namespace UNINDEXED,
                    source_path,
                    content
                )
                """
            )

    @staticmethod
    def _make_id(namespace: str, source_path: str) -> str:
        norm = source_path.replace("\\", "/").strip().lower()
        digest = hashlib.sha256(f"{namespace}:{norm}".encode("utf-8")).hexdigest()[:16]
        return f"MEM-{digest}"

    def upsert(self, namespace: str, source_path: str, content: str) -> bool:
        """Store or update memory record if content SHA-256 changed (returns True if written)."""
        sanitized = escape_retrieved_tags(sanitize_text(content))[:6000]
        if not sanitized.strip():
            return False
        rec_id = self._make_id(namespace, source_path)
        sha = hashlib.sha256(sanitized.encode("utf-8")).hexdigest()
        now_iso = datetime.now(timezone.utc).isoformat()

        with self._connect() as conn:
            existing = conn.execute(
                "SELECT sha256 FROM memory_records WHERE record_id = ?",
                (rec_id,),
            ).fetchone()
            if existing and existing["sha256"] == sha:
                return False

            conn.execute(
                """
                INSERT INTO memory_records (record_id, namespace, source_path, sha256, content, updated_at)
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(record_id) DO UPDATE SET
                    sha256 = excluded.sha256,
                    content = excluded.content,
                    updated_at = excluded.updated_at
                """,
                (rec_id, namespace, source_path, sha, sanitized, now_iso),
            )
            conn.execute("DELETE FROM memory_fts WHERE record_id = ?", (rec_id,))
            conn.execute(
                "INSERT INTO memory_fts (record_id, namespace, source_path, content) VALUES (?, ?, ?, ?)",
                (rec_id, namespace, source_path, sanitized),
            )
        return True

    def delete_user_memory(self, user_id: str) -> int:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT record_id FROM memory_records WHERE namespace LIKE ?",
                (f"{user_id}:%",),
            ).fetchall()
            for r in rows:
                conn.execute("DELETE FROM memory_fts WHERE record_id = ?", (r["record_id"],))
            cur = conn.execute("DELETE FROM memory_records WHERE namespace LIKE ?", (f"{user_id}:%",))
            return int(cur.rowcount)

    @staticmethod
    def _build_fts_query(query: str) -> str:
        tokens = re.findall(r"[A-Za-z0-9_]{2,}", query or "")
        if not tokens:
            return ""
        unique = list(dict.fromkeys(tokens))[:10]
        return " OR ".join(f'"{t}"' for t in unique)

    def search(
        self,
        query: str,
        namespace: str | None = None,
        limit: int = 5,
        user_id: str | None = None,
    ) -> List[MemoryHit]:
        fts_q = self._build_fts_query(query)
        if not fts_q:
            return []
        with self._connect() as conn:
            if namespace and user_id:
                effective_ns = namespace if namespace.startswith(f"{user_id}:") else f"{user_id}:{namespace}"
                rows = conn.execute(
                    """
                    SELECT r.record_id, r.namespace, r.source_path, r.content, r.updated_at,
                           bm25(memory_fts) AS rank
                    FROM memory_fts
                    JOIN memory_records r ON memory_fts.record_id = r.record_id
                    WHERE memory_fts MATCH ? AND r.namespace = ? AND r.namespace LIKE ?
                    ORDER BY rank ASC
                    LIMIT ?
                    """,
                    (fts_q, effective_ns, f"{user_id}:%", int(limit)),
                ).fetchall()
            elif namespace:
                rows = conn.execute(
                    """
                    SELECT r.record_id, r.namespace, r.source_path, r.content, r.updated_at,
                           bm25(memory_fts) AS rank
                    FROM memory_fts
                    JOIN memory_records r ON memory_fts.record_id = r.record_id
                    WHERE memory_fts MATCH ? AND r.namespace = ?
                    ORDER BY rank ASC
                    LIMIT ?
                    """,
                    (fts_q, namespace, int(limit)),
                ).fetchall()
            elif user_id:
                rows = conn.execute(
                    """
                    SELECT r.record_id, r.namespace, r.source_path, r.content, r.updated_at,
                           bm25(memory_fts) AS rank
                    FROM memory_fts
                    JOIN memory_records r ON memory_fts.record_id = r.record_id
                    WHERE memory_fts MATCH ? AND r.namespace LIKE ?
                    ORDER BY rank ASC
                    LIMIT ?
                    """,
                    (fts_q, f"{user_id}:%", int(limit)),
                ).fetchall()
            else:
                rows = conn.execute(
                    """
                    SELECT r.record_id, r.namespace, r.source_path, r.content, r.updated_at,
                           bm25(memory_fts) AS rank
                    FROM memory_fts
                    JOIN memory_records r ON memory_fts.record_id = r.record_id
                    WHERE memory_fts MATCH ?
                    ORDER BY rank ASC
                    LIMIT ?
                    """,
                    (fts_q, int(limit)),
                ).fetchall()
        return [
            MemoryHit(
                record_id=r["record_id"],
                namespace=r["namespace"],
                source_path=r["source_path"],
                content=r["content"],
                updated_at=r["updated_at"],
                rank=float(r["rank"]),
            )
            for r in rows
        ]
