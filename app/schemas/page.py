from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict

from app.schemas.employee import EmployeeOut
from app.schemas.post import PostOut


class PageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    page_id: str
    linkedin_id: Optional[str] = None
    name: str
    url: Optional[str] = None
    profile_picture_url: Optional[str] = None
    description: Optional[str] = None
    website: Optional[str] = None
    industry: Optional[str] = None
    follower_count: int = 0
    head_count: Optional[str] = None
    specialities: Optional[List[str]] = []
    headquarters: Optional[str] = None
    founded: Optional[str] = None
    ai_summary: Optional[str] = None
    updated_at: datetime


class PageDetailOut(PageOut):
    employees: List[EmployeeOut] = []
    posts: List[PostOut] = []


class PageSummary(BaseModel):
    page_id: str
    ai_summary: str
