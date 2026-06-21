from fastapi.testclient import TestClient

from app.main import create_app


def test_health_reports_engine_and_llm(monkeypatch, tmp_path):
    engine_script = tmp_path / "engine" / "skills" / "last30days" / "scripts" / "last30days.py"
    engine_script.parent.mkdir(parents=True)
    engine_script.write_text("# stub\n", encoding="utf-8")
    monkeypatch.setenv("REPO_ROOT", str(tmp_path))
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    client = TestClient(create_app())
    response = client.get("/api/health")
    assert response.status_code == 200
    body = response.json()
    assert body["engineAvailable"] is True
    assert body["llmConfigured"] is True
