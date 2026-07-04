from datetime import datetime

from sqlalchemy import JSON, DateTime, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Page(Base):
    __tablename__ = "pages"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    page_id: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    linkedin_id: Mapped[str] = mapped_column(String(255), nullable=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    url: Mapped[str] = mapped_column(String(512), nullable=True)
    profile_picture_url: Mapped[str] = mapped_column(String(1024), nullable=True)
    description: Mapped[str] = mapped_column(Text, nullable=True)
    website: Mapped[str] = mapped_column(String(512), nullable=True)
    industry: Mapped[str] = mapped_column(String(255), nullable=True, index=True)
    follower_count: Mapped[int] = mapped_column(Integer, default=0, index=True)
    head_count: Mapped[str] = mapped_column(String(100), nullable=True)
    specialities: Mapped[list] = mapped_column(JSON, nullable=True, default=list)
    headquarters: Mapped[str] = mapped_column(String(255), nullable=True)
    founded: Mapped[str] = mapped_column(String(50), nullable=True)
    ai_summary: Mapped[str] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())

    employees: Mapped[list["Employee"]] = relationship(
        back_populates="page", cascade="all, delete-orphan", lazy="selectin"
    )
    posts: Mapped[list["Post"]] = relationship(
        back_populates="page", cascade="all, delete-orphan", lazy="selectin"
    )
