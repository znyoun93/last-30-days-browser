import subprocess

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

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
