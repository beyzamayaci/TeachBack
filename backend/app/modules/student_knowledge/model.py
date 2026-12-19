from datetime import datetime

from sqlalchemy import JSON, CheckConstraint, DateTime, Float, ForeignKey, Index, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.core.time import utcnow


class StudentConceptState(Base):
    __tablename__ = "student_concept_states"
    __table_args__ = (
        UniqueConstraint("user_id", "concept_id", name="uq_user_concept_state"),
        Index("idx_student_concept_states_user_id", "user_id"),
        Index("idx_student_concept_states_concept_id", "concept_id"),
        CheckConstraint("mastery_score >= 0 AND mastery_score <= 100", name="chk_states_score"),
        CheckConstraint(
            "status IN ('not_started', 'needs_review', 'misconception', 'mastered')", name="chk_states_status"
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    concept_id: Mapped[int] = mapped_column(Integer, ForeignKey("concepts.id", ondelete="CASCADE"), nullable=False)
    mastery_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0, server_default="0")
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="not_started", server_default="not_started")
    misconceptions: Mapped[list | None] = mapped_column(JSON, nullable=True)
    last_assessed_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow, onupdate=utcnow)
