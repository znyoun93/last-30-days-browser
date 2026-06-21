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

## Manual E2E

1. Export `OPENAI_API_KEY` or `LAST30DAYS_LLM_API_KEY`
2. Run `make dev`
3. Search `OpenClaw`
4. Confirm progress sources update on `/search/{id}`
5. Confirm brief renders on `/brief/{id}`
6. Export HTML and open in browser
