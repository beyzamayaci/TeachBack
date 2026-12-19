"""Claude (Anthropic API) implementation of the LLMClient interface.

Structured output uses a forced tool call whose input schema is the Pydantic output model. The result is
always validated again with Pydantic; invalid output is retried once, then AIInvalidOutputError is raised.
Only this module imports the Anthropic SDK.
"""
import logging
from typing import Any, TypeVar

import anthropic
from pydantic import BaseModel, ValidationError

from app.core.exceptions import AIInvalidOutputError, AIProviderError, AITimeoutError
from app.integrations.llm import prompts
from app.integrations.llm.base import LLMClient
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

logger = logging.getLogger(__name__)
T = TypeVar("T", bound=BaseModel)

_TOOL_NAME = "submit_result"


class ClaudeLLMClient(LLMClient):
    def __init__(
        self,
        api_key: str,
        model: str,
        timeout_seconds: float = 60.0,
        max_tokens: int = 4096,
        client: Any | None = None,
    ) -> None:
        if client is None and not api_key:
            raise AIProviderError("The AI provider is not configured (ANTHROPIC_API_KEY is empty).")
        self.model = model
        self.max_tokens = max_tokens
        self._client = client or anthropic.Anthropic(api_key=api_key, timeout=timeout_seconds, max_retries=1)

    # ---- core call ---------------------------------------------------------------------------
    def _call(self, system: str, user: str, output_model: type[T]) -> T:
        tool = {
            "name": _TOOL_NAME,
            "description": "Submit the final structured result.",
            "input_schema": output_model.model_json_schema(),
        }
        last_error: Exception | None = None
        for attempt in range(2):
            try:
                response = self._client.messages.create(
                    model=self.model,
                    max_tokens=self.max_tokens,
                    system=system,
                    messages=[{"role": "user", "content": user}],
                    tools=[tool],
                    tool_choice={"type": "tool", "name": _TOOL_NAME},
                )
            except anthropic.APITimeoutError as exc:
                raise AITimeoutError("The AI provider took too long to answer.") from exc
            except anthropic.APIError as exc:
                logger.warning("Anthropic API error: %s", type(exc).__name__)
                raise AIProviderError("The AI provider could not answer right now.") from exc
            block = next((b for b in response.content if getattr(b, "type", None) == "tool_use"), None)
            if block is None:
                last_error = ValueError("no tool_use block in the response")
                continue
            try:
                return output_model.model_validate(block.input)
            except ValidationError as exc:
                last_error = exc
                logger.info("Invalid model output on attempt %d: %s", attempt + 1, exc.error_count())
        raise AIInvalidOutputError("The AI answer did not match the expected format.") from last_error

    # ---- capabilities ------------------------------------------------------------------------
    def extract_concepts(self, text: str) -> ConceptExtractionResult:
        user = f"<course_sources>\n{text}\n</course_sources>"
        return self._call(prompts.EXTRACT_CONCEPTS, user, ConceptExtractionResult)

    def answer_question(self, question: str, sources: list[SourceChunkInput]) -> GroundedAnswerResult:
        user = f"{prompts.render_sources(sources)}\n\n<question>\n{question}\n</question>"
        return self._call(prompts.ANSWER_QUESTION, user, GroundedAnswerResult)

    def evaluate_explanation(
        self, concept_name: str, criteria: list[CriterionInput], explanation: str, sources: list[SourceChunkInput]
    ) -> EvaluationResult:
        user = (
            f"The student was asked to explain: {concept_name}\n\n"
            f"{prompts.render_criteria(criteria)}\n\n{prompts.render_sources(sources)}\n\n"
            f"<student_explanation>\n{explanation}\n</student_explanation>"
        )
        return self._call(prompts.EVALUATE_EXPLANATION, user, EvaluationResult)

    def generate_follow_up(
        self,
        criterion: CriterionInput,
        explanation: str,
        previous_reasoning: str,
        previous_questions: list[str],
        sources: list[SourceChunkInput],
    ) -> FollowUpQuestionResult:
        asked = "\n".join(f"- {q}" for q in previous_questions) or "(none)"
        user = (
            f"Concept to clarify: {criterion.name} - {criterion.description or ''}\n"
            f"Why it is unclear: {previous_reasoning}\n\n{prompts.render_sources(sources)}\n\n"
            f"<student_explanation>\n{explanation}\n</student_explanation>\n\n"
            f"<previous_questions>\n{asked}\n</previous_questions>"
        )
        return self._call(prompts.GENERATE_FOLLOW_UP, user, FollowUpQuestionResult)

    def generate_transfer_task(
        self, concept: CriterionInput, explanation: str, sources: list[SourceChunkInput]
    ) -> TransferTaskResult:
        user = (
            f"Concept: {concept.name} - {concept.description or ''}\n\n{prompts.render_sources(sources)}\n\n"
            f"<student_explanation>\n{explanation}\n</student_explanation>"
        )
        return self._call(prompts.GENERATE_TRANSFER, user, TransferTaskResult)

    def evaluate_answer(
        self,
        kind: AnswerKind,
        criterion: CriterionInput,
        question: str,
        answer: str,
        original_explanation: str,
        sources: list[SourceChunkInput],
    ) -> AnswerEvaluationResult:
        system = prompts.EVALUATE_FOLLOW_UP if kind == "follow_up" else prompts.EVALUATE_TRANSFER
        user = (
            f"{prompts.render_criteria([criterion])}\n\n{prompts.render_sources(sources)}\n\n"
            f"Question or scenario shown to the student:\n<question>\n{question}\n</question>\n\n"
            f"<student_answer>\n{answer}\n</student_answer>\n\n"
            f"<student_explanation>\n{original_explanation}\n</student_explanation>"
        )
        return self._call(system, user, AnswerEvaluationResult)
