import math
from typing import List, Sequence, TypeVar

from app.schemas.common import Paginated

T = TypeVar("T")


def paginate(items: Sequence[T], total: int, page: int, size: int) -> Paginated:
    pages = math.ceil(total / size) if size else 0
    return Paginated(total=total, page=page, size=size, pages=pages, items=list(items))
