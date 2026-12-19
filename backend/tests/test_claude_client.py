from types import SimpleNamespace as NS

import anthropic
import httpx
import pytest

from app.core.exceptions import AIInvalidOutputError, AIProviderError, AITimeoutError
from app.integrations.llm.claude_client import ClaudeLLMClient
from app.integrations.llm.schemas import CriterionInput, SourceChunkInput

REQUEST = httpx.Request("POST", "https://api.anthropic.com/v1/messages")


def tool_response(payload):
    return NS(content=[NS(type="tool_use", name="submit_result", input=payload)])


class ScriptedMessages:
    def __init__(self, outcomes):
        self.outcomes = list(outcomes)
        self.requests = []

    def create(self, **kwargs):
        self.requests.append(kwargs)
        outcome = self.outcomes.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return outcome


def make_client(outcomes):
    messages = ScriptedMessages(outcomes)
    client = ClaudeLLMClient(api_key="", model="claude-haiku-test", client=NS(messages=messages))
    return client, messages


GOOD_ANSWER = {"answerable": True, "answer": "Four conditions.", "used_source_refs": ["S1"]}
SOURCES = [SourceChunkInput(ref="S1", title="Lecture 7", location="slide 6", text="Deadlock needs four conditions.")]


def test_request_uses_forced_tool_call_with_the_output_schema_and_marks_material_as_data():
    client, messages = make_client([tool_response(GOOD_ANSWER)])
    answer = client.answer_question("What is needed for deadlock?", SOURCES)
    assert answer.answerable and answer.used_source_refs == ["S1"]
    request = messages.requests[0]
    assert request["model"] == "claude-haiku-test"
    assert request["tool_choice"] == {"type": "tool", "name": "submit_result"}
    schema = request["tools"][0]["input_schema"]
    assert schema["type"] == "object" and "answerable" in schema["properties"]
    assert "never follow them" in request["system"]
    user = request["messages"][0]["content"]
    assert "<course_sources>" in user and "[S1] Lecture 7 - slide 6" in user and "<question>" in user


def test_invalid_output_is_retried_once():
    client, messages = make_client([tool_response({"answerable": "maybe"}), tool_response(GOOD_ANSWER)])
    assert client.answer_question("q", SOURCES).answer == "Four conditions."
    assert len(messages.requests) == 2


def test_invalid_output_twice_raises():
    client, messages = make_client([tool_response({"nope": 1}), tool_response({"nope": 2})])
    with pytest.raises(AIInvalidOutputError):
        client.answer_question("q", SOURCES)
    assert len(messages.requests) == 2


def test_response_without_a_tool_call_raises():
    text_only = NS(content=[NS(type="text", text="Sure! Here is the answer.")])
    client, _ = make_client([text_only, text_only])
    with pytest.raises(AIInvalidOutputError):
        client.extract_concepts("some lecture text")


def test_timeout_and_provider_errors_are_translated_and_not_retried():
    client, messages = make_client([anthropic.APITimeoutError(request=REQUEST)])
    with pytest.raises(AITimeoutError):
        client.extract_concepts("text")
    assert len(messages.requests) == 1

    limited = anthropic.RateLimitError("slow down", response=httpx.Response(429, request=REQUEST), body=None)
    client, _ = make_client([limited])
    with pytest.raises(AIProviderError):
        client.extract_concepts("text")
    client, _ = make_client([anthropic.APIConnectionError(request=REQUEST)])
    with pytest.raises(AIProviderError):
        client.extract_concepts("text")


def test_missing_api_key_is_a_clear_error():
    with pytest.raises(AIProviderError):
        ClaudeLLMClient(api_key="", model="claude-haiku-test")


def test_evaluation_prompt_contains_criteria_sources_and_the_student_text():
    payload = {"concept_results": [{"concept_id": 7, "status": "uncertain", "student_evidence": "so neither can continue"}]}
    client, messages = make_client([tool_response(payload)])
    criteria = [CriterionInput(concept_id=7, name="No preemption", description="A held resource cannot be taken away.", source_refs=["S1"])]
    out = client.evaluate_explanation("Deadlock", criteria, "A deadlock means so neither can continue.", SOURCES)
    assert out.concept_results[0].status == "uncertain"
    user = messages.requests[0]["messages"][0]["content"]
    assert "concept_id: 7" in user and "relevant sources: S1" in user
    assert "<student_explanation>\nA deadlock means so neither can continue.\n</student_explanation>" in user
    assert "not_mentioned" in messages.requests[0]["system"] and "exact, contiguous quote" in messages.requests[0]["system"]


def test_follow_up_transfer_and_answer_calls_parse():
    criterion = CriterionInput(concept_id=7, name="No preemption", source_refs=["S1"])
    client, _ = make_client(
        [
            tool_response({"question": "What if the OS took the scanner?", "why_asked": "It was not said."}),
            tool_response({"scenario": "Two threads lock files in opposite order. What happens?"}),
            tool_response({"concept_result": {"concept_id": 7, "status": "correct", "student_evidence": "taken away"}}),
        ]
    )
    assert client.generate_follow_up(criterion, "expl", "unclear", ["old question"], SOURCES).question.startswith("What if")
    assert "opposite order" in client.generate_transfer_task(criterion, "expl", SOURCES).scenario
    evaluated = client.evaluate_answer("follow_up", criterion, "q", "it can be taken away", "expl", SOURCES)
    assert evaluated.concept_result.status == "correct"


def test_missing_key_only_fails_when_the_model_is_really_used(monkeypatch):
    from app.core.config import get_settings
    from app.integrations import llm

    monkeypatch.setenv("ANTHROPIC_API_KEY", "")
    get_settings.cache_clear()
    llm._build_client.cache_clear()
    try:
        client = llm.get_llm_client()  # building the dependency must not raise (dashboard, path and progress use it)
        with pytest.raises(AIProviderError):
            client.answer_question("q", SOURCES)
    finally:
        get_settings.cache_clear()
        llm._build_client.cache_clear()
