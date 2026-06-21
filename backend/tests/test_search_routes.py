from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient

from app.config import get_settings
from app.main import create_app


def test_create_search_returns_job_id(monkeypatch, tmp_path):
    engine_script = tmp_path / "engine" / "skills" / "last30days" / "scripts" / "last30days.py"
    engine_script.parent.mkdir(parents=True)
    engine_script.write_text("# stub\n", encoding="utf-8")
    monkeypatch.setenv("REPO_ROOT", str(tmp_path))
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    get_settings.cache_clear()
    with TestClient(create_app()) as client:
        with patch("app.routes.search.JobRunner.run_search", new_callable=AsyncMock):
            response = client.post("/api/search", json={"query": "OpenClaw"})
    assert response.status_code == 200
    assert "jobId" in response.json()
