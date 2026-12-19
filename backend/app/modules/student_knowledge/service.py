"""Turns assessment results into the student's long-term concept state.

Result status -> state (see the API spec, "How results change student_concept_states"):
    correct            -> mastered,      score 90, open misconceptions marked resolved
    partially_correct  -> needs_review,  score 60
    incorrect          -> misconception, score 20, the student's words are added to `misconceptions`
    uncertain          -> no change
    not_mentioned      -> no change (absence of evidence is never a mistake)
"""
from collections.abc import Iterable
from dataclasses import dataclass
from typing import Any

from sqlalchemy.orm import Session

from app.core.time import utcnow
from app.modules.student_knowledge.model import StudentConceptState
from app.modules.student_knowledge.repository import StudentKnowledgeRepository
from app.modules.student_knowledge.schema import ConceptStateOut, StatusCounts

# Tunable constants.
SCORE_CORRECT = 90.0
SCORE_PARTIAL = 60.0
SCORE_INCORRECT = 20.0

_STATE_BY_RESULT = {
    "correct": ("mastered", SCORE_CORRECT),
    "partially_correct": ("needs_review", SCORE_PARTIAL),
    "incorrect": ("misconception", SCORE_INCORRECT),
}


@dataclass(frozen=True)
class AssessedResult:
    """The part of a concept result that the state needs."""

    concept_id: int
    status: str
    student_evidence: str | None = None


@dataclass(frozen=True)
class StateUpdate:
    concept_id: int
    status: str
    mastery_score: float


class StudentKnowledgeService:
    def __init__(self, db: Session, repository: StudentKnowledgeRepository) -> None:
        self.db = db
        self.repository = repository

    def apply_results(
        self, user_id: int, session_id: int, results: Iterable[AssessedResult]
    ) -> list[StateUpdate]:
        """Updates states for the results that carry evidence. Does not commit."""
        updates: list[StateUpdate] = []
        now = utcnow()
        for result in results:
            target = _STATE_BY_RESULT.get(result.status)
            if target is None:  # uncertain / not_mentioned never change the state
                continue
            status, score = target
            state = self.repository.get(user_id, result.concept_id)
            if state is None:
                state = self.repository.add(
                    StudentConceptState(user_id=user_id, concept_id=result.concept_id, misconceptions=[])
                )
            state.status = status
            state.mastery_score = score
            state.last_assessed_at = now
            state.misconceptions = self._updated_misconceptions(state.misconceptions, result, session_id, now)
            updates.append(StateUpdate(result.concept_id, status, score))
        self.db.flush()
        return updates

    @staticmethod
    def _updated_misconceptions(
        current: list[dict[str, Any]] | None, result: AssessedResult, session_id: int, now: Any
    ) -> list[dict[str, Any]]:
        items = [dict(item) for item in (current or [])]  # new list so the JSON column change is detected
        if result.status == "correct":
            for item in items:
                item["resolved"] = True
        elif result.status == "incorrect" and result.student_evidence:
            items.append(
                {
                    "statement": result.student_evidence,
                    "session_id": session_id,
                    "detected_at": now.isoformat() + "Z",
                    "resolved": False,
                }
            )
        return items

    def states_for_concepts(self, user_id: int, concept_ids: Iterable[int]) -> dict[int, ConceptStateOut]:
        rows = self.repository.list_for_concepts(user_id, concept_ids)
        return {cid: self.to_out(rows.get(cid)) for cid in concept_ids}

    @staticmethod
    def to_out(state: StudentConceptState | None) -> ConceptStateOut:
        if state is None:
            return ConceptStateOut()
        return ConceptStateOut(
            status=state.status, mastery_score=state.mastery_score, last_assessed_at=state.last_assessed_at
        )

    def status_counts(self, user_id: int, course_id: int, concept_ids: list[int]) -> StatusCounts:
        states = self.repository.list_for_course(user_id, course_id)
        counts = StatusCounts()
        for concept_id in concept_ids:
            state = states.get(concept_id)
            status = state.status if state else "not_started"
            setattr(counts, status, getattr(counts, status) + 1)
        return counts
