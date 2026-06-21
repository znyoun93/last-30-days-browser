from __future__ import annotations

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
