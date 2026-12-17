from datetime import timezone
from urllib.parse import urlsplit

from sqlalchemy import or_, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.ingestion.types import CollectedArticle
from app.models.article import Article
from app.processing.normalization import canonicalize_url
from app.processing.url_resolver import is_google_news_url
from app.schemas.article import ArticleCreate
from app.utils.publisher_country_resolver import resolve_publisher_country


async def create_article(
    db: AsyncSession,
    data: ArticleCreate,
    recovery_day=None,
    recovery_lease=None,
) -> Article:
    article = Article(**data.model_dump())

    db.add(article)
    if recovery_day is not None:
        if recovery_lease:
            # Fence stale pages and commit the stored counter with the article.
            source, token = recovery_lease
            result = await db.execute(
                text("""UPDATE ingestion_days SET inserted=inserted+1
                WHERE company_id=:company AND source_key=:source AND day=:day AND token=:token"""),
                dict(company=article.company_id, source=source, day=recovery_day, token=token),
            )
            if not result.rowcount:
                raise RuntimeError("Expired recovery lease")
        await db.flush()
        await db.execute(
            text("""INSERT INTO recovery_processing(article_id,company_id,day)
            VALUES(:id,:company,:day)"""),
            dict(id=article.id, company=article.company_id, day=recovery_day),
        )
    await db.commit()
    await db.refresh(article)
    if recovery_day:
        await db.commit()

    return article


async def find_existing_article(
    db: AsyncSession,
    source_name: str,
    external_id: str | None,
    canonical_url: str | None = None,
    company_id: int | None = None,
) -> Article | None:
    clauses = []
    if external_id:
        clauses.append((Article.source_name == source_name) & (Article.external_id == external_id))
    if canonical_url and not is_google_news_url(canonical_url):
        clauses.append(Article.canonical_url == canonical_url)

    if not clauses:
        return None

    result = await db.execute(select(Article).where(Article.company_id == company_id, or_(*clauses)))

    return result.scalars().first()


def _normalize_published_at(value):
    if value is None:
        return None
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def _resolve_canonical_url(data: CollectedArticle) -> str | None:
    if data.canonical_url:
        normalized = canonicalize_url(data.canonical_url)
        if normalized and not is_google_news_url(normalized):
            return normalized
    if data.url and not is_google_news_url(data.url):
        normalized = canonicalize_url(data.url)
        return normalized or None
    return None


async def save_collected_article(
    db: AsyncSession,
    data: CollectedArticle,
    *,
    recovery_day=None,
    recovery_lease=None,
    company_id: int | None = None,
) -> tuple[Article, bool]:
    resolved_canonical = _resolve_canonical_url(data)

    if (
        isinstance(db, AsyncSession)
        and db.get_bind().dialect.name == "postgresql"
        and resolved_canonical
    ):
        # Preserve legacy duplicate rows while serializing live and replay writes.
        await db.execute(
            text("SELECT pg_advisory_xact_lock(hashtextextended(:key,0))"),
            {"key": f"{company_id}:{resolved_canonical}"},
        )
    existing = await find_existing_article(
        db,
        company_id=company_id,
        source_name=data.source_name,
        external_id=data.external_id,
        canonical_url=resolved_canonical,
    )

    if existing is not None:
        if isinstance(db, AsyncSession):
            await db.commit()
        return existing, False

    try:
        domain = urlsplit(resolved_canonical or data.url).hostname or ""
    except ValueError:
        domain = ""

    country_res = resolve_publisher_country(
        publisher_name=data.source_name,
        publisher_domain=domain,
        canonical_url=resolved_canonical or data.canonical_url,
    )

    payload = data.model_dump()
    payload["published_at"] = _normalize_published_at(data.published_at)
    payload["canonical_url"] = resolved_canonical
    payload["publisher_country_code"] = country_res.country_code
    payload["publisher_country_name"] = country_res.country_name
    payload["publisher_country_method"] = country_res.method

    article_data = ArticleCreate(
        company_id=company_id,
        **payload,
    )

    try:
        article = await create_article(
            db,
            article_data,
            **(
                {"recovery_day": recovery_day, "recovery_lease": recovery_lease} if recovery_day else {}
            ),
        )

        return article, True

    except IntegrityError:
        await db.rollback()
        if data.external_id is None:
            raise

        existing = await find_existing_article(
            db,
            company_id=company_id,
            source_name=data.source_name,
            external_id=data.external_id,
            canonical_url=resolved_canonical,
        )

        if existing is None:
            raise

        return existing, False


async def get_article(
    db: AsyncSession,
    article_id: int,
) -> Article | None:
    result = await db.execute(select(Article).where(Article.id == article_id))

    return result.scalar_one_or_none()


async def list_articles(
    db: AsyncSession,
    limit: int = 100,
) -> list[Article]:
    result = await db.execute(
        select(Article)
        .order_by(
            Article.collected_at.desc(),
            Article.id.desc(),
        )
        .limit(limit)
    )

    return list(result.scalars().all())
