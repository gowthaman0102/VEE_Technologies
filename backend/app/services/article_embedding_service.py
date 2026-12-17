from dataclasses import dataclass
from datetime import datetime, timezone
from html import unescape
import re

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.embeddings import EmbeddingProvider
from app.embeddings.factory import get_embedding_provider
from app.models.article import Article
from app.services.article_service import get_article


@dataclass
class ArticleEmbeddingResult:
    article_id: int
    status: str
    model: str | None = None
    dimensions: int | None = None
    error: str | None = None


async def embed_article(
    db: AsyncSession,
    article: Article,
    *,
    provider: EmbeddingProvider | None = None,
) -> ArticleEmbeddingResult:
    if article.extraction_status != "success":
        article.embedding = None
        article.embedding_model = None
        article.embedding_status = "skipped"
        article.embedding_error = (
            "Article extraction must be successful before embedding."
        )
        article.embedded_at = datetime.now(timezone.utc)

        await db.commit()
        await db.refresh(article)

        return ArticleEmbeddingResult(
            article_id=article.id,
            status="skipped",
            error=article.embedding_error,
        )

    cleaned_content = (article.cleaned_content or "").strip()

    if not cleaned_content:
        article.embedding = None
        article.embedding_model = None
        article.embedding_status = "skipped"
        article.embedding_error = (
            "Article cleaned content is empty."
        )
        article.embedded_at = datetime.now(timezone.utc)

        await db.commit()
        await db.refresh(article)

        return ArticleEmbeddingResult(
            article_id=article.id,
            status="skipped",
            error=article.embedding_error,
        )

    embedding_provider = provider or get_embedding_provider()

    try:
        result = await embedding_provider.embed_text(
            cleaned_content
        )
    except Exception as exc:
        article.embedding = None
        article.embedding_model = None
        article.embedding_status = "failed"
        article.embedding_error = (
            f"Embedding generation failed: "
            f"{type(exc).__name__}"
        )
        article.embedded_at = datetime.now(timezone.utc)

        await db.commit()
        await db.refresh(article)

        return ArticleEmbeddingResult(
            article_id=article.id,
            status="failed",
            error=article.embedding_error,
        )

    article.embedding = result.vector
    article.embedding_model = result.model
    article.embedding_status = "success"
    article.embedding_error = None
    article.embedded_at = datetime.now(timezone.utc)

    await db.commit()
    await db.refresh(article)

    return ArticleEmbeddingResult(
        article_id=article.id,
        status="success",
        model=result.model,
        dimensions=result.dimensions,
    )


async def embed_article_by_id(
    db: AsyncSession,
    article_id: int,
    *,
    provider: EmbeddingProvider | None = None,
) -> ArticleEmbeddingResult | None:
    article = await get_article(
        db,
        article_id,
    )

    if article is None:
        return None

    return await embed_article(
        db,
        article,
        provider=provider,
    )


def build_search_embedding_text(article: Article) -> str:
    """Build immediate embedding text from full content or title/description."""
    cleaned = (article.cleaned_content or "").strip()
    if cleaned:
        return cleaned

    parts: list[str] = []
    if article.title and article.title.strip():
        parts.append(article.title.strip())
    if article.description and article.description.strip():
        plain_desc = unescape(re.sub(r"<[^>]*>", " ", article.description)).strip()
        plain_desc = re.sub(r"\s+", " ", plain_desc)
        if plain_desc and plain_desc.lower() not in (article.title or "").lower():
            parts.append(plain_desc)
    if article.source_name and article.source_name.strip():
        parts.append(article.source_name.strip())
    return "\n\n".join(parts).strip()


async def ensure_articles_embedded(
    db: AsyncSession,
    article_ids: list[int],
    *,
    provider: EmbeddingProvider | None = None,
) -> int:
    """Ensure newly ingested or pending articles are immediately semantically searchable."""
    if not article_ids:
        return 0

    rows = list(
        (
            await db.scalars(
                select(Article).where(
                    Article.id.in_(article_ids),
                    (Article.embedding.is_(None)) | (Article.embedding_status != "success"),
                )
            )
        ).all()
    )
    if not rows:
        return 0

    embeddable: list[tuple[Article, str]] = []
    for article in rows:
        text = build_search_embedding_text(article)
        if text:
            embeddable.append((article, text))

    if not embeddable:
        return 0

    embedding_provider = provider or get_embedding_provider()
    texts = [text for _, text in embeddable]
    if hasattr(embedding_provider, "embed_texts"):
        results = await embedding_provider.embed_texts(texts)
    else:
        results = [await embedding_provider.embed_text(text) for text in texts]
    now = datetime.now(timezone.utc)
    updated = 0
    for (article, _), res in zip(embeddable, results):
        article.embedding = res.vector
        article.embedding_model = res.model
        article.embedding_status = "success"
        article.embedding_error = None
        article.embedded_at = now
        updated += 1

    await db.commit()
    return updated
