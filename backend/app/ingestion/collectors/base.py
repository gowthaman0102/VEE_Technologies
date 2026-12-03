from abc import ABC, abstractmethod
from datetime import datetime

from app.ingestion.types import CollectedArticle


class SourceWarningError(RuntimeError):
    """Non-fatal source warning (e.g. plan limit or upstream rate limit)."""


class BaseCollector(ABC):
    @abstractmethod
    async def collect(
        self,
        since: datetime | None = None,
        until: datetime | None = None,
    ) -> list[CollectedArticle]:
        """Collect articles from a news source."""
        raise NotImplementedError
