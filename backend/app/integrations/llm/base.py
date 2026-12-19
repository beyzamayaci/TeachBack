from abc import ABC, abstractmethod

from app.integrations.llm.schemas import (
    AnswerEvaluationResult,
    AnswerKind,
    ConceptExtractionResult,
    CriterionInput,
    EvaluationResult,
    FollowUpQuestionResult,
    GroundedAnswerResult,
    SourceChunkInput,
    TransferTaskResult,
)


class LLMClient(ABC):
    """The only AI interface the application services know. Providers implement it.

    Every method returns a validated object, or raises AIInvalidOutputError, AIProviderError or
    AITimeoutError (see app.core.exceptions).
    """

    @abstractmethod
    def extract_concepts(self, text: str) -> ConceptExtractionResult: ...

    @abstractmethod
    def answer_question(self, question: str, sources: list[SourceChunkInput]) -> GroundedAnswerResult: ...

    @abstractmethod
    def evaluate_explanation(
        self, concept_name: str, criteria: list[CriterionInput], explanation: str, sources: list[SourceChunkInput]
    ) -> EvaluationResult: ...

    @abstractmethod
    def generate_follow_up(
        self,
        criterion: CriterionInput,
        explanation: str,
        previous_reasoning: str,
        previous_questions: list[str],
        sources: list[SourceChunkInput],
    ) -> FollowUpQuestionResult: ...

    @abstractmethod
    def generate_transfer_task(
        self, concept: CriterionInput, explanation: str, sources: list[SourceChunkInput]
    ) -> TransferTaskResult: ...

    @abstractmethod
    def evaluate_answer(
        self,
        kind: AnswerKind,
        criterion: CriterionInput,
        question: str,
        answer: str,
        original_explanation: str,
        sources: list[SourceChunkInput],
    ) -> AnswerEvaluationResult: ...
