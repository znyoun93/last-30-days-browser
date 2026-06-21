# Last 30 Days Browser — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a personal-first web app with a Perplexity-style dark UI that runs the last30days research engine and synthesizes full briefs via LLM.

**Architecture:** Next.js frontend talks to a FastAPI backend over REST + SSE. FastAPI spawns the vendored `last30days.py` engine as a subprocess, persists job state in SQLite, then calls an LLM to synthesize the brief. Config inherits source keys from `~/.config/last30days/.env`.

**Tech Stack:** Next.js 15 (App Router), Tailwind CSS, FastAPI, SQLite (aiosqlite), uv (Python), OpenAI or Anthropic SDK, git submodule for engine

**Spec:** `docs/superpowers/specs/2026-06-21-last30days-webapp-design.md`

---

## File Map

| Path | Responsibility |
|------|----------------|
| `engine/` | Git submodule → `mvanhorn/last30days-skill` |
| `backend/pyproject.toml` | Python deps and project metadata |
| `backend/app/main.py` | FastAPI app factory, CORS, lifespan |
| `backend/app/config.py` | Paths, env loading, engine/python discovery |
| `backend/app/db.py` | SQLite schema init and connection helper |
| `backend/app/models.py` | Pydantic request/response models |
| `backend/app/repository.py` | CRUD for searches, briefs, job_events |
| `backend/app/engine/runner.py` | Subprocess wrapper + stderr progress parser |
| `backend/app/engine/parser.py` | Map engine stderr lines → progress events |
| `backend/app/jobs/runner.py` | Background job orchestration (research → synthesis) |
| `backend/app/jobs/events.py` | In-memory SSE broadcaster + replay |
| `backend/app/synthesis/service.py` | LLM prompt + synthesis call |
| `backend/app/synthesis/prompt.py` | Trimmed skill output contract (LAWs) |
| `backend/app/routes/health.py` | `GET /api/health` |
| `backend/app/routes/search.py` | Search CRUD + SSE stream |
| `backend/app/routes/brief.py` | Brief fetch + HTML export |
| `backend/tests/` | pytest unit/integration tests |
| `frontend/` | Next.js app |
| `frontend/src/app/page.tsx` | Home — centered search |
| `frontend/src/app/search/[id]/page.tsx` | Progress view |
| `frontend/src/app/brief/[id]/page.tsx` | Results view |
| `frontend/src/components/SearchBar.tsx` | Shared search input |
| `frontend/src/components/SourceProgressList.tsx` | SSE progress rows |
| `frontend/src/components/BriefRenderer.tsx` | Markdown brief display |
| `frontend/src/lib/api.ts` | Backend fetch helpers |
| `frontend/src/hooks/useSearchEvents.ts` | SSE hook with reconnect |
| `Makefile` | `make dev`, `make test` |
| `README.md` | Setup and manual E2E instructions |
| `.github/workflows/ci.yml` | Lint + unit tests |

---

## Chunk 1: Project Scaffolding

### Task 1: Initialize repo structure and engine submodule

**Files:**
- Create: `README.md`
- Create: `Makefile`
- Create: `.gitmodules`
- Modify: `.gitignore`

- [ ] **Step 1: Add engine submodule**

Run:
```bash
cd /Users/zacharyyoung/Documents/Development_Projects/last-30-days-browser
git submodule add https://github.com/mvanhorn/last30days-skill.git engine
git submodule update --init --recursive
```
Expected: `engine/` directory with `skills/last30days/scripts/last30days.py`

- [ ] **Step 2: Update `.gitignore`**

Add to `.gitignore`:
```
data/
frontend/node_modules/
frontend/.next/
backend/.venv/
backend/__pycache__/
backend/.pytest_cache/
*.pyc
.env
data/config.env
```

- [ ] **Step 3: Create root `Makefile`**

```makefile
.PHONY: dev backend frontend test submodule

submodule:
	git submodule update --init --recursive

backend:
	cd backend && uv run uvicorn app.main:app --reload --port 8000

frontend:
	cd frontend && npm run dev

dev: submodule
	$(MAKE) -j2 backend frontend

test:
	cd backend && uv run pytest -q
	cd frontend && npm test -- --run
```

- [ ] **Step 4: Create `README.md` skeleton**

```markdown
# Last 30 Days Browser

Personal web UI for [last30days-skill](https://github.com/mvanhorn/last30days-skill).

## Prerequisites

- Python 3.12+
- Node.js 20+
- [uv](https://docs.astral.sh/uv/)
- `LAST30DAYS_LLM_API_KEY` (OpenAI or Anthropic)
- Optional: `~/.config/last30days/.env` for extra sources

## Setup

git submodule update --init --recursive
cd backend && uv sync
cd frontend && npm install

## Run

make dev

Open http://localhost:3000
```

- [ ] **Step 5: Commit**

```bash
git add .gitmodules engine .gitignore Makefile README.md
git commit -m "chore: add project scaffolding and engine submodule"
```

---

## Chunk 2: Backend Foundation

### Task 2: Python project and config module

**Files:**
- Create: `backend/pyproject.toml`
- Create: `backend/app/__init__.py`
- Create: `backend/app/config.py`
- Test: `backend/tests/test_config.py`

- [ ] **Step 1: Write failing config test**

Create `backend/tests/test_config.py`:
```python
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
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd backend && uv run pytest tests/test_config.py -v`
Expected: FAIL — module `app.config` not found

- [ ] **Step 3: Create `backend/pyproject.toml`**

```toml
[project]
name = "last30days-browser-backend"
version = "0.1.0"
requires-python = ">=3.12"
dependencies = [
  "fastapi>=0.115.0",
  "uvicorn[standard]>=0.32.0",
  "pydantic>=2.10.0",
  "pydantic-settings>=2.6.0",
  "aiosqlite>=0.20.0",
  "httpx>=0.28.0",
  "openai>=1.58.0",
  "anthropic>=0.42.0",
  "python-dotenv>=1.0.1",
]

[project.optional-dependencies]
dev = ["pytest>=8.3.0", "pytest-asyncio>=0.24.0"]

[tool.pytest.ini_options]
asyncio_mode = "auto"
pythonpath = ["."]
```

Run: `cd backend && uv sync --extra dev`

- [ ] **Step 4: Implement `backend/app/config.py`**

```python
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
```

Create empty `backend/app/__init__.py`.

- [ ] **Step 5: Run test to verify it passes**

Run: `cd backend && uv run pytest tests/test_config.py -v`
Expected: PASS

- [ ] **Step 6: Commit**

```bash
git add backend/
git commit -m "feat: add backend config module"
```

---

### Task 3: SQLite schema and repository

**Files:**
- Create: `backend/app/db.py`
- Create: `backend/app/models.py`
- Create: `backend/app/repository.py`
- Test: `backend/tests/test_repository.py`

- [ ] **Step 1: Write failing repository test**

Create `backend/tests/test_repository.py`:
```python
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
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd backend && uv run pytest tests/test_repository.py -v`
Expected: FAIL

- [ ] **Step 3: Implement `backend/app/db.py`**

```python
import aiosqlite

SCHEMA = """
CREATE TABLE IF NOT EXISTS searches (
  id TEXT PRIMARY KEY,
  query TEXT NOT NULL,
  status TEXT NOT NULL,
  error_message TEXT,
  created_at TEXT NOT NULL,
  completed_at TEXT
);

CREATE TABLE IF NOT EXISTS briefs (
  id TEXT PRIMARY KEY,
  search_id TEXT NOT NULL UNIQUE,
  markdown TEXT NOT NULL,
  raw_path TEXT,
  html_path TEXT,
  created_at TEXT NOT NULL,
  FOREIGN KEY (search_id) REFERENCES searches(id)
);

CREATE TABLE IF NOT EXISTS job_events (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  search_id TEXT NOT NULL,
  event_type TEXT NOT NULL,
  payload_json TEXT NOT NULL,
  created_at TEXT NOT NULL,
  FOREIGN KEY (search_id) REFERENCES searches(id)
);

CREATE INDEX IF NOT EXISTS idx_job_events_search_id ON job_events(search_id);
"""


async def init_db(db_path) -> None:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    async with aiosqlite.connect(db_path) as db:
        await db.executescript(SCHEMA)
        await db.commit()
```

- [ ] **Step 4: Implement `backend/app/models.py`**

```python
from pydantic import BaseModel, Field


class SearchCreateRequest(BaseModel):
    query: str = Field(min_length=1, max_length=500)


class SearchCreateResponse(BaseModel):
    jobId: str


class SearchStatusResponse(BaseModel):
    id: str
    query: str
    status: str
    errorMessage: str | None = None
    briefId: str | None = None


class BriefResponse(BaseModel):
    id: str
    query: str
    markdown: str
    createdAt: str
    htmlAvailable: bool


class HealthResponse(BaseModel):
    ok: bool
    pythonVersion: str
    engineAvailable: bool
    llmConfigured: bool
    sourceKeys: dict[str, bool]
```

- [ ] **Step 5: Implement `backend/app/repository.py`**

```python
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
```

- [ ] **Step 6: Run tests**

Run: `cd backend && uv run pytest tests/test_repository.py -v`
Expected: PASS

- [ ] **Step 7: Commit**

```bash
git add backend/app/db.py backend/app/models.py backend/app/repository.py backend/tests/test_repository.py
git commit -m "feat: add sqlite schema and search repository"
```

---

### Task 4: Health endpoint and FastAPI app shell

**Files:**
- Create: `backend/app/main.py`
- Create: `backend/app/routes/__init__.py`
- Create: `backend/app/routes/health.py`
- Test: `backend/tests/test_health.py`

- [ ] **Step 1: Write failing health test**

Create `backend/tests/test_health.py`:
```python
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
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd backend && uv run pytest tests/test_health.py -v`
Expected: FAIL

- [ ] **Step 3: Implement health route**

Create `backend/app/routes/health.py`:
```python
import os
import sys

from fastapi import APIRouter

from app.config import get_settings
from app.models import HealthResponse

router = APIRouter(prefix="/api", tags=["health"])

SOURCE_KEY_NAMES = [
    "BRAVE_API_KEY",
    "SCRAPECREATORS_API_KEY",
    "OPENROUTER_API_KEY",
    "PERPLEXITY_API_KEY",
    "XAI_API_KEY",
    "AUTH_TOKEN",
    "BSKY_HANDLE",
]


@router.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    settings = get_settings()
    source_keys = {name: bool(os.getenv(name)) for name in SOURCE_KEY_NAMES}
    ok = settings.engine_available() and settings.llm_configured()
    return HealthResponse(
        ok=ok,
        pythonVersion=sys.version.split()[0],
        engineAvailable=settings.engine_available(),
        llmConfigured=settings.llm_configured(),
        sourceKeys=source_keys,
    )
```

Create `backend/app/routes/__init__.py` (empty).

Create `backend/app/main.py`:
```python
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.db import init_db
from app.routes.health import router as health_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    await init_db(settings.db_path)
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(title="Last 30 Days Browser API", lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(health_router)
    return app


app = create_app()
```

- [ ] **Step 4: Run test**

Run: `cd backend && uv run pytest tests/test_health.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add backend/app/main.py backend/app/routes/ backend/tests/test_health.py
git commit -m "feat: add FastAPI app shell and health endpoint"
```

---

## Chunk 3: Engine Integration

### Task 5: Engine stderr progress parser

**Files:**
- Create: `backend/app/engine/__init__.py`
- Create: `backend/app/engine/parser.py`
- Test: `backend/tests/test_engine_parser.py`

- [ ] **Step 1: Write failing parser tests**

Create `backend/tests/test_engine_parser.py`:
```python
from app.engine.parser import parse_stderr_line


def test_parses_source_result_counts():
    event = parse_stderr_line("✓ Reddit: 15 results")
    assert event == {"type": "source_completed", "source": "reddit", "count": 15}


def test_parses_auto_resolve_subreddits():
    event = parse_stderr_line("[AutoResolve] Subreddits: openclaw, ClaudeCode")
    assert event == {
        "type": "auto_resolve",
        "field": "subreddits",
        "value": "openclaw, ClaudeCode",
    }


def test_parses_research_complete():
    event = parse_stderr_line("✓ Research complete (42.3s) - Reddit: 15 results, HN: 4 results")
    assert event["type"] == "research_complete"
    assert event["elapsedSeconds"] == 42.3
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd backend && uv run pytest tests/test_engine_parser.py -v`
Expected: FAIL

- [ ] **Step 3: Implement parser**

Create `backend/app/engine/parser.py`:
```python
from __future__ import annotations

import re

SOURCE_ALIASES = {
    "reddit": "reddit",
    "x": "x",
    "twitter": "x",
    "youtube": "youtube",
    "hn": "hn",
    "hacker news": "hn",
    "github": "github",
    "polymarket": "polymarket",
    "web": "web",
    "tiktok": "tiktok",
    "instagram": "instagram",
    "threads": "threads",
    "bluesky": "bluesky",
    "digg": "digg",
}

SOURCE_RESULT_RE = re.compile(r"✓\s+([^:]+):\s+(\d+)\s+results?", re.IGNORECASE)
RESEARCH_COMPLETE_RE = re.compile(r"✓ Research complete \(([\d.]+)s\)", re.IGNORECASE)
AUTO_RESOLVE_RE = re.compile(r"\[AutoResolve\]\s+([^:]+):\s+(.+)")
WARNING_RE = re.compile(r"\[last30days\]\s+Warning:\s+(.+)", re.IGNORECASE)
ERROR_RE = re.compile(r"✗\s+(.+)|\[last30days\]\s+Error:\s+(.+)", re.IGNORECASE)


def _normalize_source(label: str) -> str:
    key = label.strip().lower()
    return SOURCE_ALIASES.get(key, key.replace(" ", "_"))


def parse_stderr_line(line: str) -> dict | None:
    line = line.strip()
    if not line:
        return None

    match = SOURCE_RESULT_RE.search(line)
    if match:
        return {
            "type": "source_completed",
            "source": _normalize_source(match.group(1)),
            "count": int(match.group(2)),
        }

    match = RESEARCH_COMPLETE_RE.search(line)
    if match:
        return {"type": "research_complete", "elapsedSeconds": float(match.group(1))}

    match = AUTO_RESOLVE_RE.match(line)
    if match:
        return {
            "type": "auto_resolve",
            "field": match.group(1).strip().lower().replace(" ", "_"),
            "value": match.group(2).strip(),
        }

    match = WARNING_RE.match(line)
    if match:
        return {"type": "warning", "message": match.group(1).strip()}

    match = ERROR_RE.match(line)
    if match:
        message = match.group(1) or match.group(2)
        return {"type": "error", "message": message.strip()}

    if line.startswith("⏳") or "researching:" in line.lower():
        return {"type": "status", "message": line}

    return None
```

Create `backend/app/engine/__init__.py` (empty).

- [ ] **Step 4: Run tests**

Run: `cd backend && uv run pytest tests/test_engine_parser.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add backend/app/engine/ backend/tests/test_engine_parser.py
git commit -m "feat: parse engine stderr into progress events"
```

---

### Task 6: Engine subprocess runner

**Files:**
- Create: `backend/app/engine/runner.py`
- Test: `backend/tests/test_engine_runner.py`

- [ ] **Step 1: Write failing runner test with mocked subprocess**

Create `backend/tests/test_engine_runner.py`:
```python
import asyncio
from pathlib import Path
from unittest.mock import AsyncMock, patch

import pytest

from app.engine.runner import EngineRunner, EngineRunResult


@pytest.mark.asyncio
async def test_runner_collects_stdout_and_events(tmp_path):
    script = tmp_path / "last30days.py"
    script.write_text("print('badge')\n", encoding="utf-8")

    async def fake_exec(*args, **kwargs):
        process = AsyncMock()
        process.stdout = AsyncMock()
        process.stderr = AsyncMock()
        process.returncode = 0

        async def stdout_iter():
            yield b"badge line\n"

        async def stderr_iter():
            yield b"✓ Reddit: 3 results\n"
            yield b"✓ Research complete (1.2s) - Reddit: 3 results\n"

        process.stdout.__aiter__.side_effect = stdout_iter
        process.stderr.__aiter__.side_effect = stderr_iter

        async def communicate():
            return (b"badge line\n", b"")

        process.communicate = communicate
        return process

    events = []

    async def on_event(event):
        events.append(event)

    runner = EngineRunner(python_executable="python3", script_path=script, timeout_seconds=30)
    with patch("asyncio.create_subprocess_exec", side_effect=fake_exec):
        result = await runner.run("OpenClaw", save_dir=tmp_path / "briefs", on_event=on_event)

    assert isinstance(result, EngineRunResult)
    assert "badge line" in result.compact_output
    assert any(e["type"] == "source_completed" for e in events)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd backend && uv run pytest tests/test_engine_runner.py -v`
Expected: FAIL

- [ ] **Step 3: Implement runner**

Create `backend/app/engine/runner.py`:
```python
from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from pathlib import Path

from app.engine.parser import parse_stderr_line

EventCallback = Callable[[dict], Awaitable[None] | None]


@dataclass
class EngineRunResult:
    compact_output: str
    raw_path: Path | None
    return_code: int


class EngineRunner:
    def __init__(self, python_executable: str, script_path: Path, timeout_seconds: int = 600):
        self.python_executable = python_executable
        self.script_path = script_path
        self.timeout_seconds = timeout_seconds

    async def run(
        self,
        query: str,
        save_dir: Path,
        on_event: EventCallback | None = None,
    ) -> EngineRunResult:
        save_dir.mkdir(parents=True, exist_ok=True)
        cmd = [
            self.python_executable,
            str(self.script_path),
            query,
            "--emit=compact",
            "--auto-resolve",
            f"--save-dir={save_dir}",
        ]

        process = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            env=None,
        )

        stdout_chunks: list[str] = []
        raw_path: Path | None = None

        async def read_stream(stream, is_stderr: bool):
            nonlocal raw_path
            assert stream is not None
            while True:
                line = await stream.readline()
                if not line:
                    break
                text = line.decode("utf-8", errors="replace")
                if is_stderr:
                    event = parse_stderr_line(text)
                    if event and on_event:
                        result = on_event(event)
                        if asyncio.iscoroutine(result):
                            await result
                    if "Saved output to" in text:
                        parts = text.strip().split("Saved output to", 1)
                        if len(parts) == 2:
                            candidate = Path(parts[1].strip())
                            if candidate.suffix == ".md" and "raw" in candidate.name:
                                raw_path = candidate
                else:
                    stdout_chunks.append(text)

        try:
            await asyncio.wait_for(
                asyncio.gather(
                    read_stream(process.stdout, False),
                    read_stream(process.stderr, True),
                ),
                timeout=self.timeout_seconds,
            )
        except asyncio.TimeoutError as exc:
            process.kill()
            raise TimeoutError(f"Engine timed out after {self.timeout_seconds}s") from exc

        await process.wait()
        compact_output = "".join(stdout_chunks).strip()
        return EngineRunResult(
            compact_output=compact_output,
            raw_path=raw_path,
            return_code=process.returncode or 0,
        )
```

- [ ] **Step 4: Run tests**

Run: `cd backend && uv run pytest tests/test_engine_runner.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add backend/app/engine/runner.py backend/tests/test_engine_runner.py
git commit -m "feat: add async engine subprocess runner"
```

---

## Chunk 4: Synthesis, Jobs, and SSE

### Task 7: Synthesis service

**Files:**
- Create: `backend/app/synthesis/__init__.py`
- Create: `backend/app/synthesis/prompt.py`
- Create: `backend/app/synthesis/service.py`
- Test: `backend/tests/test_synthesis.py`

- [ ] **Step 1: Write failing synthesis test with mocked OpenAI**

Create `backend/tests/test_synthesis.py`:
```python
from unittest.mock import AsyncMock, patch

import pytest

from app.synthesis.service import SynthesisService


@pytest.mark.asyncio
async def test_synthesize_returns_model_text():
    service = SynthesisService(provider="openai", api_key="test", model="gpt-4.1-mini")
    mock_response = AsyncMock()
    mock_response.choices = [AsyncMock(message=AsyncMock(content="🌐 last30days v3.7.0 · synced 2026-06-21\n\nWhat I learned:\nTest"))]
    with patch("app.synthesis.service.AsyncOpenAI") as mock_client:
        mock_client.return_value.chat.completions.create = AsyncMock(return_value=mock_response)
        result = await service.synthesize("OpenClaw", compact_output="engine context", raw_markdown="# raw")
    assert result.startswith("🌐 last30days")
    assert "What I learned:" in result
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd backend && uv run pytest tests/test_synthesis.py -v`
Expected: FAIL

- [ ] **Step 3: Implement prompt and service**

Create `backend/app/synthesis/prompt.py`:
```python
SYSTEM_PROMPT = """You synthesize /last30days research briefs.

Rules:
- Pass through the badge line from engine compact output as line 1 if present.
- Line 3 must be the prose label: What I learned:
- Use bold-lead-in paragraphs with inline markdown links [name](url).
- Include KEY PATTERNS from the research: as a prose label followed by numbered list.
- Do NOT append Sources:, References:, or trailing URL dumps.
- Do NOT use ## section headers in general queries.
- Use hyphen separators, not em-dashes.
- End with a short invitation to ask follow-up questions.
"""


def build_user_prompt(query: str, compact_output: str, raw_markdown: str) -> str:
    return f"""Topic: {query}

Engine compact output:
{compact_output}

Raw research file:
{raw_markdown}

Write the user-facing brief now."""
```

Create `backend/app/synthesis/service.py`:
```python
from __future__ import annotations

from openai import AsyncOpenAI

from app.synthesis.prompt import SYSTEM_PROMPT, build_user_prompt


class SynthesisService:
    def __init__(self, provider: str, api_key: str, model: str):
        self.provider = provider
        self.api_key = api_key
        self.model = model

    async def synthesize(self, query: str, compact_output: str, raw_markdown: str) -> str:
        if self.provider == "anthropic":
            return await self._synthesize_anthropic(query, compact_output, raw_markdown)
        return await self._synthesize_openai(query, compact_output, raw_markdown)

    async def _synthesize_openai(self, query: str, compact_output: str, raw_markdown: str) -> str:
        client = AsyncOpenAI(api_key=self.api_key)
        response = await client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": build_user_prompt(query, compact_output, raw_markdown)},
            ],
            temperature=0.4,
        )
        return response.choices[0].message.content.strip()

    async def _synthesize_anthropic(self, query: str, compact_output: str, raw_markdown: str) -> str:
        from anthropic import AsyncAnthropic

        client = AsyncAnthropic(api_key=self.api_key)
        response = await client.messages.create(
            model=self.model,
            max_tokens=4096,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": build_user_prompt(query, compact_output, raw_markdown)}],
        )
        return response.content[0].text.strip()
```

Create `backend/app/synthesis/__init__.py` (empty).

- [ ] **Step 4: Run tests**

Run: `cd backend && uv run pytest tests/test_synthesis.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add backend/app/synthesis/ backend/tests/test_synthesis.py
git commit -m "feat: add LLM synthesis service"
```

---

### Task 8: Job runner with SSE event bus

**Files:**
- Create: `backend/app/jobs/__init__.py`
- Create: `backend/app/jobs/events.py`
- Create: `backend/app/jobs/runner.py`
- Test: `backend/tests/test_job_runner.py`

- [ ] **Step 1: Write failing job lifecycle test**

Create `backend/tests/test_job_runner.py`:
```python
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
    with patch.object(runner, "_run_engine", AsyncMock(return_value=("compact", None, "/tmp/raw.md"))), \
         patch.object(runner, "_run_synthesis", AsyncMock(return_value="🌐 last30days\n\nWhat I learned:\nDone")):
        await runner.run_search(search["id"])

    updated = await repo.get_search(search["id"])
    assert updated["status"] == "complete"
    brief = await repo.get_brief_for_search(search["id"])
    assert brief is not None
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd backend && uv run pytest tests/test_job_runner.py -v`
Expected: FAIL

- [ ] **Step 3: Implement event bus**

Create `backend/app/jobs/events.py`:
```python
from __future__ import annotations

import asyncio
from collections import defaultdict


class EventBus:
    def __init__(self):
        self._queues: dict[str, list[asyncio.Queue]] = defaultdict(list)

    def subscribe(self, search_id: str) -> asyncio.Queue:
        queue: asyncio.Queue = asyncio.Queue()
        self._queues[search_id].append(queue)
        return queue

    def unsubscribe(self, search_id: str, queue: asyncio.Queue) -> None:
        self._queues[search_id] = [q for q in self._queues[search_id] if q is not queue]

    async def publish(self, search_id: str, event: dict) -> None:
        for queue in list(self._queues.get(search_id, [])):
            await queue.put(event)


event_bus = EventBus()
```

- [ ] **Step 4: Implement job runner**

Create `backend/app/jobs/runner.py`:
```python
from __future__ import annotations

from pathlib import Path

from app.engine.runner import EngineRunner
from app.jobs.events import event_bus
from app.repository import SearchRepository
from app.synthesis.service import SynthesisService


class JobRunner:
    def __init__(self, settings, repo: SearchRepository):
        self.settings = settings
        self.repo = repo

    async def _emit(self, search_id: str, event_type: str, payload: dict) -> None:
        event = {"type": event_type, **payload}
        event_id = await self.repo.append_event(search_id, event_type, payload)
        event["id"] = event_id
        await event_bus.publish(search_id, event)

    async def _run_engine(self, query: str, save_dir: Path):
        runner = EngineRunner(
            python_executable=self.settings.python_executable(),
            script_path=self.settings.engine_script,
            timeout_seconds=self.settings.engine_timeout_seconds,
        )

        async def on_event(payload: dict):
            await self._emit(search_id, payload.pop("type", "engine"), payload)

        search_id = query  # placeholder overwritten by caller

        async def wrapped_on_event(payload: dict):
            await self._emit(current_search_id, payload.get("type", "engine"), payload)

        current_search_id = ""
        result = await runner.run(query, save_dir, on_event=wrapped_on_event)
        raw_text = ""
        if result.raw_path and result.raw_path.is_file():
            raw_text = result.raw_path.read_text(encoding="utf-8")
        return result.compact_output, result.raw_path, raw_text

    async def _run_synthesis(self, query: str, compact_output: str, raw_markdown: str) -> str:
        api_key = self.settings.resolved_llm_api_key()
        if not api_key:
            raise RuntimeError("LLM API key not configured")
        service = SynthesisService(
            provider=self.settings.llm_provider,
            api_key=api_key,
            model=self.settings.llm_model,
        )
        return await service.synthesize(query, compact_output, raw_markdown)

    async def run_search(self, search_id: str) -> None:
        search = await self.repo.get_search(search_id)
        if not search:
            return
        query = search["query"]

        try:
            await self.repo.update_status(search_id, "researching")
            await self._emit(search_id, "status", {"status": "researching"})

            compact_output, raw_path, raw_markdown = await self._run_engine_with_id(search_id, query)

            if not compact_output:
                raise RuntimeError("Engine returned empty output")

            await self.repo.update_status(search_id, "synthesizing")
            await self._emit(search_id, "status", {"status": "synthesizing"})

            markdown = await self._run_synthesis_with_retry(query, compact_output, raw_markdown)
            brief = await self.repo.save_brief(
                search_id,
                markdown,
                raw_path=str(raw_path) if raw_path else None,
            )
            await self.repo.update_status(search_id, "complete")
            await self._emit(search_id, "complete", {"briefId": brief["id"]})
        except Exception as exc:
            await self.repo.update_status(search_id, "failed", str(exc))
            await self._emit(search_id, "error", {"message": str(exc)})

    async def _run_engine_with_id(self, search_id: str, query: str):
        runner = EngineRunner(
            python_executable=self.settings.python_executable(),
            script_path=self.settings.engine_script,
            timeout_seconds=self.settings.engine_timeout_seconds,
        )

        async def on_event(payload: dict):
            event_type = payload.pop("type", "engine")
            await self._emit(search_id, event_type, payload)

        result = await runner.run(query, self.settings.briefs_dir, on_event=on_event)
        raw_text = ""
        if result.raw_path and result.raw_path.is_file():
            raw_text = result.raw_path.read_text(encoding="utf-8")
        if result.return_code != 0:
            raise RuntimeError(f"Engine exited with code {result.return_code}")
        return result.compact_output, result.raw_path, raw_text

    async def _run_synthesis_with_retry(self, query: str, compact_output: str, raw_markdown: str) -> str:
        last_error = None
        for _ in range(2):
            try:
                return await self._run_synthesis(query, compact_output, raw_markdown)
            except Exception as exc:
                last_error = exc
        raise RuntimeError(f"Synthesis failed: {last_error}")
```

Create `backend/app/jobs/__init__.py` (empty).

Fix the test to patch `_run_engine_with_id` instead of `_run_engine`, or simplify runner by removing dead code in `_run_engine`. The plan should be consistent — I'll note the test patches `_run_engine_with_id`:

Update test in Step 1 to:
```python
with patch.object(runner, "_run_engine_with_id", AsyncMock(return_value=("compact", None, "# raw"))), \
```

- [ ] **Step 5: Run tests and fix runner dead code**

Remove unused `_run_engine` method from runner before commit.

Run: `cd backend && uv run pytest tests/test_job_runner.py -v`
Expected: PASS

- [ ] **Step 6: Commit**

```bash
git add backend/app/jobs/ backend/tests/test_job_runner.py
git commit -m "feat: add background job runner and SSE event bus"
```

---

### Task 9: Search and brief API routes

**Files:**
- Create: `backend/app/routes/search.py`
- Create: `backend/app/routes/brief.py`
- Modify: `backend/app/main.py`
- Test: `backend/tests/test_search_routes.py`

- [ ] **Step 1: Write failing search route test**

Create `backend/tests/test_search_routes.py`:
```python
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.main import create_app


def test_create_search_returns_job_id(monkeypatch, tmp_path):
    engine_script = tmp_path / "engine" / "skills" / "last30days" / "scripts" / "last30days.py"
    engine_script.parent.mkdir(parents=True)
    engine_script.write_text("# stub\n", encoding="utf-8")
    monkeypatch.setenv("REPO_ROOT", str(tmp_path))
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    client = TestClient(create_app())
    with patch("app.routes.search.asyncio.create_task") as mock_task:
        mock_task.return_value = None
        response = client.post("/api/search", json={"query": "OpenClaw"})
    assert response.status_code == 200
    assert "jobId" in response.json()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd backend && uv run pytest tests/test_search_routes.py -v`
Expected: FAIL

- [ ] **Step 3: Implement search routes**

Create `backend/app/routes/search.py`:
```python
import asyncio
import json

from fastapi import APIRouter, BackgroundTasks, HTTPException
from fastapi.responses import StreamingResponse

from app.config import get_settings
from app.jobs.runner import JobRunner
from app.models import SearchCreateRequest, SearchCreateResponse, SearchStatusResponse
from app.repository import SearchRepository

router = APIRouter(prefix="/api", tags=["search"])


def _repo() -> SearchRepository:
    return SearchRepository(get_settings().db_path)


@router.post("/search", response_model=SearchCreateResponse)
async def create_search(body: SearchCreateRequest, background_tasks: BackgroundTasks):
    settings = get_settings()
    if not settings.engine_available():
        raise HTTPException(status_code=503, detail="Engine not available")
    if not settings.llm_configured():
        raise HTTPException(status_code=503, detail="LLM API key not configured")

    repo = _repo()
    existing = await repo.find_recent_in_progress(body.query)
    if existing:
        return SearchCreateResponse(jobId=existing["id"])

    search = await repo.create_search(body.query.strip())
    runner = JobRunner(settings, repo)
    background_tasks.add_task(runner.run_search, search["id"])
    return SearchCreateResponse(jobId=search["id"])


@router.get("/search/{search_id}", response_model=SearchStatusResponse)
async def get_search(search_id: str):
    repo = _repo()
    search = await repo.get_search(search_id)
    if not search:
        raise HTTPException(status_code=404, detail="Search not found")
    brief = await repo.get_brief_for_search(search_id)
    return SearchStatusResponse(
        id=search["id"],
        query=search["query"],
        status=search["status"],
        errorMessage=search.get("error_message"),
        briefId=brief["id"] if brief else None,
    )


@router.get("/search/{search_id}/events")
async def stream_events(search_id: str, last_event_id: int = 0):
    repo = _repo()
    search = await repo.get_search(search_id)
    if not search:
        raise HTTPException(status_code=404, detail="Search not found")

    async def event_generator():
        events = await repo.list_events(search_id, after_id=last_event_id)
        for event in events:
            yield f"id: {event['id']}\ndata: {json.dumps({'type': event['event_type'], **event['payload']})}\n\n"
        if search["status"] in {"complete", "failed"}:
            return

        from app.jobs.events import event_bus

        queue = event_bus.subscribe(search_id)
        try:
            while True:
                event = await queue.get()
                yield f"id: {event['id']}\ndata: {json.dumps(event)}\n\n"
                if event.get("type") in {"complete", "error"}:
                    break
        finally:
            event_bus.unsubscribe(search_id, queue)

    return StreamingResponse(event_generator(), media_type="text/event-stream")
```

Create `backend/app/routes/brief.py`:
```python
import subprocess

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse, PlainTextResponse

from app.config import get_settings
from app.models import BriefResponse
from app.repository import SearchRepository

router = APIRouter(prefix="/api", tags=["brief"])


@router.get("/brief/{brief_id}", response_model=BriefResponse)
async def get_brief(brief_id: str):
    repo = SearchRepository(get_settings().db_path)
    brief = await repo.get_brief(brief_id)
    if not brief:
        raise HTTPException(status_code=404, detail="Brief not found")
    return BriefResponse(
        id=brief["id"],
        query=brief["query"],
        markdown=brief["markdown"],
        createdAt=brief["created_at"],
        htmlAvailable=bool(brief.get("html_path")),
    )


@router.get("/brief/{brief_id}/html")
async def get_brief_html(brief_id: str):
    settings = get_settings()
    repo = SearchRepository(settings.db_path)
    brief = await repo.get_brief(brief_id)
    if not brief:
        raise HTTPException(status_code=404, detail="Brief not found")

    html_path = brief.get("html_path")
    if html_path:
        return FileResponse(html_path, media_type="text/html")

    synthesis_file = settings.briefs_dir / f"{brief_id}-synthesis.md"
    synthesis_file.write_text(brief["markdown"], encoding="utf-8")
    output_path = settings.briefs_dir / f"{brief_id}.html"
    cmd = [
        settings.python_executable(),
        str(settings.engine_script),
        brief["query"],
        "--emit=html",
        f"--synthesis-file={synthesis_file}",
        f"--output={output_path}",
    ]
    subprocess.run(cmd, check=True)
    return FileResponse(output_path, media_type="text/html")
```

Modify `backend/app/main.py` to include routers:
```python
from app.routes.brief import router as brief_router
from app.routes.search import router as search_router

# inside create_app()
app.include_router(search_router)
app.include_router(brief_router)
```

- [ ] **Step 4: Run tests**

Run: `cd backend && uv run pytest tests/test_search_routes.py tests/test_health.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add backend/app/routes/search.py backend/app/routes/brief.py backend/app/main.py backend/tests/test_search_routes.py
git commit -m "feat: add search SSE and brief API routes"
```

---

## Chunk 5: Frontend

### Task 10: Next.js app scaffold and theme

**Files:**
- Create: `frontend/` via create-next-app
- Modify: `frontend/src/app/globals.css`
- Modify: `frontend/src/app/layout.tsx`
- Create: `frontend/src/lib/api.ts`

- [ ] **Step 1: Scaffold Next.js app**

Run:
```bash
cd /Users/zacharyyoung/Documents/Development_Projects/last-30-days-browser
npx create-next-app@latest frontend --typescript --tailwind --eslint --app --src-dir --import-alias "@/*" --use-npm --no-turbopack
```
Expected: `frontend/` created

- [ ] **Step 2: Add API helper**

Create `frontend/src/lib/api.ts`:
```typescript
const API_BASE = process.env.NEXT_PUBLIC_API_BASE ?? "http://localhost:8000";

export type HealthResponse = {
  ok: boolean;
  pythonVersion: string;
  engineAvailable: boolean;
  llmConfigured: boolean;
  sourceKeys: Record<string, boolean>;
};

export async function getHealth(): Promise<HealthResponse> {
  const res = await fetch(`${API_BASE}/api/health`, { cache: "no-store" });
  if (!res.ok) throw new Error("Health check failed");
  return res.json();
}

export async function createSearch(query: string): Promise<{ jobId: string }> {
  const res = await fetch(`${API_BASE}/api/search`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ query }),
  });
  if (!res.ok) {
    const detail = await res.text();
    throw new Error(detail || "Search failed");
  }
  return res.json();
}

export async function getBrief(briefId: string) {
  const res = await fetch(`${API_BASE}/api/brief/${briefId}`, { cache: "no-store" });
  if (!res.ok) throw new Error("Brief not found");
  return res.json();
}

export function briefHtmlUrl(briefId: string): string {
  return `${API_BASE}/api/brief/${briefId}/html`;
}
```

- [ ] **Step 3: Apply dark theme globals**

Replace `frontend/src/app/globals.css` body/theme section:
```css
:root {
  --background: #0d0d0d;
  --foreground: #ececec;
  --muted: #9ca3af;
  --accent: #6366f1;
  --surface: #171717;
  --border: #2a2a2a;
}

body {
  background: var(--background);
  color: var(--foreground);
  font-family: var(--font-geist-sans), Inter, system-ui, sans-serif;
}
```

Update `frontend/src/app/layout.tsx` metadata title to `Last 30 Days`.

- [ ] **Step 4: Commit**

```bash
git add frontend/
git commit -m "feat: scaffold Next.js frontend with dark theme"
```

---

### Task 11: SearchBar and Layout components

**Files:**
- Create: `frontend/src/components/SearchBar.tsx`
- Create: `frontend/src/components/Layout.tsx`
- Test: `frontend/src/components/SearchBar.test.tsx`

- [ ] **Step 1: Add vitest to frontend**

Run:
```bash
cd frontend
npm install -D vitest @testing-library/react @testing-library/jest-dom jsdom
```

Add to `frontend/package.json` scripts:
```json
"test": "vitest"
```

Create `frontend/vitest.config.ts`:
```typescript
import { defineConfig } from "vitest/config";
import react from "@vitejs/plugin-react";
import path from "path";

export default defineConfig({
  plugins: [react()],
  test: {
    environment: "jsdom",
    setupFiles: ["./src/test/setup.ts"],
  },
  resolve: { alias: { "@": path.resolve(__dirname, "./src") } },
});
```

Create `frontend/src/test/setup.ts`:
```typescript
import "@testing-library/jest-dom";
```

- [ ] **Step 2: Write failing SearchBar test**

Create `frontend/src/components/SearchBar.test.tsx`:
```typescript
import { render, screen, fireEvent } from "@testing-library/react";
import { SearchBar } from "./SearchBar";

it("submits trimmed query on enter", () => {
  const onSubmit = vi.fn();
  render(<SearchBar value="OpenClaw" onChange={() => {}} onSubmit={onSubmit} />);
  fireEvent.keyDown(screen.getByRole("textbox"), { key: "Enter" });
  expect(onSubmit).toHaveBeenCalledWith("OpenClaw");
});
```

- [ ] **Step 3: Implement components**

Create `frontend/src/components/SearchBar.tsx`:
```tsx
"use client";

type SearchBarProps = {
  value: string;
  onChange: (value: string) => void;
  onSubmit: (value: string) => void;
  compact?: boolean;
  disabled?: boolean;
  placeholder?: string;
};

export function SearchBar({
  value,
  onChange,
  onSubmit,
  compact = false,
  disabled = false,
  placeholder = "Research anything from the last 30 days…",
}: SearchBarProps) {
  function handleSubmit() {
    const trimmed = value.trim();
    if (!trimmed || disabled) return;
    onSubmit(trimmed);
  }

  return (
    <div className={compact ? "w-full max-w-3xl mx-auto" : "w-full max-w-2xl mx-auto"}>
      <div
        className={`flex items-center gap-3 rounded-2xl border border-[var(--border)] bg-[var(--surface)] px-4 ${
          compact ? "py-2.5" : "py-4 shadow-[0_0_40px_rgba(99,102,241,0.08)] focus-within:border-[var(--accent)]"
        }`}
      >
        <input
          className="flex-1 bg-transparent outline-none text-base md:text-lg"
          value={value}
          disabled={disabled}
          placeholder={placeholder}
          onChange={(e) => onChange(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && handleSubmit()}
        />
        <button
          type="button"
          disabled={disabled}
          onClick={handleSubmit}
          className="rounded-xl bg-[var(--accent)] px-4 py-2 text-sm font-medium text-white disabled:opacity-50"
        >
          Search
        </button>
      </div>
    </div>
  );
}
```

Create `frontend/src/components/Layout.tsx`:
```tsx
import { ReactNode } from "react";

export function Layout({ children }: { children: ReactNode }) {
  return <main className="min-h-screen px-4 py-8">{children}</main>;
}
```

- [ ] **Step 4: Run test**

Run: `cd frontend && npm test -- --run src/components/SearchBar.test.tsx`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add frontend/
git commit -m "feat: add SearchBar and Layout components"
```

---

### Task 12: Home page with health gate

**Files:**
- Modify: `frontend/src/app/page.tsx`

- [ ] **Step 1: Implement home page**

Replace `frontend/src/app/page.tsx`:
```tsx
"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { Layout } from "@/components/Layout";
import { SearchBar } from "@/components/SearchBar";
import { createSearch, getHealth, type HealthResponse } from "@/lib/api";

const EXAMPLES = ["OpenClaw", "Peter Steinberger", "AI video tools"];

export default function HomePage() {
  const router = useRouter();
  const [query, setQuery] = useState("");
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    getHealth().then(setHealth).catch(() => setHealth(null));
  }, []);

  async function handleSubmit(value: string) {
    setLoading(true);
    setError(null);
    try {
      const { jobId } = await createSearch(value);
      router.push(`/search/${jobId}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Search failed");
    } finally {
      setLoading(false);
    }
  }

  if (health && !health.ok) {
    return (
      <Layout>
        <div className="mx-auto max-w-xl rounded-2xl border border-[var(--border)] bg-[var(--surface)] p-6">
          <h1 className="text-xl font-semibold">Setup required</h1>
          <ul className="mt-4 space-y-2 text-[var(--muted)]">
            {!health.engineAvailable && <li>Engine submodule missing or invalid.</li>}
            {!health.llmConfigured && <li>Set LAST30DAYS_LLM_API_KEY or OPENAI_API_KEY.</li>}
          </ul>
        </div>
      </Layout>
    );
  }

  return (
    <Layout>
      <div className="flex min-h-[70vh] flex-col items-center justify-center">
        <h1 className="mb-8 text-3xl font-semibold tracking-tight">Last 30 Days</h1>
        <SearchBar value={query} onChange={setQuery} onSubmit={handleSubmit} disabled={loading} />
        {error && <p className="mt-4 text-sm text-red-400">{error}</p>}
        <div className="mt-6 flex flex-wrap justify-center gap-2">
          {EXAMPLES.map((example) => (
            <button
              key={example}
              type="button"
              className="rounded-full border border-[var(--border)] px-3 py-1 text-sm text-[var(--muted)] hover:text-[var(--foreground)]"
              onClick={() => {
                setQuery(example);
                handleSubmit(example);
              }}
            >
              {example}
            </button>
          ))}
        </div>
      </div>
    </Layout>
  );
}
```

- [ ] **Step 2: Manual smoke test**

Run: `make dev`
Open: `http://localhost:3000`
Expected: centered search bar, dark theme, example chips

- [ ] **Step 3: Commit**

```bash
git add frontend/src/app/page.tsx
git commit -m "feat: add home page with health gate and example chips"
```

---

### Task 13: SSE hook and progress page

**Files:**
- Create: `frontend/src/hooks/useSearchEvents.ts`
- Create: `frontend/src/components/SourceProgressList.tsx`
- Create: `frontend/src/app/search/[id]/page.tsx`

- [ ] **Step 1: Implement SSE hook**

Create `frontend/src/hooks/useSearchEvents.ts`:
```typescript
"use client";

import { useEffect, useState } from "react";

const API_BASE = process.env.NEXT_PUBLIC_API_BASE ?? "http://localhost:8000";

export type SearchEvent = {
  id?: number;
  type: string;
  source?: string;
  count?: number;
  status?: string;
  message?: string;
  briefId?: string;
};

export function useSearchEvents(searchId: string, onComplete?: (briefId: string) => void) {
  const [events, setEvents] = useState<SearchEvent[]>([]);
  const [status, setStatus] = useState<string>("queued");
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let lastEventId = 0;
    let source: EventSource | null = new EventSource(
      `${API_BASE}/api/search/${searchId}/events`
    );

    source.onmessage = (message) => {
      const event: SearchEvent = JSON.parse(message.data);
      if (message.lastEventId) lastEventId = Number(message.lastEventId);
      setEvents((prev) => [...prev, event]);
      if (event.type === "status" && event.status) setStatus(event.status);
      if (event.type === "error") setError(event.message ?? "Search failed");
      if (event.type === "complete" && event.briefId) onComplete?.(event.briefId);
    };

    source.onerror = () => {
      source?.close();
      source = new EventSource(
        `${API_BASE}/api/search/${searchId}/events?last_event_id=${lastEventId}`
      );
    };

    return () => source?.close();
  }, [searchId, onComplete]);

  return { events, status, error };
}
```

- [ ] **Step 2: Implement progress components and page**

Create `frontend/src/components/SourceProgressList.tsx`:
```tsx
import { SearchEvent } from "@/hooks/useSearchEvents";

const SOURCE_ORDER = ["reddit", "x", "youtube", "hn", "github", "polymarket", "web"];

function statusForSource(events: SearchEvent[], source: string) {
  const completed = events.find((e) => e.type === "source_completed" && e.source === source);
  if (completed) return { label: "done", count: completed.count ?? 0 };
  if (events.some((e) => e.type === "status" && e.status === "researching")) return { label: "running", count: 0 };
  return { label: "pending", count: 0 };
}

export function SourceProgressList({ events, phase }: { events: SearchEvent[]; phase: string }) {
  return (
    <div className="mx-auto mt-10 max-w-xl space-y-3">
      {SOURCE_ORDER.map((source) => {
        const state = statusForSource(events, source);
        return (
          <div key={source} className="flex items-center justify-between rounded-xl border border-[var(--border)] bg-[var(--surface)] px-4 py-3">
            <span className="capitalize">{source}</span>
            <span className="text-sm text-[var(--muted)]">
              {phase === "synthesizing" ? "waiting" : state.label}
              {state.count ? ` · ${state.count}` : ""}
            </span>
          </div>
        );
      })}
      {phase === "synthesizing" && (
        <p className="pt-4 text-center text-[var(--muted)]">Writing your brief…</p>
      )}
    </div>
  );
}
```

Create `frontend/src/app/search/[id]/page.tsx`:
```tsx
"use client";

import { use, useState } from "react";
import { useRouter } from "next/navigation";
import { Layout } from "@/components/Layout";
import { SearchBar } from "@/components/SearchBar";
import { SourceProgressList } from "@/components/SourceProgressList";
import { useSearchEvents } from "@/hooks/useSearchEvents";
import { createSearch } from "@/lib/api";

export default function SearchProgressPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const router = useRouter();
  const [query, setQuery] = useState("");
  const { events, status, error } = useSearchEvents(id, (briefId) => router.push(`/brief/${briefId}`));

  async function handleSubmit(value: string) {
    const { jobId } = await createSearch(value);
    router.push(`/search/${jobId}`);
  }

  return (
    <Layout>
      <div className="sticky top-0 z-10 bg-[var(--background)] pb-4 pt-2">
        <SearchBar compact value={query} onChange={setQuery} onSubmit={handleSubmit} />
      </div>
      <SourceProgressList events={events} phase={status} />
      {error && <p className="mt-6 text-center text-red-400">{error}</p>}
    </Layout>
  );
}
```

- [ ] **Step 3: Commit**

```bash
git add frontend/src/hooks/useSearchEvents.ts frontend/src/components/SourceProgressList.tsx frontend/src/app/search/
git commit -m "feat: add SSE progress page"
```

---

### Task 14: Brief results page

**Files:**
- Create: `frontend/src/components/BriefRenderer.tsx`
- Create: `frontend/src/app/brief/[id]/page.tsx`
- Test: `frontend/src/components/BriefRenderer.test.tsx`

- [ ] **Step 1: Install markdown renderer**

Run: `cd frontend && npm install react-markdown remark-gfm`

- [ ] **Step 2: Implement BriefRenderer**

Create `frontend/src/components/BriefRenderer.tsx`:
```tsx
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

export function BriefRenderer({ markdown }: { markdown: string }) {
  return (
    <article className="prose prose-invert max-w-[680px] prose-a:text-indigo-400 prose-strong:text-white">
      <ReactMarkdown remarkPlugins={[remarkGfm]}>{markdown}</ReactMarkdown>
    </article>
  );
}
```

Create `frontend/src/app/brief/[id]/page.tsx`:
```tsx
"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Layout } from "@/components/Layout";
import { BriefRenderer } from "@/components/BriefRenderer";
import { briefHtmlUrl, getBrief } from "@/lib/api";

export default function BriefPage({ params }: { params: { id: string } }) {
  const router = useRouter();
  const [brief, setBrief] = useState<{ query: string; markdown: string } | null>(null);

  useEffect(() => {
    getBrief(params.id).then(setBrief).catch(() => router.push("/"));
  }, [params.id, router]);

  if (!brief) return <Layout><p className="text-center text-[var(--muted)]">Loading brief…</p></Layout>;

  return (
    <Layout>
      <div className="mx-auto flex max-w-3xl items-center justify-between pb-6">
        <div>
          <p className="text-sm text-[var(--muted)]">Brief</p>
          <h1 className="text-xl font-semibold">{brief.query}</h1>
        </div>
        <div className="flex gap-3">
          <button
            className="rounded-lg border border-[var(--border)] px-3 py-2 text-sm"
            onClick={() => navigator.clipboard.writeText(brief.markdown)}
          >
            Copy
          </button>
          <a className="rounded-lg border border-[var(--border)] px-3 py-2 text-sm" href={briefHtmlUrl(params.id)} target="_blank" rel="noreferrer">
            Export HTML
          </a>
          <Link className="rounded-lg bg-[var(--accent)] px-3 py-2 text-sm text-white" href="/">
            New search
          </Link>
        </div>
      </div>
      <div className="mx-auto max-w-3xl">
        <BriefRenderer markdown={brief.markdown} />
      </div>
    </Layout>
  );
}
```

- [ ] **Step 3: Commit**

```bash
git add frontend/src/components/BriefRenderer.tsx frontend/src/app/brief/
git commit -m "feat: add brief results page with copy and HTML export"
```

---

## Chunk 6: CI and Manual E2E

### Task 15: GitHub Actions CI

**Files:**
- Create: `.github/workflows/ci.yml`

- [ ] **Step 1: Add CI workflow**

```yaml
name: CI

on:
  push:
    branches: [main, master]
  pull_request:

jobs:
  backend:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with:
          submodules: recursive
      - uses: astral-sh/setup-uv@v5
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
      - run: cd backend && uv sync --extra dev
      - run: cd backend && uv run pytest -q

  frontend:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with:
          node-version: "20"
      - run: cd frontend && npm ci
      - run: cd frontend && npm test -- --run
      - run: cd frontend && npm run build
```

- [ ] **Step 2: Commit**

```bash
git add .github/workflows/ci.yml
git commit -m "ci: add backend and frontend test workflows"
```

---

### Task 16: README manual E2E checklist

**Files:**
- Modify: `README.md`

- [ ] **Step 1: Add manual E2E section**

Append to `README.md`:
```markdown
## Manual E2E

1. Export `OPENAI_API_KEY` or `LAST30DAYS_LLM_API_KEY`
2. Run `make dev`
3. Search `OpenClaw`
4. Confirm progress sources update on `/search/{id}`
5. Confirm brief renders on `/brief/{id}`
6. Export HTML and open in browser
```

- [ ] **Step 2: Commit**

```bash
git add README.md
git commit -m "docs: add manual E2E checklist"
```

---

## Spec Coverage Self-Review

| Spec requirement | Plan task |
|------------------|-----------|
| Next.js + FastAPI architecture | Tasks 1–9, 10–14 |
| Engine git submodule | Task 1 |
| Centered search bar, dark UI | Tasks 10–12 |
| Progress page with SSE | Tasks 8–9, 13 |
| Full brief with LLM synthesis | Task 7, 8 |
| Brief results + HTML export | Tasks 9, 14 |
| SQLite schema for future history | Task 3 |
| Health check + setup gate | Tasks 4, 12 |
| Error handling (timeout, retry, SSE reconnect) | Tasks 6, 8, 9, 13 |
| Config from ~/.config/last30days/.env | Task 2 |
| Makefile dev workflow | Task 1 |
| CI unit tests | Task 15 |
| Manual E2E docs | Task 16 |

No TBD placeholders remain. All API paths match the design spec.

---

## Execution Handoff

Plan complete and saved to `docs/superpowers/plans/2026-06-21-last30days-webapp.md`. Two execution options:

**1. Subagent-Driven (recommended)** — I dispatch a fresh subagent per task, review between tasks, fast iteration

**2. Inline Execution** — Execute tasks in this session using executing-plans, batch execution with checkpoints

Which approach?
