from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone

import aiosqlite


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class SearchRepository:
    def __init__(self, db_path):
        self.db_path = db_path

    async def create_search(self, query: str) -> dict:
        search_id = str(uuid.uuid4())
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                "INSERT INTO searches (id, query, status, created_at) VALUES (?, ?, ?, ?)",
                (search_id, query, "queued", _now()),
            )
            await db.commit()
        return {"id": search_id, "query": query, "status": "queued"}

    async def find_recent_in_progress(self, query: str, within_seconds: int = 30) -> dict | None:
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute(
                """
                SELECT * FROM searches
                WHERE lower(query) = lower(?)
                  AND status IN ('queued', 'researching', 'synthesizing')
                  AND datetime(created_at) >= datetime('now', ?)
                ORDER BY created_at DESC LIMIT 1
                """,
                (query, f"-{within_seconds} seconds"),
            )
            row = await cursor.fetchone()
            return dict(row) if row else None

    async def update_status(self, search_id: str, status: str, error_message: str | None = None) -> None:
        completed_at = _now() if status in {"complete", "failed"} else None
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                "UPDATE searches SET status = ?, error_message = ?, completed_at = COALESCE(?, completed_at) WHERE id = ?",
                (status, error_message, completed_at, search_id),
            )
            await db.commit()

    async def get_search(self, search_id: str) -> dict | None:
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute("SELECT * FROM searches WHERE id = ?", (search_id,))
            row = await cursor.fetchone()
            return dict(row) if row else None

    async def append_event(self, search_id: str, event_type: str, payload: dict) -> int:
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute(
                "INSERT INTO job_events (search_id, event_type, payload_json, created_at) VALUES (?, ?, ?, ?)",
                (search_id, event_type, json.dumps(payload), _now()),
            )
            await db.commit()
            return cursor.lastrowid

    async def list_events(self, search_id: str, after_id: int = 0) -> list[dict]:
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute(
                "SELECT * FROM job_events WHERE search_id = ? AND id > ? ORDER BY id ASC",
                (search_id, after_id),
            )
            rows = await cursor.fetchall()
            result = []
            for row in rows:
                item = dict(row)
                item["payload"] = json.loads(item.pop("payload_json"))
                result.append(item)
            return result

    async def save_brief(self, search_id: str, markdown: str, raw_path: str | None = None, html_path: str | None = None) -> dict:
        brief_id = str(uuid.uuid4())
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                "INSERT INTO briefs (id, search_id, markdown, raw_path, html_path, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                (brief_id, search_id, markdown, raw_path, html_path, _now()),
            )
            await db.commit()
        return {"id": brief_id, "search_id": search_id, "markdown": markdown}

    async def get_brief(self, brief_id: str) -> dict | None:
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute(
                """
                SELECT b.*, s.query
                FROM briefs b
                JOIN searches s ON s.id = b.search_id
                WHERE b.id = ?
                """,
                (brief_id,),
            )
            row = await cursor.fetchone()
            return dict(row) if row else None

    async def get_brief_for_search(self, search_id: str) -> dict | None:
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute("SELECT * FROM briefs WHERE search_id = ?", (search_id,))
            row = await cursor.fetchone()
            return dict(row) if row else None
