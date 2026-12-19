from pydantic import BaseModel

from app.core.schemas import UTCDateTime
from app.modules.student_knowledge.schema import StatusCounts


class ComparisonOut(BaseModel):
    concept_id: int
    name: str
    first_status: str
    latest_status: str
    first_assessed_at: UTCDateTime
    latest_assessed_at: UTCDateTime


class ConceptRef(BaseModel):
    concept_id: int
    name: str


class ProgressOut(BaseModel):
    status_counts: StatusCounts
    comparisons: list[ComparisonOut]
    not_enough_evidence: list[ConceptRef]


class AssessmentOut(BaseModel):
    session_id: int
    assessed_at: UTCDateTime
    status: str
    student_evidence: str | None
    source_type: str


class ConceptHistoryOut(BaseModel):
    concept_id: int
    name: str
    assessments: list[AssessmentOut]


class DayStats(BaseModel):
    date: str
    assessments: int  # concept results written that day (explanations, follow-ups, transfers)
    concepts: int  # distinct concepts assessed that day
    learned: int  # of the concepts assessed that day, how many came out correct


class TermState(BaseModel):
    concept_id: int
    name: str
    # learned | learning | not_learned | not_sure | not_checked. `not_mentioned` is never "not learned".
    state: str
    last_assessed_at: UTCDateTime | None = None


class AnalysisOut(BaseModel):
    days: list[DayStats]
    terms: list[TermState]
    active_days: int
    total_assessments: int
