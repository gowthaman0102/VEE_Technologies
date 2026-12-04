from datetime import datetime

from pydantic import BaseModel, Field, field_validator, model_validator

from app.ingestion.filters import ensure_utc


class SearchFilters(BaseModel):
    start: datetime | None = None
    end: datetime | None = None

    source_name: str | None = Field(
        default=None,
        max_length=200,
    )

    publisher_country_code: str | None = Field(
        default=None,
        max_length=2,
    )

    sentiment: str | None = Field(
        default=None,
        max_length=20,
    )

    risk_level: str | None = Field(
        default=None,
        max_length=20,
    )

    business_impact: str | None = Field(
        default=None,
        max_length=30,
    )

    event_type: str | None = Field(
        default=None,
        max_length=50,
    )

    event_cluster_id: int | None = Field(
        default=None,
        ge=1,
    )

    @field_validator(
        "source_name",
        "sentiment",
        "risk_level",
        "business_impact",
        "event_type",
        mode="before",
    )
    @classmethod
    def normalize_optional_text(
        cls,
        value: object,
    ) -> object:
        if not isinstance(value, str):
            return value

        normalized = value.strip()

        return normalized or None

    @field_validator("start", "end")
    @classmethod
    def normalize_time(cls, value: datetime | None) -> datetime | None:
        return ensure_utc(value) if value is not None else None

    @model_validator(mode="after")
    def validate_time_window(self) -> "SearchFilters":
        if (
            self.start is not None
            and self.end is not None
            and self.start >= self.end
        ):
            raise ValueError(
                "start must be earlier than end"
            )

        return self
