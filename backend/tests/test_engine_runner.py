import asyncio
from pathlib import Path
from unittest.mock import AsyncMock, patch

import pytest

from app.engine.runner import EngineRunner, EngineRunResult


@pytest.mark.asyncio
async def test_runner_collects_stdout_and_events(tmp_path):
    script = tmp_path / "last30days.py"
    script.write_text("print('badge')\n", encoding="utf-8")

    stdout_lines = [b"badge line\n", b""]
    stderr_lines = [
        "✓ Reddit: 3 results\n".encode(),
        "✓ Research complete (1.2s) - Reddit: 3 results\n".encode(),
        b"",
    ]

    async def fake_exec(*args, **kwargs):
        process = AsyncMock()
        process.returncode = 0

        async def stdout_readline():
            return stdout_lines.pop(0) if stdout_lines else b""

        async def stderr_readline():
            return stderr_lines.pop(0) if stderr_lines else b""

        process.stdout = AsyncMock()
        process.stdout.readline = stdout_readline
        process.stderr = AsyncMock()
        process.stderr.readline = stderr_readline
        process.wait = AsyncMock()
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
