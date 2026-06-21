from unittest.mock import AsyncMock, patch

import pytest

from app.config import get_settings
from app.db import init_db
from app.jobs.runner import JobRunner
from app.repository import SearchRepository


@pytest.mark.asyncio
async def test_job_runner_completes_happy_path(tmp_path, monkeypatch):
    monkeypatch.setenv("REPO_ROOT", str(tmp_path))
    get_settings.cache_clear()
    settings = get_settings()
    await init_db(settings.db_path)
    repo = SearchRepository(settings.db_path)
    search = await repo.create_search("OpenClaw")

    runner = JobRunner(settings, repo)
    with patch.object(runner, "_run_engine_with_id", AsyncMock(return_value=("compact", None, "# raw"))), \
         patch.object(runner, "_run_synthesis_with_retry", AsyncMock(return_value="🌐 last30days\n\nWhat I learned:\nDone")):
        await runner.run_search(search["id"])

    updated = await repo.get_search(search["id"])
    assert updated["status"] == "complete"
    brief = await repo.get_brief_for_search(search["id"])
    assert brief is not None
