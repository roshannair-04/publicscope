"""Local, single-user SQLite storage for completed reports and expiring article text."""
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
import sqlite3
import time
from uuid import uuid4

from app.schemas import AgentReportResponse


class ResearchStore:
    def __init__(self, database_path: str | Path) -> None:
        self.path = Path(database_path).expanduser()

    @contextmanager
    def connection(self):
        self.path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        connection = sqlite3.connect(self.path, timeout=5)
        try:
            connection.row_factory = sqlite3.Row
            connection.executescript("""
                CREATE TABLE IF NOT EXISTS investigations (
                    id TEXT PRIMARY KEY, created_at TEXT NOT NULL, query TEXT NOT NULL,
                    mode TEXT NOT NULL, coverage TEXT NOT NULL, claim_count INTEGER NOT NULL,
                    report_json TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS investigations_created ON investigations(created_at DESC);
                CREATE TABLE IF NOT EXISTS article_cache (
                    source_url TEXT PRIMARY KEY, article_url TEXT NOT NULL,
                    article_text TEXT NOT NULL, fetched_at REAL NOT NULL
                );
            """)
            with connection:
                yield connection
        finally:
            connection.close()

    def save_report(self, report: AgentReportResponse) -> AgentReportResponse:
        saved = report.model_copy(update={"investigation_id": str(uuid4()),
                                           "created_at": datetime.now(timezone.utc).isoformat()})
        with self.connection() as db:
            db.execute("INSERT INTO investigations VALUES (?, ?, ?, ?, ?, ?, ?)", (
                saved.investigation_id, saved.created_at, saved.query, saved.mode,
                saved.report.coverage, len(saved.claims), saved.model_dump_json(),
            ))
        return saved

    def list_reports(self, limit: int = 50) -> list[dict]:
        with self.connection() as db:
            return [dict(row) for row in db.execute(
                "SELECT id, created_at, query, mode, coverage, claim_count FROM investigations ORDER BY created_at DESC LIMIT ?", (limit,)
            )]

    def get_report(self, report_id: str) -> AgentReportResponse | None:
        with self.connection() as db:
            row = db.execute("SELECT report_json FROM investigations WHERE id = ?", (report_id,)).fetchone()
        return AgentReportResponse.model_validate_json(row[0]) if row else None

    def get_article(self, source_url: str, ttl_seconds: int) -> tuple[str, str] | None:
        if ttl_seconds <= 0:
            return None
        with self.connection() as db:
            row = db.execute("SELECT article_url, article_text FROM article_cache WHERE source_url = ? AND fetched_at >= ?", (source_url, time.time() - ttl_seconds)).fetchone()
        return (row[0], row[1]) if row else None

    def put_article(self, source_url: str, article_url: str, article_text: str, ttl_seconds: int) -> None:
        if ttl_seconds <= 0:
            return
        now = time.time()
        with self.connection() as db:
            db.execute("DELETE FROM article_cache WHERE fetched_at < ?", (now - ttl_seconds,))
            db.execute("INSERT OR REPLACE INTO article_cache VALUES (?, ?, ?, ?)", (source_url, article_url, article_text[:100_000], now))
            db.execute("DELETE FROM article_cache WHERE source_url IN (SELECT source_url FROM article_cache ORDER BY fetched_at DESC LIMIT -1 OFFSET 256)")
