from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


class Database:
    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.db_path, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()

    def _init_schema(self) -> None:
        with self.connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS projects (
                    project_id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    client_name TEXT NOT NULL,
                    template_type TEXT NOT NULL,
                    access_code TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    spec_hash TEXT NOT NULL,
                    slots_json TEXT NOT NULL,
                    submissions_json TEXT NOT NULL,
                    rejections_json TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS orders (
                    order_no TEXT PRIMARY KEY,
                    project_id TEXT NOT NULL,
                    spec_hash TEXT NOT NULL,
                    plan_type TEXT NOT NULL,
                    amount_fen INTEGER NOT NULL,
                    status TEXT NOT NULL,
                    provider TEXT NOT NULL,
                    short_code TEXT NOT NULL,
                    payment_short_link TEXT NOT NULL,
                    payment_proof TEXT,
                    trade_no TEXT,
                    created_at TEXT NOT NULL,
                    paid_at TEXT,
                    expires_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS payment_events (
                    event_id TEXT PRIMARY KEY,
                    order_no TEXT NOT NULL,
                    provider TEXT NOT NULL,
                    raw_payload TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                """
            )

    def save_project(self, data: dict[str, Any]) -> None:
        with self.connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO projects (
                    project_id, title, client_name, template_type, access_code,
                    created_at, spec_hash, slots_json, submissions_json, rejections_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    data["project_id"],
                    data["title"],
                    data["client_name"],
                    data["template_type"],
                    data["access_code"],
                    data["created_at"],
                    data["spec_hash"],
                    json.dumps(data["slots"], ensure_ascii=False),
                    json.dumps(data["submissions"], ensure_ascii=False),
                    json.dumps(data["rejection_history"], ensure_ascii=False),
                ),
            )

    def get_project(self, project_id: str) -> dict[str, Any] | None:
        with self.connect() as conn:
            row = conn.execute(
                "SELECT * FROM projects WHERE project_id = ?", (project_id,)
            ).fetchone()
            if not row:
                return None
            return {
                "project_id": row["project_id"],
                "title": row["title"],
                "client_name": row["client_name"],
                "template_type": row["template_type"],
                "access_code": row["access_code"],
                "created_at": row["created_at"],
                "spec_hash": row["spec_hash"],
                "slots": json.loads(row["slots_json"]),
                "submissions": json.loads(row["submissions_json"]),
                "rejection_history": json.loads(row["rejections_json"]),
            }

    def create_order(self, order: dict[str, Any]) -> None:
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO orders (
                    order_no, project_id, spec_hash, plan_type, amount_fen,
                    status, provider, short_code, payment_short_link,
                    payment_proof, trade_no, created_at, paid_at, expires_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    order["order_no"],
                    order["project_id"],
                    order["spec_hash"],
                    order["plan_type"],
                    order["amount_fen"],
                    order["status"],
                    order["provider"],
                    order["short_code"],
                    order["payment_short_link"],
                    order.get("payment_proof"),
                    order.get("trade_no"),
                    order["created_at"],
                    order.get("paid_at"),
                    order["expires_at"],
                ),
            )

    def get_order(self, order_no: str) -> dict[str, Any] | None:
        with self.connect() as conn:
            row = conn.execute(
                "SELECT * FROM orders WHERE order_no = ?", (order_no,)
            ).fetchone()
            return dict(row) if row else None

    def get_order_by_short_code(self, short_code: str) -> dict[str, Any] | None:
        with self.connect() as conn:
            row = conn.execute(
                "SELECT * FROM orders WHERE short_code = ? ORDER BY created_at DESC LIMIT 1",
                (short_code,),
            ).fetchone()
            return dict(row) if row else None

    def get_latest_pending_order(
        self, project_id: str, spec_hash: str, plan_type: str
    ) -> dict[str, Any] | None:
        with self.connect() as conn:
            row = conn.execute(
                """
                SELECT * FROM orders
                WHERE project_id = ? AND spec_hash = ? AND plan_type = ? AND status = 'pending'
                ORDER BY created_at DESC LIMIT 1
                """,
                (project_id, spec_hash, plan_type),
            ).fetchone()
            return dict(row) if row else None

    def get_paid_order_for_project(
        self, project_id: str, spec_hash: str | None = None
    ) -> dict[str, Any] | None:
        with self.connect() as conn:
            if spec_hash:
                row = conn.execute(
                    """
                    SELECT * FROM orders
                    WHERE project_id = ? AND spec_hash = ? AND status = 'paid'
                    ORDER BY paid_at DESC LIMIT 1
                    """,
                    (project_id, spec_hash),
                ).fetchone()
                if row:
                    return dict(row)
            row = conn.execute(
                """
                SELECT * FROM orders
                WHERE project_id = ? AND plan_type = 'studio_pass' AND status = 'paid'
                ORDER BY paid_at DESC LIMIT 1
                """,
                (project_id,),
            ).fetchone()
            return dict(row) if row else None

    def mark_order_paid(
        self,
        *,
        order_no: str,
        trade_no: str,
        payment_proof: str,
        event_id: str,
        provider: str,
        raw_payload: dict[str, Any],
    ) -> tuple[bool, dict[str, Any] | None]:
        with self.connect() as conn:
            existing = conn.execute(
                "SELECT * FROM orders WHERE order_no = ?", (order_no,)
            ).fetchone()
            if not existing:
                return False, None
            if existing["status"] == "paid":
                return False, dict(existing)

            paid_at = utc_now_iso()
            conn.execute(
                """
                UPDATE orders
                SET status = 'paid', trade_no = ?, payment_proof = ?, paid_at = ?
                WHERE order_no = ? AND status != 'paid'
                """,
                (trade_no, payment_proof, paid_at, order_no),
            )
            conn.execute(
                """
                INSERT OR IGNORE INTO payment_events (
                    event_id, order_no, provider, raw_payload, created_at
                ) VALUES (?, ?, ?, ?, ?)
                """,
                (
                    event_id,
                    order_no,
                    provider,
                    json.dumps(raw_payload, ensure_ascii=False),
                    paid_at,
                ),
            )
            updated = conn.execute(
                "SELECT * FROM orders WHERE order_no = ?", (order_no,)
            ).fetchone()
            return True, dict(updated) if updated else None
