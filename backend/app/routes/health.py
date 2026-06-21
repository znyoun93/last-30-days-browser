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
