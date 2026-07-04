from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.exceptions import PageNotFoundError, PostNotFoundError
from app.repositories.page_repository import PageRepository
from app.schemas.comment import CommentOut
from app.schemas.common import Paginated
from app.schemas.employee import EmployeeOut
from app.schemas.page import PageDetailOut, PageOut, PageSummary
from app.schemas.post import PostDetailOut, PostOut
from app.services.ai_summary import ai_summary_service
from app.services.cache import cache_service
from app.services.scraper import scraper_service
from app.services.storage import storage_service
from app.utils.pagination import paginate

router = APIRouter(prefix="/api/v1/pages", tags=["pages"])


async def _get_or_scrape_page(page_id: str, db: AsyncSession, force_refresh: bool = False):
    repo = PageRepository(db)
    page = None if force_refresh else await repo.get_by_page_id(page_id)

    if page is None:
        scraped = await scraper_service.scrape_page(page_id)
        scraped.profile_picture_url = await storage_service.mirror_image(scraped.profile_picture_url)
        for post in scraped.posts:
            if post.get("image_url"):
                post["image_url"] = await storage_service.mirror_image(post["image_url"])

        if force_refresh:
            existing = await repo.get_by_page_id(page_id)
            if existing:
                await repo.delete(existing)

        page = await repo.create_from_scrape(scraped)

    if page is None:
        raise PageNotFoundError(page_id)

    return page


@router.get("", response_model=Paginated[PageOut])
async def list_pages(
    name: Optional[str] = Query(default=None, description="Search pages by name"),
    industry: Optional[str] = Query(default=None),
    min_followers: Optional[int] = Query(default=None, ge=0),
    max_followers: Optional[int] = Query(default=None, ge=0),
    page: int = Query(default=1, ge=1),
    size: int = Query(default=10, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    repo = PageRepository(db)
    items, total = await repo.search(
        name=name,
        industry=industry,
        min_followers=min_followers,
        max_followers=max_followers,
        page=page,
        size=size,
    )
    return paginate([PageOut.model_validate(i) for i in items], total, page, size)


@router.get("/{page_id}", response_model=PageDetailOut)
async def get_page(page_id: str, db: AsyncSession = Depends(get_db)):
    cache_key = f"page:{page_id}"
    cached = await cache_service.get(cache_key)
    if cached:
        return cached

    try:
        page = await _get_or_scrape_page(page_id, db)
    except Exception:
        raise HTTPException(status_code=404, detail=f"Page '{page_id}' could not be found or scraped")

    result = PageDetailOut.model_validate(page)
    await cache_service.set(cache_key, result.model_dump())
    return result


@router.post("/{page_id}/refresh", response_model=PageDetailOut)
async def refresh_page(page_id: str, db: AsyncSession = Depends(get_db)):
    try:
        page = await _get_or_scrape_page(page_id, db, force_refresh=True)
    except Exception:
        raise HTTPException(status_code=404, detail=f"Page '{page_id}' could not be refreshed")

    await cache_service.delete(f"page:{page_id}")
    return PageDetailOut.model_validate(page)


@router.get("/{page_id}/employees", response_model=Paginated[EmployeeOut])
async def get_page_employees(
    page_id: str,
    page: int = Query(default=1, ge=1),
    size: int = Query(default=10, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    repo = PageRepository(db)
    db_page = await repo.get_by_page_id(page_id)
    if db_page is None:
        raise HTTPException(status_code=404, detail=f"Page '{page_id}' not found in database")

    items, total = await repo.get_employees_paginated(db_page, page, size)
    return paginate([EmployeeOut.model_validate(i) for i in items], total, page, size)


@router.get("/{page_id}/posts", response_model=Paginated[PostOut])
async def get_page_posts(
    page_id: str,
    page: int = Query(default=1, ge=1),
    size: int = Query(default=10, ge=1, le=25),
    db: AsyncSession = Depends(get_db),
):
    repo = PageRepository(db)
    db_page = await repo.get_by_page_id(page_id)
    if db_page is None:
        raise HTTPException(status_code=404, detail=f"Page '{page_id}' not found in database")

    items, total = await repo.get_posts_paginated(db_page, page, size)
    return paginate([PostOut.model_validate(i) for i in items], total, page, size)


@router.get("/{page_id}/posts/{post_id}", response_model=PostDetailOut)
async def get_post_detail(page_id: str, post_id: int, db: AsyncSession = Depends(get_db)):
    repo = PageRepository(db)
    db_page = await repo.get_by_page_id(page_id)
    if db_page is None:
        raise HTTPException(status_code=404, detail=f"Page '{page_id}' not found in database")

    post = next((p for p in db_page.posts if p.id == post_id), None)
    if post is None:
        raise HTTPException(status_code=404, detail=f"Post '{post_id}' not found for page '{page_id}'")

    return PostDetailOut.model_validate(post)


@router.get("/{page_id}/posts/{post_id}/comments", response_model=Paginated[CommentOut])
async def get_post_comments(
    page_id: str,
    post_id: int,
    page: int = Query(default=1, ge=1),
    size: int = Query(default=10, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    repo = PageRepository(db)
    db_page = await repo.get_by_page_id(page_id)
    if db_page is None:
        raise HTTPException(status_code=404, detail=f"Page '{page_id}' not found in database")

    post = next((p for p in db_page.posts if p.id == post_id), None)
    if post is None:
        raise HTTPException(status_code=404, detail=f"Post '{post_id}' not found for page '{page_id}'")

    total = len(post.comments)
    start = (page - 1) * size
    items = post.comments[start:start + size]
    return paginate([CommentOut.model_validate(i) for i in items], total, page, size)


@router.get("/{page_id}/ai-summary", response_model=PageSummary)
async def get_ai_summary(page_id: str, db: AsyncSession = Depends(get_db)):
    repo = PageRepository(db)
    db_page = await repo.get_by_page_id(page_id)
    if db_page is None:
        raise HTTPException(status_code=404, detail=f"Page '{page_id}' not found in database")

    if not db_page.ai_summary:
        summary = await ai_summary_service.generate_summary(db_page)
        await repo.update_ai_summary(db_page, summary)
        db_page.ai_summary = summary

    return PageSummary(page_id=page_id, ai_summary=db_page.ai_summary)
