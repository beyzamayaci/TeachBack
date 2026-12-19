from datetime import datetime

from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, Index, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.core.time import utcnow


class UserProfile(Base):
    """What a student told us about their school. The *_key columns are normalised copies used only for grouping."""

    __tablename__ = "user_profiles"
    __table_args__ = (Index("idx_user_profiles_group", "university_key", "department_key"),)

    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    university: Mapped[str] = mapped_column(String(150), nullable=False, default="", server_default="")
    department: Mapped[str] = mapped_column(String(150), nullable=False, default="", server_default="")
    university_key: Mapped[str] = mapped_column(String(150), nullable=False, default="", server_default="")
    department_key: Mapped[str] = mapped_column(String(150), nullable=False, default="", server_default="")
    year: Mapped[str] = mapped_column(String(30), nullable=False, default="", server_default="")
    semester: Mapped[str] = mapped_column(String(30), nullable=False, default="", server_default="")
    past_courses: Mapped[list | None] = mapped_column(JSON, nullable=True)
    share_with_community: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default="1")
    updated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow, onupdate=utcnow)
