from fastapi import Request, APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from app.models.company import Company
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.schemas.company import (
    ActiveCompanyResponse,
    CompanyCreate,
    CompanyResponse,
)
from app.schemas.company_context import (
    CompanyContextCreate,
    CompanyContextResponse,
)
from app.schemas.client_configuration import (
    ClientConfiguration,
    ClientConfigurationUpdate,
)
from app.schemas.company_relevance import (
    ArticleRelevanceResponse,
    CompanySemanticRelevanceRequest,
    CompanySemanticRelevanceResponse,
)
from app.services.client_service import get_client
from app.services.active_company_profile_service import (
    get_active_company_profile,
)
from app.services.company_context_service import (
    create_company_context,
    get_company_context,
)
from app.services.company_service import (
    create_company,
    get_company,
    list_companies,
)
from app.services.company_relevance_service import (
    score_company_article_relevance,
)
from app.services.client_configuration_service import (
    ConfigurationConflict,
    get_client_config,
    update_client_config,
)


router = APIRouter(prefix="/companies", tags=["Companies"])


@router.get("/active", response_model=ActiveCompanyResponse)
async def get_active_company_endpoint(
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> ActiveCompanyResponse:
    company_ids = getattr(request.state, "company_ids", None)
    if company_ids is not None:
        stmt = select(Company).where(Company.id.in_(company_ids), Company.is_active.is_(True))
        selected = getattr(request.state, "selected_company", None)
        if selected is not None:
            stmt = stmt.where(Company.id == selected)
        company = await db.scalar(stmt.order_by(Company.id).limit(1))
        if company is None:
            raise HTTPException(404, "No authorized company available.")
        return ActiveCompanyResponse(id=company.id, name=company.name)
    profile = await get_active_company_profile(db)
    if profile is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No active company configured.",
        )
    return ActiveCompanyResponse(
        id=profile.company_id,
        name=profile.company_name,
    )


@router.post(
    "",
    response_model=CompanyResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_company_endpoint(
    data: CompanyCreate,
    db: AsyncSession = Depends(get_db),
) -> CompanyResponse:
    client = await get_client(db, data.client_id)

    if client is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Client not found.",
        )

    try:
        return await create_company(db, data)
    except IntegrityError:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Unable to create company because of a data conflict.",
        )


@router.get(
    "",
    response_model=list[CompanyResponse],
)
async def list_companies_endpoint(
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> list[CompanyResponse]:
    company_ids = getattr(request.state, "company_ids", None)
    if company_ids is not None:
        return list((await db.scalars(select(Company).where(Company.id.in_(company_ids)).order_by(Company.id))).all())
    return await list_companies(db)


@router.get(
    "/{company_id}",
    response_model=CompanyResponse,
)
async def get_company_endpoint(
    company_id: int,
    db: AsyncSession = Depends(get_db),
) -> CompanyResponse:
    company = await get_company(db, company_id)

    if company is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Company not found.",
        )

    return company


@router.post(
    "/{company_id}/context",
    response_model=CompanyContextResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_company_context_endpoint(
    company_id: int,
    data: CompanyContextCreate,
    db: AsyncSession = Depends(get_db),
) -> CompanyContextResponse:
    company = await get_company(db, company_id)

    if company is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Company not found.",
        )

    try:
        return await create_company_context(
            db,
            company_id,
            data,
        )
    except IntegrityError:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="One or more context values already exist.",
        )


@router.get(
    "/{company_id}/context",
    response_model=CompanyContextResponse,
)
async def get_company_context_endpoint(
    company_id: int,
    db: AsyncSession = Depends(get_db),
) -> CompanyContextResponse:
    company = await get_company(db, company_id)

    if company is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Company not found.",
        )

    return await get_company_context(
        db,
        company_id,
    )


@router.get(
    "/{company_id}/configuration",
    response_model=ClientConfiguration,
)
async def get_company_configuration_endpoint(
    company_id: int,
    db: AsyncSession = Depends(get_db),
) -> ClientConfiguration:
    try:
        return await get_client_config(db, company_id)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc


@router.put(
    "/{company_id}/configuration",
    response_model=ClientConfiguration,
)
async def update_company_configuration_endpoint(
    request: Request,
    company_id: int,
    data: ClientConfigurationUpdate,
    db: AsyncSession = Depends(get_db),
) -> ClientConfiguration:
    try:
        return await update_client_config(db, company_id, data, actor=getattr(request.state, "actor", "local-development"))
    except ConfigurationConflict as exc:
        await db.rollback()
        raise HTTPException(
            status_code=409, detail="Reload the latest configuration before saving thresholds."
        ) from exc
    except SQLAlchemyError as exc:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Company configuration could not be saved.",
        ) from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc

@router.post(
    "/{company_id}/semantic-relevance",
    response_model=CompanySemanticRelevanceResponse,
)
async def get_company_semantic_relevance_endpoint(
    company_id: int,
    data: CompanySemanticRelevanceRequest,
    db: AsyncSession = Depends(get_db),
) -> CompanySemanticRelevanceResponse:
    result = await score_company_article_relevance(
        db,
        company_id=company_id,
        limit=data.limit,
        threshold=data.threshold,
    )

    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Company not found.",
        )

    relevant_count = sum(
        1
        for item in result.results
        if item.is_relevant
    )

    return CompanySemanticRelevanceResponse(
        company_id=result.company_id,
        company_name=result.company_name,
        threshold=result.threshold,
        context_text=result.context_text,
        count=len(result.results),
        relevant_count=relevant_count,
        results=[
            ArticleRelevanceResponse(
                article_id=item.article_id,
                title=item.title,
                source_name=item.source_name,
                url=item.url,
                published_at=item.published_at,
                distance=item.distance,
                similarity=item.similarity,
                is_relevant=item.is_relevant,
            )
            for item in result.results
        ],
    )
