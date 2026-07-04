from typing import List, Optional, Tuple

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.comment import Comment
from app.models.employee import Employee
from app.models.page import Page
from app.models.post import Post
from app.services.scraper import ScrapedPage


class PageRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_by_page_id(self, page_id: str) -> Optional[Page]:
        stmt = (
            select(Page)
            .options(selectinload(Page.employees), selectinload(Page.posts).selectinload(Post.comments))
            .where(Page.page_id == page_id)
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def search(
        self,
        name: Optional[str] = None,
        industry: Optional[str] = None,
        min_followers: Optional[int] = None,
        max_followers: Optional[int] = None,
        page: int = 1,
        size: int = 10,
    ) -> Tuple[List[Page], int]:
        stmt = select(Page)
        conditions = []

        if name:
            conditions.append(Page.name.ilike(f"%{name}%"))
        if industry:
            conditions.append(Page.industry.ilike(f"%{industry}%"))
        if min_followers is not None:
            conditions.append(Page.follower_count >= min_followers)
        if max_followers is not None:
            conditions.append(Page.follower_count <= max_followers)

        for condition in conditions:
            stmt = stmt.where(condition)

        count_stmt = select(func.count()).select_from(stmt.subquery())
        total = (await self.db.execute(count_stmt)).scalar_one()

        stmt = stmt.order_by(Page.follower_count.desc()).offset((page - 1) * size).limit(size)
        result = await self.db.execute(stmt)
        return list(result.scalars().all()), total

    async def create_from_scrape(self, scraped: ScrapedPage) -> Page:
        page = Page(
            page_id=scraped.page_id,
            linkedin_id=scraped.linkedin_id,
            name=scraped.name,
            url=scraped.url,
            profile_picture_url=scraped.profile_picture_url,
            description=scraped.description,
            website=scraped.website,
            industry=scraped.industry,
            follower_count=scraped.follower_count,
            head_count=scraped.head_count,
            specialities=scraped.specialities,
            headquarters=scraped.headquarters,
            founded=scraped.founded,
        )

        for emp in scraped.employees:
            page.employees.append(Employee(**emp))

        for post_data in scraped.posts:
            comments_data = post_data.pop("comments", [])
            post = Post(**post_data)
            for comment_data in comments_data:
                post.comments.append(Comment(**comment_data))
            page.posts.append(post)

        self.db.add(page)
        await self.db.commit()
        await self.db.refresh(page)
        return await self.get_by_page_id(page.page_id)

    async def delete(self, page: Page):
        await self.db.delete(page)
        await self.db.commit()

    async def update_ai_summary(self, page: Page, summary: str):
        page.ai_summary = summary
        await self.db.commit()

    async def get_employees_paginated(self, page: Page, page_num: int, size: int) -> Tuple[List[Employee], int]:
        total = len(page.employees)
        start = (page_num - 1) * size
        return page.employees[start:start + size], total

    async def get_posts_paginated(self, page: Page, page_num: int, size: int) -> Tuple[List[Post], int]:
        sorted_posts = sorted(page.posts, key=lambda p: p.posted_at or p.scraped_at, reverse=True)
        total = len(sorted_posts)
        start = (page_num - 1) * size
        return sorted_posts[start:start + size], total
