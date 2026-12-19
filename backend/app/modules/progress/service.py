"""Progress over time. Only results about the SAME concept are compared, and only across different sessions."""
from app.core.exceptions import NotFoundError
from app.modules.auth.model import User
from app.modules.course.model import Course
from app.modules.knowledge_graph.repository import ConceptRepository
from app.modules.progress.schema import (
    AssessmentOut,
    ComparisonOut,
    ConceptHistoryOut,
    ConceptRef,
    ProgressOut,
)
from app.modules.student_knowledge.service import StudentKnowledgeService
from app.modules.teachback.evaluation import Assessment
from app.modules.teachback.service import TeachbackService


class ProgressService:
    def __init__(self, concepts: ConceptRepository, knowledge: StudentKnowledgeService, teachback: TeachbackService) -> None:
        self.concepts = concepts
        self.knowledge = knowledge
        self.teachback = teachback

    def get_progress(self, course: Course, user: User) -> ProgressOut:
        concepts = {c.id: c for c in self.concepts.list_by_course(course.id)}
        assessments = [a for a in self.teachback.assessments(user.id, course.id) if a.concept_id in concepts]

        # One assessment per concept and session: the last one of that session (the list is oldest first).
        per_session: dict[tuple[int, int], Assessment] = {}
        for assessment in assessments:
            per_session[(assessment.concept_id, assessment.session_id)] = assessment
        by_concept: dict[int, list[Assessment]] = {}
        for assessment in per_session.values():
            by_concept.setdefault(assessment.concept_id, []).append(assessment)

        comparisons: list[ComparisonOut] = []
        single: list[ConceptRef] = []
        for concept_id, items in by_concept.items():
            items.sort(key=lambda a: (a.assessed_at, a.session_id))
            name = concepts[concept_id].name
            if len(items) >= 2:
                comparisons.append(
                    ComparisonOut(
                        concept_id=concept_id,
                        name=name,
                        first_status=items[0].status,
                        latest_status=items[-1].status,
                        first_assessed_at=items[0].assessed_at,
                        latest_assessed_at=items[-1].assessed_at,
                    )
                )
            else:
                single.append(ConceptRef(concept_id=concept_id, name=name))
        return ProgressOut(
            status_counts=self.knowledge.status_counts(user.id, course.id, list(concepts)),
            comparisons=sorted(comparisons, key=lambda c: c.concept_id),
            not_enough_evidence=sorted(single, key=lambda c: c.concept_id),
        )

    def get_history(self, course: Course, user: User, concept_id: int) -> ConceptHistoryOut:
        concept = self.concepts.get_in_course(course.id, concept_id)
        if concept is None:
            raise NotFoundError("Concept not found.")
        items = [a for a in self.teachback.assessments(user.id, course.id) if a.concept_id == concept_id]
        items.sort(key=lambda a: (a.assessed_at, a.session_id))
        return ConceptHistoryOut(
            concept_id=concept.id,
            name=concept.name,
            assessments=[
                AssessmentOut(
                    session_id=a.session_id,
                    assessed_at=a.assessed_at,
                    status=a.status,
                    student_evidence=a.student_evidence,
                    source_type=a.source_type,
                )
                for a in items
            ],
        )
