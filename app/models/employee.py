from sqlalchemy import ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Employee(Base):
    __tablename__ = "employees"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    page_id: Mapped[int] = mapped_column(ForeignKey("pages.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    designation: Mapped[str] = mapped_column(String(255), nullable=True)
    profile_url: Mapped[str] = mapped_column(String(512), nullable=True)
    profile_picture_url: Mapped[str] = mapped_column(String(1024), nullable=True)

    page: Mapped["Page"] = relationship(back_populates="employees")
