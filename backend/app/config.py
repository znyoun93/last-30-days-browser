from __future__ import annotations

import os
import shutil
import sys
from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    repo_root: Path = Path(__file__).resolve().parents[2]
    data_dir: Path | None = None
    llm_provider: str = "openai"
    llm_model: str = "gpt-4.1-mini"
    llm_api_key: str | None = None
    engine_timeout_seconds: int = 600
    cors_origins: list[str] = ["http://localhost:3000"]

    def model_post_init(self, __context) -> None:
        if os.getenv("REPO_ROOT"):
            object.__setattr__(self, "repo_root", Path(os.environ["REPO_ROOT"]))
        if self.data_dir is None:
            object.__setattr__(self, "data_dir", self.repo_root / "data")

    @property
    def engine_script(self) -> Path:
        return (
            self.repo_root
            / "engine"
            / "skills"
            / "last30days"
            / "scripts"
            / "last30days.py"
        )

    @property
    def briefs_dir(self) -> Path:
        return self.data_dir / "briefs"

    @property
    def db_path(self) -> Path:
        return self.data_dir / "app.db"

    @property
    def logs_dir(self) -> Path:
        return self.data_dir / "logs"

    def ensure_dirs(self) -> None:
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.briefs_dir.mkdir(parents=True, exist_ok=True)
        self.logs_dir.mkdir(parents=True, exist_ok=True)

    def python_executable(self) -> str:
        return sys.executable

    def engine_available(self) -> bool:
        return self.engine_script.is_file()

    def llm_configured(self) -> bool:
        return bool(self.llm_api_key or os.getenv("LAST30DAYS_LLM_API_KEY") or os.getenv("OPENAI_API_KEY") or os.getenv("ANTHROPIC_API_KEY"))

    def resolved_llm_api_key(self) -> str | None:
        return self.llm_api_key or os.getenv("LAST30DAYS_LLM_API_KEY") or os.getenv("OPENAI_API_KEY") or os.getenv("ANTHROPIC_API_KEY")

    def load_last30days_env(self) -> None:
        env_file = Path.home() / ".config" / "last30days" / ".env"
        if env_file.is_file():
            for line in env_file.read_text(encoding="utf-8").splitlines():
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                key, _, value = line.partition("=")
                os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    if os.getenv("REPO_ROOT"):
        object.__setattr__(settings, "repo_root", Path(os.environ["REPO_ROOT"]))
    settings.ensure_dirs()
    settings.load_last30days_env()
    return settings
