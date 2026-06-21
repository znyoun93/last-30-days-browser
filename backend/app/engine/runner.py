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
