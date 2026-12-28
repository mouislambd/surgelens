import json
import os
import sqlite3
from contextlib import closing, contextmanager
from pathlib import Path
from typing import Any, Iterator


DEFAULT_DATABASE_PATH = Path(__file__).resolve().parent.parent / "surgelens.db"


class AuditDatabase:
    def __init__(self, path: str | Path | None = None):
        configured_path = path or os.environ.get(
            "SURGELENS_DB_PATH",
            str(DEFAULT_DATABASE_PATH),
        )
        self.path = str(configured_path)

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.path, timeout=10)
        connection.row_factory = sqlite3.Row
        return connection

    @contextmanager
    def _connection(self) -> Iterator[sqlite3.Connection]:
        with closing(self._connect()) as connection:
            with connection:
                yield connection

    def initialize(self) -> None:
        with self._connection() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS audit_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    endpoint TEXT NOT NULL CHECK (endpoint IN ('/calculate', '/compare')),
                    active_strategy TEXT NOT NULL,
                    shadow_strategy TEXT,
                    usage_count REAL NOT NULL,
                    base_price REAL NOT NULL,
                    active_amount REAL NOT NULL,
                    shadow_amount REAL,
                    diff REAL,
                    breakdown_json TEXT NOT NULL,
                    created_at TEXT NOT NULL DEFAULT (
                        strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
                    )
                )
                """
            )

    def add_audit_log(
        self,
        *,
        endpoint: str,
        active_strategy: str,
        shadow_strategy: str | None,
        usage_count: float,
        base_price: float,
        active_amount: float,
        shadow_amount: float | None,
        diff: float | None,
        breakdown: dict[str, Any],
    ) -> None:
        with self._connection() as connection:
            connection.execute(
                """
                INSERT INTO audit_logs (
                    endpoint, active_strategy, shadow_strategy,
                    usage_count, base_price, active_amount, shadow_amount,
                    diff, breakdown_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    endpoint,
                    active_strategy,
                    shadow_strategy,
                    usage_count,
                    base_price,
                    active_amount,
                    shadow_amount,
                    diff,
                    json.dumps(breakdown),
                ),
            )

    def recent_audit_logs(self, limit: int = 20) -> list[dict[str, Any]]:
        with self._connection() as connection:
            rows = connection.execute(
                """
                SELECT id, endpoint, active_strategy, shadow_strategy,
                       usage_count, base_price, active_amount, shadow_amount,
                       diff, breakdown_json, created_at
                FROM audit_logs
                ORDER BY id DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
        return [dict(row) for row in rows]
