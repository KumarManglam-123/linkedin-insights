from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict


class CommentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    author_name: Optional[str] = None
    author_url: Optional[str] = None
    content: Optional[str] = None
    commented_at: Optional[datetime] = None
