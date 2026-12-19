from typing import Literal

from pydantic import BaseModel, Field

from app.core.schemas import UTCDateTime
from app.integrations.llm.schemas import Confidence, ResultStatus
from app.modules.student_knowledge.schema import ConceptStateStatus


# ---- concept results (API shape and stored JSON shape) ------------------------------------------
class EvidenceSpan(BaseModel):
    start: int
    end: int


class SourceRefOut(BaseModel):
    material_id: int
    material_title: str
    location: str | None = None


class ConceptResult(BaseModel):
    concept_id: int
    concept_name: str
    status: ResultStatus
    student_evidence: str | None = None
    evidence_span: EvidenceSpan | None = None
    expected_understanding: str = ""
    reasoning: str = ""
    source: SourceRefOut | None = None
    confidence: Confidence = "low"
    follow_up_needed: bool = False


class StateUpdateOut(BaseModel):
    concept_id: int
    status: ConceptStateStatus
    mastery_score: float


class FollowUpOut(BaseModel):
    question: str
    target_concept_id: int
    why_asked: str


class PendingFollowUp(FollowUpOut):
    message_id: int


# ---- sessions -------------------------------------------------------------------------------------
class StartSessionRequest(BaseModel):
    course_id: int
    concept_id: int


class SessionOut(BaseModel):
    id: int
    course_id: int
    concept_id: int
    concept_name: str
    status: Literal["active", "completed"]
    overall_score: float | None
    summary_feedback: str | None
    created_at: UTCDateTime
    updated_at: UTCDateTime
    prompt: str


class SessionListItem(SessionOut):
    latest_summary: dict[str, int]  # count of latest results per status


class MessageOut(BaseModel):
    id: int
    role: Literal["student", "agent"]
    type: str
    content: str
    created_at: UTCDateTime
    concept_results: list[ConceptResult] | None = None


class SessionDetailOut(SessionOut):
    messages: list[MessageOut]
    pending_follow_up: PendingFollowUp | None


# ---- loop steps -----------------------------------------------------------------------------------
class ExplanationRequest(BaseModel):
    text: str = Field(min_length=10, max_length=8000)


class EvaluationOut(BaseModel):
    message_id: int
    original_explanation: str
    concept_results: list[ConceptResult]
    follow_up: FollowUpOut | None
    state_updates: list[StateUpdateOut]


class FollowUpAnswerRequest(BaseModel):
    text: str = Field(default="", max_length=8000)
    skipped: bool = False


class FollowUpAnswerOut(BaseModel):
    concept_result: ConceptResult
    follow_up: FollowUpOut | None
    state_updates: list[StateUpdateOut]


class TransferOut(BaseModel):
    message_id: int
    scenario: str
    target_concept_id: int


class TransferAnswerRequest(BaseModel):
    text: str = Field(min_length=1, max_length=8000)


class TransferAnswerOut(BaseModel):
    concept_results: list[ConceptResult]
    state_updates: list[StateUpdateOut]


# ---- feedback -------------------------------------------------------------------------------------
class NextMove(BaseModel):
    type: Literal["follow_up", "review", "transfer", "teachback"]
    label: str
    concept_id: int | None = None
    why: str


class FeedbackOut(BaseModel):
    session_id: int
    concept_name: str
    status: Literal["active", "completed"]
    overall_score: float | None
    summary_feedback: str
    original_explanation: str
    confirmed: list[ConceptResult]
    not_confirmed: list[ConceptResult]
    next_moves: list[NextMove]


class LoopStepOut(BaseModel):
    step: Literal["explain", "clear_it_up", "use_it_for_real"]
    session_id: int
    concept_id: int
    concept_name: str
    state: Literal["done", "ready", "locked"]
