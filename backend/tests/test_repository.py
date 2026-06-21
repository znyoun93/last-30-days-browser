import pytest

from app.db import init_db
from app.repository import SearchRepository


@pytest.mark.asyncio
async def test_create_search_and_events(tmp_path, monkeypatch):
    db_path = tmp_path / "test.db"
    monkeypatch.setenv("REPO_ROOT", str(tmp_path))
    await init_db(db_path)
    repo = SearchRepository(db_path)
    search = await repo.create_search("OpenClaw")
    assert search["status"] == "queued"
    await repo.append_event(search["id"], "source_started", {"source": "reddit"})
    events = await repo.list_events(search["id"])
    assert len(events) == 1
    assert events[0]["event_type"] == "source_started"
