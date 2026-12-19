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
