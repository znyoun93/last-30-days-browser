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
