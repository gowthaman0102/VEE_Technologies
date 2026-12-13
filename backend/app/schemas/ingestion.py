from pydantic import BaseModel, Field


class IngestionRunRequest(BaseModel):
    source_keys: list[str] | None = None
    per_source_limit: int | None = Field(
        default=None,
        ge=1,
        le=100,
    )
    max_age_days: int | None = Field(
        default=None,
        ge=1,
        le=36500,
    )


class SourceResponse(BaseModel):
    key: str
    name: str
    source_type: str
    language: str
    enabled: bool
    category: str | None = None


class SourceIngestionResponse(BaseModel):
    source_key: str
    source_name: str
    collected: int
    inserted: int
    skipped: int
    error: str | None = None
    warning: str | None = None


class IngestionRunResponse(BaseModel):
    sources: list[SourceIngestionResponse]
    total_collected: int
    total_inserted: int
    total_skipped: int
    failures: int


class CatchUpRequest(BaseModel):
    days: int | None = Field(default=None, ge=1, le=365)
    source_keys: list[str] | None = Field(default=None,max_length=32)


class CatchUpResponse(BaseModel):
    status: str
    task_id: str | None = None
    message: str


class CoverageDayResponse(BaseModel):
    sources: list[dict] = Field(default_factory=list)
    date: str
    article_count: int
    processed_count: int
    status: str


class SourceCheckpointSummary(BaseModel):
    source_key: str
    status: str
    covered_through: str | None = None
    backfill_floor: str | None = None
    last_success_at: str | None = None
    last_error: str | None = None
    windows_total: int = 0
    windows_done: int = 0


class IngestionCoverageResponse(BaseModel):
    summary: dict = Field(default_factory=dict)
    company_id: int
    days: int
    sources: list[SourceCheckpointSummary]
    coverage: list[CoverageDayResponse]

