from collections.abc import Iterable

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.knowledge_graph.model import Concept
from app.modules.student_knowledge.model import StudentConceptState


class StudentKnowledgeRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get(self, user_id: int, concept_id: int) -> StudentConceptState | None:
        return self.db.scalar(
            select(StudentConceptState).where(
                StudentConceptState.user_id == user_id, StudentConceptState.concept_id == concept_id
            )
        )

    def list_for_concepts(self, user_id: int, concept_ids: Iterable[int]) -> dict[int, StudentConceptState]:
        ids = list(concept_ids)
        if not ids:
            return {}
        rows = self.db.scalars(
            select(StudentConceptState).where(
                StudentConceptState.user_id == user_id, StudentConceptState.concept_id.in_(ids)
            )
        )
        return {row.concept_id: row for row in rows}

    def list_for_course(self, user_id: int, course_id: int) -> dict[int, StudentConceptState]:
        rows = self.db.scalars(
            select(StudentConceptState)
            .join(Concept, Concept.id == StudentConceptState.concept_id)
            .where(StudentConceptState.user_id == user_id, Concept.course_id == course_id)
        )
        return {row.concept_id: row for row in rows}

    def add(self, state: StudentConceptState) -> StudentConceptState:
        self.db.add(state)
        self.db.flush()
        return state
