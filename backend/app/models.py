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
