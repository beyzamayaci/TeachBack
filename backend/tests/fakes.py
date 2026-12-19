"""A scripted LLM client for tests. No network, fully deterministic."""
from collections.abc import Callable

from app.integrations.llm.base import LLMClient
from app.integrations.llm.schemas import (
    AnswerEvaluationResult,
    ConceptExtractionResult,
    CriterionInput,
    EvaluationResult,
    ExtractedConcept,
    ExtractedRelation,
    FollowUpQuestionResult,
    GroundedAnswerResult,
    LLMConceptResult,
    SourceChunkInput,
    TransferTaskResult,
)


def default_extraction() -> ConceptExtractionResult:
    return ConceptExtractionResult(
        concepts=[
            ExtractedConcept(name="Deadlock", description="Processes wait for each other forever.", difficulty=3),
            ExtractedConcept(name="Hold and wait", description="A process keeps a resource while waiting.", difficulty=2),
            ExtractedConcept(name="Circular wait", description="Processes wait in a cycle.", difficulty=2),
            ExtractedConcept(name="No preemption", description="A held resource cannot be taken away.", difficulty=2),
            ExtractedConcept(name="Mutual exclusion", description="One process uses a resource at a time.", difficulty=1),
        ],
        relations=[
            ExtractedRelation(source="Hold and wait", target="Deadlock", relation_type="part_of"),
            ExtractedRelation(source="Circular wait", target="Deadlock", relation_type="part_of"),
            ExtractedRelation(source="No preemption", target="Deadlock", relation_type="part_of"),
            ExtractedRelation(source="Mutual exclusion", target="Deadlock", relation_type="prerequisite"),
            ExtractedRelation(source="Mutual exclusion", target="Mutual exclusion", relation_type="prerequisite"),  # self loop: dropped
            ExtractedRelation(source="Deadlock", target="Mutual exclusion", relation_type="prerequisite"),  # cycle: dropped
            ExtractedRelation(source="Deadlock", target="Unknown concept", relation_type="prerequisite"),  # unknown: dropped
            ExtractedRelation(source="Circular wait", target="No preemption", relation_type="invented_type"),  # bad type: dropped
        ],
    )


class FakeLLMClient(LLMClient):
    def __init__(self) -> None:
        self.extraction: ConceptExtractionResult = default_extraction()
        self.answer: GroundedAnswerResult = GroundedAnswerResult(
            answerable=True, answer="A deadlock needs four conditions.", used_source_refs=["S1"]
        )
        # evaluation: either a fixed result or a function (concept_name, criteria, explanation) -> EvaluationResult
        self.evaluation: EvaluationResult | Callable[..., EvaluationResult] | None = None
        self.follow_up = FollowUpQuestionResult(
            question="If the OS could take the scanner away from process B, would the deadlock still exist?",
            why_asked="Your explanation never said whether a held resource can be taken away.",
        )
        self.transfer = TransferTaskResult(scenario="Two threads lock files A and B in opposite order. What can happen?")
        self.answer_evaluation: AnswerEvaluationResult | Callable[..., AnswerEvaluationResult] | None = None
        self.error: Exception | None = None
        self.follow_up_error: Exception | None = None
        self.calls: list[tuple[str, tuple]] = []

    def _record(self, name: str, *args) -> None:
        self.calls.append((name, args))
        if self.error is not None:
            raise self.error

    def called(self, name: str) -> int:
        return sum(1 for n, _ in self.calls if n == name)

    def extract_concepts(self, text):
        self._record("extract_concepts", text)
        return self.extraction

    def answer_question(self, question: str, sources: list[SourceChunkInput]):
        self._record("answer_question", question, sources)
        return self.answer

    def evaluate_explanation(self, concept_name, criteria: list[CriterionInput], explanation, sources):
        self._record("evaluate_explanation", concept_name, criteria, explanation, sources)
        if callable(self.evaluation):
            return self.evaluation(concept_name, criteria, explanation)
        assert self.evaluation is not None, "set fake_llm.evaluation first"
        return self.evaluation

    def generate_follow_up(self, criterion, explanation, previous_reasoning, previous_questions, sources):
        self._record("generate_follow_up", criterion, previous_questions)
        if self.follow_up_error is not None:
            raise self.follow_up_error
        return self.follow_up

    def generate_transfer_task(self, concept, explanation, sources):
        self._record("generate_transfer_task", concept)
        return self.transfer

    def evaluate_answer(self, kind, criterion, question, answer, original_explanation, sources):
        self._record("evaluate_answer", kind, criterion, answer)
        if callable(self.answer_evaluation):
            return self.answer_evaluation(kind, criterion, answer)
        assert self.answer_evaluation is not None, "set fake_llm.answer_evaluation first"
        return self.answer_evaluation


def result(concept_id: int, status: str, evidence: str | None = None, **extra) -> LLMConceptResult:
    return LLMConceptResult(
        concept_id=concept_id,
        status=status,
        student_evidence=evidence,
        expected_understanding=extra.pop("expected_understanding", "What the course says."),
        reasoning=extra.pop("reasoning", "Because of what the student wrote."),
        confidence=extra.pop("confidence", "high"),
        **extra,
    )
