from app.integrations.llm.schemas import GroundedAnswerResult
from tests.conftest import add_lecture, create_course


def ask(api, course_id, question):
    return api.post(f"/api/courses/{course_id}/assistant/ask", json={"question": question})


def test_grounded_answer_returns_sources_and_related_concepts(alex, course_with_concepts, fake_llm):
    course, ids = course_with_concepts
    fake_llm.answer = GroundedAnswerResult(answerable=True, answer="Four conditions.", used_source_refs=["S1", "S9", "S1"])
    response = ask(alex, course["id"], "What are the four conditions needed for a deadlock?")
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["answerable"] is True and body["answer"] == "Four conditions."
    assert len(body["sources"]) == 1  # unknown ref S9 and the duplicate are ignored
    source = body["sources"][0]
    assert source["index"] == 1 and source["material_title"] == "Lecture 7 - Deadlocks" and source["location"].startswith("slide")
    assert ids["Deadlock"] in body["related_concept_ids"]
    assert body["suggested_concept_id"] == body["related_concept_ids"][0]
    # the model was given the retrieved chunks as numbered sources
    _, (question, sources) = fake_llm.calls[-1]
    assert sources and sources[0].ref == "S1"


def test_question_not_in_materials_does_not_call_the_model(alex, course_with_concepts, fake_llm):
    course, _ = course_with_concepts
    response = ask(alex, course["id"], "What is the capital of France?")
    body = response.json()
    assert body["answerable"] is False and "unrelated" in body["answer"].lower()
    assert body["sources"] == [] and body["suggested_concept_id"] is None
    assert fake_llm.called("answer_question") == 0


def test_partly_related_question_gets_an_explanation_from_the_material(alex, course_with_concepts, fake_llm):
    course, _ = course_with_concepts
    fake_llm.answer = GroundedAnswerResult(
        answerable=True, answer="Your slides show printer and scanner processes waiting on each other.", used_source_refs=["S1"]
    )
    body = ask(alex, course["id"], "Is a deadlock like a traffic jam?").json()
    assert body["answerable"] is True and body["sources"] and "printer" in body["answer"]
    _, (_, sources) = fake_llm.calls[-1]
    assert sources  # the model got the material to take the example from


def test_prompt_separates_related_from_unrelated():
    from app.integrations.llm.prompts import ANSWER_QUESTION

    assert "even only a little" in ANSWER_QUESTION and "unrelated" in ANSWER_QUESTION and "example" in ANSWER_QUESTION


def test_model_says_not_answerable(alex, course_with_concepts, fake_llm):
    course, ids = course_with_concepts
    fake_llm.answer = GroundedAnswerResult(
        answerable=False, answer="Your materials explain the Banker's algorithm but not which OS uses it.", used_source_refs=["S1"]
    )
    body = ask(alex, course["id"], "Does Linux use the Banker's algorithm?").json()
    assert body["answerable"] is False and body["sources"] == [] and body["suggested_concept_id"] is None
    assert "Banker" in body["answer"]


def test_answer_without_a_valid_source_is_not_shown_as_an_answer(alex, course_with_concepts, fake_llm):
    course, _ = course_with_concepts
    fake_llm.answer = GroundedAnswerResult(answerable=True, answer="Made up.", used_source_refs=[])
    body = ask(alex, course["id"], "What does the Banker's algorithm check?").json()
    assert body["answerable"] is False and "Made up" not in body["answer"]


def test_course_without_materials(alex, fake_llm):
    course = create_course(alex)
    body = ask(alex, course["id"], "What is a deadlock?").json()
    assert body["answerable"] is False and fake_llm.called("answer_question") == 0


def test_only_this_courses_materials_are_searched(alex, fake_llm):
    first = create_course(alex, "One")
    second = create_course(alex, "Two")
    add_lecture(alex, first["id"])
    assert ask(alex, second["id"], "What is deadlock mutual exclusion?").json()["answerable"] is False


def test_question_is_validated(alex):
    course = create_course(alex)
    assert ask(alex, course["id"], "").status_code == 422
    assert ask(alex, course["id"], "x" * 2001).status_code == 422
