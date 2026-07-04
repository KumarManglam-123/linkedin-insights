from typing import Optional

from pydantic import BaseModel, ConfigDict


class EmployeeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    designation: Optional[str] = None
    profile_url: Optional[str] = None
    profile_picture_url: Optional[str] = None
