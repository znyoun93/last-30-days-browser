# Last 30 Days Browser — Design Spec

**Date:** 2026-06-21  
**Status:** Approved (brainstorming)  
**Source project:** [mvanhorn/last30days-skill](https://github.com/mvanhorn/last30days-skill)

## Summary

A personal-first web app that wraps the `last30days` Python research engine with a Perplexity-style dark UI. Users search from a centered search bar; the backend gathers multi-source research, synthesizes a full brief via LLM, and displays the result. Structured for future public deployment, search history, and saved briefs without a v1 rewrite.

## Goals

- Clean, dark UI with a centered search bar (Perplexity-inspired)
- Full research brief matching the skill output (engine + LLM synthesis)
- Personal local use on `localhost` with existing `~/.config/last30days/.env` keys
- Minimal v1 scope; SQLite schema and API shape ready for history/saved briefs later

## Non-Goals (v1)

- User accounts or authentication
- Hosted/public deployment
- Settings UI for API keys (env vars / config file only)
- Search history sidebar or saved-briefs browser
- Native desktop packaging (Tauri/Electron)

## Decisions

| Decision | Choice | Rationale |
|----------|--------|-----------|
| Deployment | Personal first, public later | Keys and research stay local; FastAPI layer enables future hosting |
| Output | Full brief (engine + LLM) | Matches skill value proposition |
| v1 scope | Minimal UI, schema for power features | Ship search → progress → brief; defer history UI |
| UI aesthetic | Perplexity-style dark | User preference; modern research-tool feel |
| Architecture | Next.js + FastAPI | Clean Python engine integration; scalable to public API |
| Engine integration | Git submodule | Track upstream; no fork maintenance |

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│  Browser (Next.js)                                      │
│  ┌──────────────┐  ┌──────────────┐  ┌───────────────┐  │
│  │ Home / Search│  │ Progress view│  │ Brief results │  │
│  └──────┬───────┘  └──────┬───────┘  └───────┬───────┘  │
└─────────┼─────────────────┼──────────────────┼──────────┘
          │ REST + SSE        │                  │
┌─────────▼─────────────────▼──────────────────▼──────────┐
│  FastAPI backend (localhost:8000)                       │
│  ┌────────────┐  ┌─────────────┐  ┌──────────────────┐  │
│  │ Search API │  │ Job runner  │  │ Synthesis service│  │
│  └─────┬──────┘  └──────┬──────┘  └────────┬─────────┘  │
│        │                │                   │           │
│  ┌─────▼────────────────▼───────────────────▼─────────┐ │
│  │ SQLite (searches, briefs, job state)               │ │
│  └────────────────────────────────────────────────────┘ │
└─────────┬───────────────────────┬─────────────────────────┘
          │ subprocess            │ HTTPS
┌─────────▼──────────┐   ┌────────▼─────────┐
│ last30days engine  │   │ LLM API          │
│ (git submodule)    │   │ (OpenAI/Anthropic│
│ scripts/last30days │   │  via env key)    │
└─────────┬──────────┘   └──────────────────┘
          │
┌─────────▼──────────────────────────────────┐
│ External sources (Reddit, HN, GitHub, …)     │
│ Keys from ~/.config/last30days/.env          │
└──────────────────────────────────────────────┘
```

### Repository layout

```
last-30-days-browser/
├── frontend/          # Next.js app (App Router, Tailwind)
├── backend/           # FastAPI app
├── engine/            # git submodule → mvanhorn/last30days-skill
├── data/              # SQLite DB + saved briefs (gitignored)
└── docs/superpowers/specs/
```

### Key architectural choices

- **Engine as submodule**, not a fork — invoke `engine/skills/last30days/scripts/last30days.py` directly.
- **Job-based search** — each query gets a UUID; client subscribes via SSE for status (`queued → researching → synthesizing → complete`).
- **Config inheritance** — backend reads `~/.config/last30days/.env` for source keys; LLM key via `LAST30DAYS_LLM_API_KEY` or `data/config.env`.
- **SQLite from day one** — tables for searches, briefs, and job events even though v1 UI only shows the latest result.

## UI & Pages

### Home (`/`)

- Full-viewport dark background (`#0d0d0d` range), minimal chrome
- Centered search bar — large input, subtle glow on focus, placeholder: *"Research anything from the last 30 days…"*
- Wordmark above: **Last 30 Days**
- Submit on Enter or button
- Optional example chips below (*"OpenClaw"*, *"Peter Steinberger"*, *"AI video tools"*)

### Progress (`/search/[id]`)

- Search bar shrinks to sticky top bar
- Live progress feed via SSE:
  - Source rows: Reddit, HN, GitHub, Polymarket, Web, etc.
  - Each row: icon, status (pending / running / done / skipped), item count
  - Elapsed time and progress indicator
- *"Writing your brief…"* during synthesis
- Auto-navigate to results on completion

### Results (`/brief/[id]`)

- Sticky top bar with query and *"New search"*
- Brief body (markdown rendered):
  - Badge line (`🌐 last30days v… · synced …`)
  - `What I learned:` narrative with inline citation links
  - `KEY PATTERNS from the research:` numbered list
  - Engine footer (emoji-tree source summary)
- Typography: Inter or Geist sans, monospace metadata, ~680px reading width
- Actions: copy markdown, export HTML
- No history sidebar in v1

### Shared components

| Component | Purpose |
|-----------|---------|
| `SearchBar` | Centered on home, compact in header elsewhere |
| `SourceProgressList` | SSE-driven status rows |
| `BriefRenderer` | Markdown → styled HTML with citation links |
| `Layout` | Dark shell, max-width container, minimal nav |

## Data Flow

### 1. Submit search

```
POST /api/search { query }
  → Create job (UUID), insert searches row (status: queued)
  → Return { jobId }
  → Navigate to /search/{jobId}
  → Open SSE: GET /api/search/{jobId}/events
```

### 2. Research phase

```
Job runner → status: researching
  → Spawn: python3 engine/.../last30days.py "{query}" \
       --emit=compact --save-dir data/briefs/ --auto-resolve
  → Parse stdout/stderr for progress events
  → Emit to SSE + persist to job_events
  → Save raw markdown to data/briefs/{slug}-raw.md
  → status: synthesizing
```

Use `--auto-resolve` so handle/subreddit discovery runs in the engine without agent Step 0.55.

### 3. Synthesis phase

```
Read raw markdown + compact engine output
  → Call LLM with trimmed skill output contract (LAWs 1–9, badge passthrough)
  → Save synthesized markdown to briefs table
  → status: complete
  → SSE: { type: "complete", briefId }
  → Redirect to /brief/{briefId}
```

### 4. Results display

```
GET /api/brief/{id} → { query, markdown, htmlPath, createdAt }
GET /api/brief/{id}/html → HTML export (engine --synthesis-file or cached)
```

### SQLite schema (v1)

```sql
searches   (id, query, status, created_at, completed_at)
briefs     (id, search_id, markdown, raw_path, html_path, created_at)
job_events (id, search_id, event_type, payload_json, created_at)
```

Future history UI queries `searches` ordered by `created_at` — no schema change required.

## API Endpoints (v1)

| Method | Path | Purpose |
|--------|------|---------|
| GET | `/api/health` | Engine path, Python version, key flags, LLM key present |
| POST | `/api/search` | Start search job |
| GET | `/api/search/{id}` | Job status snapshot |
| GET | `/api/search/{id}/events` | SSE progress stream |
| GET | `/api/brief/{id}` | Synthesized brief |
| GET | `/api/brief/{id}/html` | HTML export |

## Error Handling

### Engine failures

| Scenario | Behavior |
|----------|----------|
| Python not found / wrong version | Block search at startup; setup message on home |
| Subprocess crash | Job → `failed`; SSE error + stderr; retry button |
| Timeout (10 min) | Kill subprocess; suggest narrower query |
| Partial source failure | Warnings in progress feed; continue with available sources |

### Synthesis failures

| Scenario | Behavior |
|----------|----------|
| No LLM API key | Block at submit with setup prompt |
| LLM error | Retry once; on failure show raw research with *"Synthesis failed"* |
| Malformed output | Save and display with warning banner |

### Network / client

| Scenario | Behavior |
|----------|----------|
| SSE disconnect | Reconnect with `Last-Event-ID`; replay from `job_events` |
| Navigate away | Job continues server-side; reconnect on return |
| Duplicate submit | Debounce; same query within 30s returns in-progress job |

### Startup

- `GET /api/health` validates Python, engine, and critical config
- Home page shows setup instructions if health check fails

### Logging

- Backend logs to `data/logs/` (rotating, gitignored)
- No user-facing log viewer in v1

## Testing & Local Dev

### Local dev

```bash
git submodule update --init
cd backend && uv sync
cd frontend && npm install
make dev    # FastAPI :8000 + Next.js :3000
```

### Test layers

| Layer | Scope | Tooling |
|-------|-------|---------|
| Backend unit | Job state, SSE formatting, SQLite | pytest |
| Backend integration | Subprocess invocation, stdout parsing | pytest (mocked in CI) |
| Synthesis | Prompt assembly, response parsing | pytest + fixtures |
| Frontend unit | SearchBar, BriefRenderer, SSE hook | Vitest |
| Frontend E2E | Search flow navigation | Playwright (stubbed backend in CI) |
| Manual E2E | Real engine + keys | README documented; not in CI |

### CI priorities

1. Job lifecycle state transitions
2. SSE reconnect + event replay
3. BriefRenderer citation links and badge
4. Health check for missing Python/engine

## Future Extensions (post-v1)

- Settings UI for API keys
- Search history sidebar and saved briefs browser
- Auth, rate limits, and hosted deployment
- Optional token streaming during synthesis
- ELI5 mode, comparison queries, `--competitors` flag exposure

## Open Questions (resolved)

All brainstorming questions resolved:

- **Audience:** Personal first, public later
- **Output:** Full brief with LLM synthesis
- **Scope:** Minimal v1, schema ready for history
- **UI:** Perplexity-style dark
- **Architecture:** Next.js + FastAPI + engine submodule
