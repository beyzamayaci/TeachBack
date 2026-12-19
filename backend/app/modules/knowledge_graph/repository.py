from collections.abc import Iterable

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modules.knowledge_graph.model import Concept, ConceptEdge


class ConceptRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    # ---- concepts ----
    def list_by_course(self, course_id: int) -> list[Concept]:
        return list(self.db.scalars(select(Concept).where(Concept.course_id == course_id).order_by(Concept.id)))

    def get_in_course(self, course_id: int, concept_id: int) -> Concept | None:
        return self.db.scalar(select(Concept).where(Concept.id == concept_id, Concept.course_id == course_id))

    def get_many(self, concept_ids: Iterable[int]) -> dict[int, Concept]:
        ids = list(concept_ids)
        if not ids:
            return {}
        return {c.id: c for c in self.db.scalars(select(Concept).where(Concept.id.in_(ids)))}

    def find_by_name(self, course_id: int, name: str) -> Concept | None:
        return self.db.scalar(
            select(Concept).where(Concept.course_id == course_id, func.lower(Concept.name) == name.strip().lower())
        )

    def add(self, concept: Concept) -> Concept:
        self.db.add(concept)
        self.db.flush()
        return concept

    def delete(self, concept: Concept) -> None:
        self.db.delete(concept)
        self.db.flush()

    # ---- edges ----
    def list_edges(self, course_id: int) -> list[ConceptEdge]:
        return list(self.db.scalars(select(ConceptEdge).where(ConceptEdge.course_id == course_id).order_by(ConceptEdge.id)))

    def get_edge(self, course_id: int, edge_id: int) -> ConceptEdge | None:
        return self.db.scalar(select(ConceptEdge).where(ConceptEdge.id == edge_id, ConceptEdge.course_id == course_id))

    def edge_exists(self, source_id: int, target_id: int) -> bool:
        return (
            self.db.scalar(
                select(ConceptEdge.id).where(
                    ConceptEdge.source_concept_id == source_id, ConceptEdge.target_concept_id == target_id
                )
            )
            is not None
        )

    def add_edge(self, edge: ConceptEdge) -> ConceptEdge:
        self.db.add(edge)
        self.db.flush()
        return edge

    def delete_edge(self, edge: ConceptEdge) -> None:
        self.db.delete(edge)
        self.db.flush()
