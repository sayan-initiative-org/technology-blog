from __future__ import annotations

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db, get_search_client
from app.core.search import MeilisearchClient
from app.dependencies import require_admin
from app.dao import article_dao
from app.schemas.article import ArticleAdminResponse, ArticleCardSchema, ArticleUpdateSchema
from app.services import article_service
from app.services.article_service import _remove_from_meilisearch, _sync_to_meilisearch
from app.services.exceptions import ArticleNotFound, ConflictError, ValidationError
from app.services.mappers import to_admin_response, to_card

router = APIRouter(tags=["admin"])


@router.post(
    "/articles",
    response_model=ArticleAdminResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a blank draft article (admin)",
    description="Creates an empty draft article with title 'Untitled'. Returns the new article so the client can navigate to its editor.",
    dependencies=[Depends(require_admin)],
)
async def admin_create_article(
    db: AsyncSession = Depends(get_db),
) -> ArticleAdminResponse:
    article = await article_service.admin_create_empty(db)
    return to_admin_response(article)


@router.get(
    "/articles",
    response_model=list[ArticleCardSchema],
    summary="List articles (admin)",
    description="Returns all articles. Use ?status=published, ?status=draft, or ?status=deleted to filter.",
    dependencies=[Depends(require_admin)],
)
async def admin_list_articles(
    status_filter: str | None = Query(default=None, alias="status"),
    db: AsyncSession = Depends(get_db),
) -> list[ArticleCardSchema]:
    if status_filter == "deleted":
        articles = await article_dao.get_deleted_by_status(db, None)
    else:
        articles = await article_dao.get_all_by_status(db, status_filter)
    return [to_card(a) for a in articles]


@router.get(
    "/articles/{article_id}",
    response_model=ArticleAdminResponse,
    summary="Get full article details (admin)",
    description="Returns all article fields including draft content and file metadata.",
    dependencies=[Depends(require_admin)],
)
async def admin_get_article(
    article_id: str,
    db: AsyncSession = Depends(get_db),
) -> ArticleAdminResponse:
    try:
        article = await article_service.admin_get(db, article_id)
    except ArticleNotFound:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "not_found", "message": "Article not found"},
        )
    return to_admin_response(article)


async def _do_update_article(article_id: str, payload: ArticleUpdateSchema, db: AsyncSession) -> ArticleAdminResponse:
    try:
        article = await article_service.admin_update(db, article_id, payload)
    except ArticleNotFound:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "not_found", "message": "Article not found"},
        )
    except ConflictError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"code": "conflict", "message": "Content was updated elsewhere"},
        )
    return to_admin_response(article)


_update_description = (
    "Partially updates article fields. "
    "If quarter_theme_title is provided, a Quarter record is upserted for the current year/quarter. "
    "Supply the updated_at value from the last GET to enable last-write-wins conflict detection — "
    "returns 409 if the article was updated by another request since you last read it."
)


@router.patch(
    "/articles/{article_id}",
    response_model=ArticleAdminResponse,
    summary="Update draft article fields (admin)",
    description=_update_description,
    dependencies=[Depends(require_admin)],
)
async def admin_update_article_patch(
    article_id: str,
    payload: ArticleUpdateSchema,
    db: AsyncSession = Depends(get_db),
) -> ArticleAdminResponse:
    return await _do_update_article(article_id, payload, db)


@router.put(
    "/articles/{article_id}",
    response_model=ArticleAdminResponse,
    summary="Update draft article fields (admin, PUT alias)",
    description=_update_description,
    dependencies=[Depends(require_admin)],
)
async def admin_update_article_put(
    article_id: str,
    payload: ArticleUpdateSchema,
    db: AsyncSession = Depends(get_db),
) -> ArticleAdminResponse:
    return await _do_update_article(article_id, payload, db)


@router.post(
    "/articles/{article_id}/publish",
    response_model=ArticleAdminResponse,
    summary="Publish an article (admin)",
    description=(
        "Sets the article to published status and records published_at. "
        "Validates that title and summary are present. "
        "Auto-assigns a quarter based on published_at if not already set. "
        "Fires a background task to sync the article to Meilisearch."
    ),
    dependencies=[Depends(require_admin)],
)
async def admin_publish_article(
    article_id: str,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    search_client: MeilisearchClient = Depends(get_search_client),
) -> ArticleAdminResponse:
    try:
        article = await article_service.admin_publish(db, article_id)
    except ArticleNotFound:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "not_found", "message": "Article not found"},
        )
    except ValidationError:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={
                "code": "validation_error",
                "message": "title and summary are required before publishing",
            },
        )

    # Background task: sync to Meilisearch (non-blocking)
    background_tasks.add_task(_sync_to_meilisearch, search_client, article)

    return to_admin_response(article)


@router.post(
    "/articles/{article_id}/unpublish",
    response_model=ArticleAdminResponse,
    summary="Unpublish an article (admin)",
    description=(
        "Reverts the article to draft status and clears published_at. "
        "Fires a background task to remove the article from the Meilisearch index."
    ),
    dependencies=[Depends(require_admin)],
)
async def admin_unpublish_article(
    article_id: str,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    search_client: MeilisearchClient = Depends(get_search_client),
) -> ArticleAdminResponse:
    try:
        article = await article_service.admin_unpublish(db, article_id)
    except ArticleNotFound:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "not_found", "message": "Article not found"},
        )

    # Background task: remove from Meilisearch (non-blocking)
    background_tasks.add_task(_remove_from_meilisearch, search_client, article_id)

    return to_admin_response(article)


@router.delete(
    "/articles/{article_id}",
    response_model=ArticleAdminResponse,
    summary="Soft-delete a draft article (admin)",
    description=(
        "Marks an article as soft-deleted by setting deleted_at timestamp. "
        "The article remains in the database but is excluded from normal queries. "
        "Only draft articles can be soft-deleted. "
        "Use POST /articles/{article_id}/restore to un-delete."
    ),
    dependencies=[Depends(require_admin)],
)
async def admin_delete_article(
    article_id: str,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    search_client: MeilisearchClient = Depends(get_search_client),
) -> ArticleAdminResponse:
    try:
        article = await article_service.admin_soft_delete(db, article_id)
    except ArticleNotFound:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "not_found", "message": "Article not found"},
        )

    # Background task: remove from Meilisearch if it was published (non-blocking)
    if article.status == "published":
        background_tasks.add_task(_remove_from_meilisearch, search_client, article_id)

    return to_admin_response(article)


@router.delete(
    "/articles/{article_id}/permanent",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Permanently delete a soft-deleted article (admin)",
    description=(
        "Hard-deletes an article from the database. The article must already be "
        "soft-deleted (deleted_at IS NOT NULL); otherwise returns 422. "
        "Also removes the article from the Meilisearch index."
    ),
    dependencies=[Depends(require_admin)],
)
async def admin_hard_delete_article(
    article_id: str,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    search_client: MeilisearchClient = Depends(get_search_client),
) -> None:
    try:
        await article_service.admin_hard_delete(db, article_id)
    except ArticleNotFound:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "not_found", "message": "Article not found"},
        )
    except ValidationError as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"code": "validation_error", "message": str(e)},
        )

    background_tasks.add_task(_remove_from_meilisearch, search_client, article_id)


@router.post(
    "/articles/{article_id}/restore",
    response_model=ArticleAdminResponse,
    summary="Restore a soft-deleted article (admin)",
    description=(
        "Restores a soft-deleted article by clearing the deleted_at timestamp. "
        "The article becomes visible in admin lists again."
    ),
    dependencies=[Depends(require_admin)],
)
async def admin_restore_article(
    article_id: str,
    db: AsyncSession = Depends(get_db),
) -> ArticleAdminResponse:
    try:
        article = await article_service.admin_restore(db, article_id)
    except ArticleNotFound:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "not_found", "message": "Article not found"},
        )

    return to_admin_response(article)
