from sqlalchemy import CheckConstraint, ForeignKey, Index, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class Concept(Base):
    __tablename__ = "concepts"
    __table_args__ = (
        Index("idx_concepts_course_id", "course_id"),
        CheckConstraint("difficulty BETWEEN 1 AND 5", name="chk_concepts_difficulty"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    course_id: Mapped[int] = mapped_column(Integer, ForeignKey("courses.id", ondelete="CASCADE"), nullable=False)
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    difficulty: Mapped[int] = mapped_column(Integer, nullable=False, default=1, server_default="1")


class ConceptEdge(Base):
    __tablename__ = "concept_edges"
    __table_args__ = (
        UniqueConstraint("source_concept_id", "target_concept_id", name="uq_concept_edge"),
        Index("idx_concept_edges_course_id", "course_id"),
        Index("idx_concept_edges_source", "source_concept_id"),
        Index("idx_concept_edges_target", "target_concept_id"),
        CheckConstraint("source_concept_id <> target_concept_id", name="chk_concept_edge_no_self_loop"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    course_id: Mapped[int] = mapped_column(Integer, ForeignKey("courses.id", ondelete="CASCADE"), nullable=False)
    source_concept_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("concepts.id", ondelete="CASCADE"), nullable=False
    )
    target_concept_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("concepts.id", ondelete="CASCADE"), nullable=False
    )
    relation_type: Mapped[str] = mapped_column(
        String(50), nullable=False, default="prerequisite", server_default="prerequisite"
    )
