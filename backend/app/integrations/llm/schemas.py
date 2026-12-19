"""Data passed to and returned from the LLM adapter.

These are provider-independent. The output models double as the JSON schema the model must follow,
and every model answer is validated against them before the application uses it.
"""
from typing import Literal

from pydantic import BaseModel, Field

ResultStatus = Literal["correct", "partially_correct", "incorrect", "uncertain", "not_mentioned"]
Confidence = Literal["high", "medium", "low", "not_assessed"]
RelationType = Literal["prerequisite", "part_of", "causes", "contrasts_with", "depends_on"]
AnswerKind = Literal["follow_up", "transfer"]

RELATION_TYPES: tuple[str, ...] = ("prerequisite", "part_of", "causes", "contrasts_with", "depends_on")


# ---- inputs -------------------------------------------------------------------------------------
class SourceChunkInput(BaseModel):
    ref: str  # "S1", "S2", ...
    title: str
    location: str | None = None
    text: str


class CriterionInput(BaseModel):
    concept_id: int
    name: str
    description: str | None = None
    source_refs: list[str] = Field(default_factory=list)


# ---- outputs ------------------------------------------------------------------------------------
class ExtractedConcept(BaseModel):
    name: str = Field(min_length=1, max_length=150)
    description: str = ""
    difficulty: int = Field(default=1, ge=1, le=5)


class ExtractedRelation(BaseModel):
    source: str
    target: str
    relation_type: str


class ConceptExtractionResult(BaseModel):
    concepts: list[ExtractedConcept] = Field(default_factory=list)
    relations: list[ExtractedRelation] = Field(default_factory=list)


class GroundedAnswerResult(BaseModel):
    answerable: bool
    answer: str = Field(min_length=1)
    used_source_refs: list[str] = Field(default_factory=list)


class LLMConceptResult(BaseModel):
    concept_id: int
    status: ResultStatus
    student_evidence: str | None = None
    expected_understanding: str = ""
    reasoning: str = ""
    source_ref: str | None = None
    confidence: Confidence = "low"
    follow_up_needed: bool = False


class EvaluationResult(BaseModel):
    concept_results: list[LLMConceptResult]


class AnswerEvaluationResult(BaseModel):
    concept_result: LLMConceptResult


class FollowUpQuestionResult(BaseModel):
    question: str = Field(min_length=1)
    why_asked: str = Field(min_length=1)


class TransferTaskResult(BaseModel):
    scenario: str = Field(min_length=1)
