import asyncio

from sentence_transformers import SentenceTransformer

from app.embeddings.base import EmbeddingProvider, EmbeddingResult


class SentenceTransformerEmbeddingProvider(EmbeddingProvider):
    """Local, free embedding provider using sentence-transformers."""

    def __init__(
        self,
        model_name: str = "sentence-transformers/all-MiniLM-L6-v2",
    ) -> None:
        self.model_name = model_name
        try:
            self.model = SentenceTransformer(model_name, local_files_only=True)
        except Exception:
            self.model = SentenceTransformer(model_name)

        dimensions = self.model.get_embedding_dimension()

        if dimensions is None or dimensions <= 0:
            raise ValueError(
                "Unable to determine sentence-transformer embedding dimensions."
            )

        self.dimensions = dimensions

    async def embed_text(self, text: str) -> EmbeddingResult:
        results = await self.embed_texts([text])
        return results[0]

    async def embed_texts(self, texts: list[str]) -> list[EmbeddingResult]:
        normalized = [text.strip() for text in texts]
        if any(not item for item in normalized):
            raise ValueError("Text cannot be empty.")
        if not normalized:
            return []

        vectors = await asyncio.to_thread(
            self.model.encode,
            normalized,
            normalize_embeddings=True,
            batch_size=64,
            show_progress_bar=False,
        )

        results: list[EmbeddingResult] = []
        for vector in vectors:
            vector_list = [float(value) for value in vector.tolist()]
            if len(vector_list) != self.dimensions:
                raise ValueError(
                    "Embedding dimensions do not match the loaded model."
                )
            results.append(
                EmbeddingResult(
                    vector=vector_list,
                    model=self.model_name,
                    dimensions=self.dimensions,
                )
            )
        return results
