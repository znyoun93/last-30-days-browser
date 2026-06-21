from pathlib import Path

from app.config import Settings


def test_settings_resolves_engine_script(tmp_path, monkeypatch):
    repo_root = tmp_path
    engine_script = repo_root / "engine" / "skills" / "last30days" / "scripts" / "last30days.py"
    engine_script.parent.mkdir(parents=True)
    engine_script.write_text("# stub\n", encoding="utf-8")
    monkeypatch.setenv("REPO_ROOT", str(repo_root))
    settings = Settings()
    assert settings.engine_script == engine_script
    assert settings.data_dir == repo_root / "data"
