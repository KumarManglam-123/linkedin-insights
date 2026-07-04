from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict

from app.schemas.comment import CommentOut


class PostOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    post_url: Optional[str] = None
    content: Optional[str] = None
    image_url: Optional[str] = None
    likes_count: int = 0
    comments_count: int = 0
    shares_count: int = 0
    posted_at: Optional[datetime] = None


class PostDetailOut(PostOut):
    comments: List[CommentOut] = []
