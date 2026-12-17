from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass(frozen=True)
class EmbeddingResult:
    vector: list[float]
    model: str
    dimensions: int


class EmbeddingProvider(ABC):
    @abstractmethod
    async def embed_text(self, text: str) -> EmbeddingResult:
        """Generate an embedding for a single text input."""
        raise NotImplementedError

    async def embed_texts(self, texts: list[str]) -> list[EmbeddingResult]:
        """Generate embeddings for multiple text inputs."""
        return [await self.embed_text(text) for text in texts]
