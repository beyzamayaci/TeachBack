"""Progress over time. Only results about the SAME concept are compared, and only across different sessions."""
from datetime import timedelta

from app.core.exceptions import NotFoundError
from app.core.time import utcnow
from app.modules.auth.model import User
from app.modules.course.model import Course
from app.modules.knowledge_graph.repository import ConceptRepository
from app.modules.progress.schema import (
    AnalysisOut,
    AssessmentOut,
    ComparisonOut,
    ConceptHistoryOut,
    ConceptRef,
    DayStats,
    ProgressOut,
    TermState,
)
from app.modules.student_knowledge.service import StudentKnowledgeService
from app.modules.teachback.evaluation import Assessment
from app.modules.teachback.service import TeachbackService


ANALYSIS_DAYS = 14
STATE_BY_STATUS = {"correct": "learned", "partially_correct": "learning", "incorrect": "not_learned", "uncertain": "not_sure"}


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

    def get_analysis(self, course: Course, user: User) -> AnalysisOut:
        """Day-by-day activity and the latest known state of every term. Evidence only: no result means "not checked"."""
        concepts = {c.id: c for c in self.concepts.list_by_course(course.id)}
        assessments = [a for a in self.teachback.assessments(user.id, course.id) if a.concept_id in concepts]
        today = utcnow().date()
        window = [today - timedelta(days=offset) for offset in range(ANALYSIS_DAYS - 1, -1, -1)]
        days: list[DayStats] = []
        for day in window:
            # a concept counts once per day, with its last result of that day
            last_of_day = {a.concept_id: a for a in assessments if a.assessed_at.date() == day}
            days.append(
                DayStats(
                    date=day.isoformat(),
                    assessments=sum(1 for a in assessments if a.assessed_at.date() == day),
                    concepts=len(last_of_day),
                    learned=sum(1 for a in last_of_day.values() if a.status == "correct"),
                )
            )
        latest: dict[int, Assessment] = {}
        for a in sorted(assessments, key=lambda a: (a.assessed_at, a.session_id)):
            latest[a.concept_id] = a
        terms = [
            TermState(
                concept_id=c.id,
                name=c.name,
                state=STATE_BY_STATUS.get(latest[c.id].status, "not_sure") if c.id in latest else "not_checked",
                last_assessed_at=latest[c.id].assessed_at if c.id in latest else None,
            )
            for c in concepts.values()
        ]
        return AnalysisOut(
            days=days,
            terms=terms,
            active_days=sum(1 for d in days if d.assessments),
            total_assessments=len(assessments),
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
