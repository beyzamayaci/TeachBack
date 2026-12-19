import pytest

from app.core.exceptions import AIInvalidOutputError, AITimeoutError
from app.integrations.llm.schemas import AnswerEvaluationResult, EvaluationResult
from tests.conftest import create_course
from tests.fakes import result

EXPLANATION = (
    "A deadlock happens when two processes each hold a resource and wait for the other one's resource, so neither can "
    "continue. For example, process A has the printer and wants the scanner, while B has the scanner and wants the printer. "
    "I think it also happens when the CPU scheduler gives too much time to one process and starves the others. "
    "You can fix it by restarting the computer."
)
Q_CAUSE = "the CPU scheduler gives too much time to one process and starves the others"
Q_HOLD = "each hold a resource and wait for the other one's resource"
Q_CYCLE = "process A has the printer and wants the scanner, while B has the scanner and wants the printer"
Q_VAGUE = "so neither can continue"


def scripted_evaluation(ids):
    """Deadlock: mix-up; two conditions correct; No preemption: unclear; Mutual exclusion: not mentioned."""
    return EvaluationResult(
        concept_results=[
            result(ids["Deadlock"], "incorrect", Q_CAUSE, source_ref="S1"),
            result(ids["Hold and wait"], "correct", Q_HOLD),
            result(ids["Circular wait"], "correct", Q_CYCLE),
            result(ids["No preemption"], "uncertain", Q_VAGUE, confidence="low"),
            result(ids["Mutual exclusion"], "not_mentioned"),
        ]
    )


@pytest.fixture()
def started(alex, course_with_concepts, fake_llm):
    course, ids = course_with_concepts
    fake_llm.evaluation = scripted_evaluation(ids)
    response = alex.post("/api/teachback/sessions", json={"course_id": course["id"], "concept_id": ids["Deadlock"]})
    assert response.status_code == 201, response.text
    return course, ids, response.json()


def explain(api, session_id, text=EXPLANATION):
    return api.post(f"/api/teachback/sessions/{session_id}/explanation", json={"text": text})


def concept_states(api, course_id):
    return {c["name"]: c["state"] for c in api.get(f"/api/courses/{course_id}/concepts").json()}


# ------------------------------------------------------------------------------- starting
def test_start_session(started):
    _, ids, session = started
    assert session["status"] == "active" and session["concept_name"] == "Deadlock"
    assert session["prompt"] == "Explain Deadlock like you're telling a friend."
    assert session["overall_score"] is None


def test_starting_again_returns_the_open_session(alex, started):
    course, ids, session = started
    again = alex.post("/api/teachback/sessions", json={"course_id": course["id"], "concept_id": ids["Deadlock"]})
    assert again.status_code == 200 and again.json()["id"] == session["id"]
    other = alex.post("/api/teachback/sessions", json={"course_id": course["id"], "concept_id": ids["Hold and wait"]})
    assert other.status_code == 201 and other.json()["id"] != session["id"]


def test_start_validates_course_and_concept(alex, maria, started):
    course, ids, _ = started
    assert maria.post("/api/teachback/sessions", json={"course_id": course["id"], "concept_id": ids["Deadlock"]}).status_code == 404
    assert alex.post("/api/teachback/sessions", json={"course_id": course["id"], "concept_id": 9999}).status_code == 404
    other_course = create_course(alex, "Other")
    assert alex.post("/api/teachback/sessions", json={"course_id": other_course["id"], "concept_id": ids["Deadlock"]}).status_code == 404


# ------------------------------------------------------------------------------- explanation / analysis
def test_explanation_is_evaluated_per_concept_with_evidence(alex, started, fake_llm):
    course, ids, session = started
    response = explain(alex, session["id"])
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["original_explanation"] == EXPLANATION

    by_name = {r["concept_name"]: r for r in body["concept_results"]}
    assert list(by_name) == ["Deadlock", "Hold and wait", "Circular wait", "No preemption", "Mutual exclusion"]
    assert by_name["Hold and wait"]["status"] == "correct"
    assert by_name["Deadlock"]["status"] == "incorrect"
    assert by_name["No preemption"]["status"] == "uncertain" and by_name["No preemption"]["follow_up_needed"] is True
    assert by_name["Mutual exclusion"]["status"] == "not_mentioned"
    assert by_name["Mutual exclusion"]["student_evidence"] is None and by_name["Mutual exclusion"]["confidence"] == "not_assessed"

    # evidence is a real quote, and the span points at it in the original text
    for name in ("Hold and wait", "Deadlock", "Circular wait"):
        span = by_name[name]["evidence_span"]
        assert EXPLANATION[span["start"] : span["end"]] == by_name[name]["student_evidence"]
    # the source comes from the retrieved material, never from the model's own claim
    assert by_name["Deadlock"]["source"]["material_title"] == "Lecture 7 - Deadlocks"

    # the model received the criteria (the concept and its parts) and the sources
    _, (concept_name, criteria, explanation, sources) = next(c for c in fake_llm.calls if c[0] == "evaluate_explanation")
    assert concept_name == "Deadlock" and len(criteria) == 5 and explanation == EXPLANATION and sources


def test_not_mentioned_never_counts_as_wrong_and_only_evidence_changes_state(alex, started):
    course, ids, session = started
    body = explain(alex, session["id"]).json()
    updates = {u["concept_id"]: u for u in body["state_updates"]}
    assert updates[ids["Hold and wait"]] == {"concept_id": ids["Hold and wait"], "status": "mastered", "mastery_score": 90.0}
    assert updates[ids["Deadlock"]]["status"] == "misconception" and updates[ids["Deadlock"]]["mastery_score"] == 20.0
    assert ids["Mutual exclusion"] not in updates and ids["No preemption"] not in updates

    states = concept_states(alex, course["id"])
    assert states["Mutual exclusion"]["status"] == "not_started"  # not mentioned is not incorrect
    assert states["No preemption"]["status"] == "not_started"  # uncertain is not a gap
    assert states["Circular wait"]["status"] == "mastered"
    assert states["Deadlock"]["last_assessed_at"].endswith("Z")


def test_misconception_text_is_kept_on_the_state(alex, started, db_session):
    course, ids, session = started
    explain(alex, session["id"])
    from app.modules.student_knowledge.model import StudentConceptState

    state = db_session.query(StudentConceptState).filter_by(concept_id=ids["Deadlock"]).one()
    assert state.misconceptions[0]["statement"] == Q_CAUSE and state.misconceptions[0]["resolved"] is False
    assert state.misconceptions[0]["session_id"] == session["id"]


def test_finding_without_a_real_quote_is_downgraded_to_uncertain(alex, started, fake_llm):
    course, ids, session = started
    fake_llm.evaluation = EvaluationResult(
        concept_results=[
            result(ids["Deadlock"], "incorrect", "a sentence the student never wrote"),
            result(ids["Hold and wait"], "correct", None),  # no quote at all
            result(ids["Circular wait"], "not_mentioned", "should be ignored"),
        ]
    )
    body = explain(alex, session["id"]).json()
    by_name = {r["concept_name"]: r for r in body["concept_results"]}
    assert by_name["Deadlock"]["status"] == "uncertain" and by_name["Deadlock"]["student_evidence"] is None
    assert by_name["Hold and wait"]["status"] == "uncertain"
    assert by_name["Circular wait"]["status"] == "not_mentioned" and by_name["Circular wait"]["student_evidence"] is None
    assert body["state_updates"] == []  # nothing was proven, so no concept state changed
    assert all(s["status"] == "not_started" for s in concept_states(alex, course["id"]).values())


def test_quote_matching_ignores_case_and_spacing_but_reports_the_real_text(alex, started, fake_llm):
    course, ids, session = started
    fake_llm.evaluation = EvaluationResult(
        concept_results=[result(ids["Hold and wait"], "correct", "EACH HOLD a resource   and wait")]
    )
    body = explain(alex, session["id"]).json()
    hold = next(r for r in body["concept_results"] if r["concept_name"] == "Hold and wait")
    assert hold["status"] == "correct" and hold["student_evidence"] == "each hold a resource and wait"


def test_missing_and_unknown_results_from_the_model(alex, started, fake_llm):
    course, ids, session = started
    fake_llm.evaluation = EvaluationResult(
        concept_results=[
            result(ids["Deadlock"], "correct", Q_HOLD),
            result(123456, "correct", Q_HOLD),  # not a criterion: ignored
        ]
    )
    body = explain(alex, session["id"]).json()
    assert [r["concept_id"] for r in body["concept_results"]] == [ids["Deadlock"], ids["Hold and wait"], ids["Circular wait"], ids["No preemption"], ids["Mutual exclusion"]]
    skipped = body["concept_results"][1]
    assert skipped["status"] == "uncertain" and skipped["confidence"] == "not_assessed" and skipped["follow_up_needed"] is False
    assert body["follow_up"] is None  # skipped criteria are not turned into questions


def test_explanation_rules(alex, maria, started):
    course, ids, session = started
    assert explain(alex, session["id"], "").status_code == 422  # empty is rejected, short is fine
    assert explain(maria, session["id"]).status_code == 404  # someone else's session
    assert explain(alex, session["id"]).status_code == 200
    assert explain(alex, session["id"]).status_code == 409  # one explanation per session
    assert explain(alex, 99999).status_code == 404


def test_ai_failure_saves_nothing_and_can_be_retried(alex, started, fake_llm):
    course, ids, session = started
    fake_llm.error = AIInvalidOutputError("bad")
    assert explain(alex, session["id"]).status_code == 502
    fake_llm.error = AITimeoutError("slow")
    assert explain(alex, session["id"]).status_code == 504
    assert alex.get(f"/api/teachback/sessions/{session['id']}").json()["messages"] == []
    fake_llm.error = None
    assert explain(alex, session["id"]).status_code == 200


def test_follow_up_generation_failure_keeps_the_evaluation(alex, started, fake_llm):
    course, ids, session = started
    fake_llm.follow_up_error = AITimeoutError("slow")
    body = explain(alex, session["id"]).json()
    assert body["follow_up"] is None
    assert len(body["concept_results"]) == 5
    detail = alex.get(f"/api/teachback/sessions/{session['id']}").json()
    assert detail["pending_follow_up"] is None and len(detail["messages"]) == 2


# ------------------------------------------------------------------------------- follow-up
def test_follow_up_question_and_answer_resolve_an_uncertain_concept(alex, started, fake_llm):
    course, ids, session = started
    body = explain(alex, session["id"]).json()
    assert body["follow_up"]["target_concept_id"] == ids["No preemption"]
    assert "scanner" in body["follow_up"]["question"] and body["follow_up"]["why_asked"]

    detail = alex.get(f"/api/teachback/sessions/{session['id']}").json()
    assert detail["pending_follow_up"]["question"] == body["follow_up"]["question"]
    types = [(m["role"], m["type"]) for m in detail["messages"]]
    assert types == [("student", "explanation"), ("agent", "evaluation"), ("agent", "follow_up_question")]
    assert detail["messages"][0]["content"] == EXPLANATION  # the original text is preserved unchanged

    answer = "Yes, the deadlock would be gone, because a held resource can be taken away."
    fake_llm.answer_evaluation = AnswerEvaluationResult(
        concept_result=result(ids["No preemption"], "correct", "a held resource can be taken away")
    )
    response = alex.post(f"/api/teachback/sessions/{session['id']}/follow-up-answer", json={"text": answer})
    assert response.status_code == 200, response.text
    out = response.json()
    assert out["concept_result"]["status"] == "correct" and out["concept_result"]["student_evidence"] == "a held resource can be taken away"
    assert out["concept_result"]["evidence_span"] is None  # the quote comes from the answer, not the explanation
    assert out["follow_up"] is None
    assert out["state_updates"] == [{"concept_id": ids["No preemption"], "status": "mastered", "mastery_score": 90.0}]
    assert concept_states(alex, course["id"])["No preemption"]["status"] == "mastered"

    after = alex.get(f"/api/teachback/sessions/{session['id']}").json()
    assert after["pending_follow_up"] is None
    assert [m["type"] for m in after["messages"]][-2:] == ["follow_up_answer", "follow_up_evaluation"]
    # no second question is open, so answering again is a conflict
    assert alex.post(f"/api/teachback/sessions/{session['id']}/follow-up-answer", json={"text": "again"}).status_code == 409


def test_skipping_the_follow_up_keeps_the_concept_open(alex, started):
    course, ids, session = started
    explain(alex, session["id"])
    response = alex.post(f"/api/teachback/sessions/{session['id']}/follow-up-answer", json={"text": "", "skipped": True})
    assert response.status_code == 200
    out = response.json()
    assert out["concept_result"]["status"] == "uncertain" and out["follow_up"] is None and out["state_updates"] == []
    assert concept_states(alex, course["id"])["No preemption"]["status"] == "not_started"
    detail = alex.get(f"/api/teachback/sessions/{session['id']}").json()
    assert detail["pending_follow_up"] is None


def test_follow_up_answer_validation(alex, started):
    course, ids, session = started
    url = f"/api/teachback/sessions/{session['id']}/follow-up-answer"
    assert alex.post(url, json={"text": "answer"}).status_code == 409  # no question yet
    explain(alex, session["id"])
    assert alex.post(url, json={"text": "   "}).status_code == 422  # empty and not skipped


def test_still_unclear_answer_gets_one_more_question_then_stops(alex, started, fake_llm):
    course, ids, session = started
    explain(alex, session["id"])
    fake_llm.answer_evaluation = AnswerEvaluationResult(
        concept_result=result(ids["No preemption"], "uncertain", "maybe", confidence="low")
    )
    url = f"/api/teachback/sessions/{session['id']}/follow-up-answer"
    first = alex.post(url, json={"text": "maybe it could be taken, maybe not"}).json()
    assert first["follow_up"] is not None and first["concept_result"]["status"] == "uncertain"
    # the second question is told which questions were already asked
    assert fake_llm.calls[-1][1][1] == [fake_llm.follow_up.question]
    second = alex.post(url, json={"text": "I really do not know, maybe"}).json()
    assert second["follow_up"] is None  # at most 2 follow-up rounds
    assert alex.get(f"/api/teachback/sessions/{session['id']}").json()["pending_follow_up"] is None


# ------------------------------------------------------------------------------- transfer
def test_transfer_flow(alex, started, fake_llm):
    course, ids, session = started
    url = f"/api/teachback/sessions/{session['id']}"
    assert alex.post(f"{url}/transfer").status_code == 409  # nothing explained yet
    explain(alex, session["id"])
    assert alex.post(f"{url}/transfer").status_code == 409  # a follow-up question is still open
    alex.post(f"{url}/follow-up-answer", json={"text": "", "skipped": True})

    task = alex.post(f"{url}/transfer")
    assert task.status_code == 200 and task.json()["scenario"] == fake_llm.transfer.scenario
    assert task.json()["target_concept_id"] == ids["Deadlock"]
    again = alex.post(f"{url}/transfer").json()
    assert again["message_id"] == task.json()["message_id"] and fake_llm.called("generate_transfer_task") == 1

    answer = "Both threads would wait for each other, because each holds one lock and needs the other."
    fake_llm.answer_evaluation = AnswerEvaluationResult(
        concept_result=result(ids["Deadlock"], "correct", "each holds one lock and needs the other")
    )
    out = alex.post(f"{url}/transfer-answer", json={"text": answer})
    assert out.status_code == 200, out.text
    assert out.json()["concept_results"][0]["status"] == "correct"
    assert out.json()["state_updates"][0]["status"] == "mastered"
    assert alex.post(f"{url}/transfer-answer", json={"text": answer}).status_code == 409
    assert alex.post(f"{url}/transfer").status_code == 409  # already answered
    # the transfer result is the latest result for Deadlock in the feedback
    feedback = alex.get(f"{url}/feedback").json()
    deadlock = next(r for r in feedback["confirmed"] if r["concept_name"] == "Deadlock")
    assert deadlock["status"] == "correct"


def test_vague_transfer_answer_does_not_erase_earlier_evidence(alex, started, fake_llm):
    course, ids, session = started
    url = f"/api/teachback/sessions/{session['id']}"
    explain(alex, session["id"])
    alex.post(f"{url}/follow-up-answer", json={"text": "", "skipped": True})
    alex.post(f"{url}/transfer")
    fake_llm.answer_evaluation = AnswerEvaluationResult(concept_result=result(ids["Deadlock"], "not_mentioned"))
    alex.post(f"{url}/transfer-answer", json={"text": "I do not know what to say here."})
    feedback = alex.get(f"{url}/feedback").json()
    assert next(r for r in feedback["confirmed"] if r["concept_name"] == "Deadlock")["status"] == "incorrect"


# ------------------------------------------------------------------------------- review
def test_complete_and_feedback(alex, started, fake_llm):
    course, ids, session = started
    url = f"/api/teachback/sessions/{session['id']}"
    assert alex.post(f"{url}/complete").status_code == 409  # needs an explanation first
    assert alex.get(f"{url}/feedback").status_code == 409
    explain(alex, session["id"])
    fake_llm.answer_evaluation = AnswerEvaluationResult(
        concept_result=result(ids["No preemption"], "correct", "a held resource can be taken away")
    )
    alex.post(f"{url}/follow-up-answer", json={"text": "a held resource can be taken away, so no deadlock."})

    done = alex.post(f"{url}/complete")
    assert done.status_code == 200, done.text
    feedback = done.json()
    assert feedback["status"] == "completed"
    # Deadlock incorrect (0) + Hold and wait (1) + Circular wait (1) + No preemption (1) = 75; not_mentioned is left out
    assert feedback["overall_score"] == 75.0
    assert feedback["original_explanation"] == EXPLANATION
    assert {r["concept_name"] for r in feedback["confirmed"]} == {"Deadlock", "Hold and wait", "Circular wait", "No preemption"}
    assert [r["concept_name"] for r in feedback["not_confirmed"]] == ["Mutual exclusion"]
    assert "mix-up" in feedback["summary_feedback"] and "isn't a mistake" in feedback["summary_feedback"]
    moves = feedback["next_moves"]
    assert 1 <= len(moves) <= 3 and all(m["why"] for m in moves)
    assert moves[0]["type"] == "review" and "Deadlock" in moves[0]["label"]

    # completing again returns the same saved report; a completed session accepts no more steps
    assert alex.post(f"{url}/complete").json()["overall_score"] == 75.0
    assert explain(alex, session["id"]).status_code == 409
    assert alex.post(f"{url}/transfer").status_code == 409
    saved = alex.get(f"/api/teachback/sessions/{session['id']}").json()
    assert saved["status"] == "completed" and saved["overall_score"] == 75.0 and saved["summary_feedback"]

    # concept states survive completion
    assert concept_states(alex, course["id"])["No preemption"]["status"] == "mastered"


def test_score_is_empty_when_nothing_can_be_scored(alex, started, fake_llm):
    course, ids, session = started
    fake_llm.evaluation = EvaluationResult(
        concept_results=[result(ids["Deadlock"], "uncertain", Q_VAGUE), result(ids["Hold and wait"], "not_mentioned")]
    )
    explain(alex, session["id"])
    feedback = alex.post(f"/api/teachback/sessions/{session['id']}/complete").json()
    assert feedback["overall_score"] is None


def test_open_follow_up_is_the_first_next_move(alex, started):
    course, ids, session = started
    explain(alex, session["id"])
    moves = alex.get(f"/api/teachback/sessions/{session['id']}/feedback").json()["next_moves"]
    assert moves[0]["type"] == "follow_up" and moves[0]["concept_id"] == ids["No preemption"]


def test_session_list_filter_pagination_and_summary(alex, maria, started):
    course, ids, session = started
    explain(alex, session["id"])
    other = alex.post("/api/teachback/sessions", json={"course_id": course["id"], "concept_id": ids["Hold and wait"]}).json()

    page = alex.get("/api/teachback/sessions").json()
    assert page["total"] == 2 and [s["id"] for s in page["items"]] == [other["id"], session["id"]]
    deadlock = next(s for s in page["items"] if s["id"] == session["id"])
    assert deadlock["latest_summary"] == {"incorrect": 1, "correct": 2, "uncertain": 1, "not_mentioned": 1}

    assert alex.get("/api/teachback/sessions?limit=1&offset=1").json()["items"][0]["id"] == session["id"]
    assert alex.get(f"/api/teachback/sessions?course_id={course['id']}&status=active").json()["total"] == 2
    assert alex.get("/api/teachback/sessions?status=completed").json()["total"] == 0
    assert alex.get("/api/teachback/sessions?status=bogus").status_code == 422
    assert maria.get("/api/teachback/sessions").json() == {"items": [], "total": 0}
    assert maria.get(f"/api/teachback/sessions/{session['id']}").status_code == 404
    assert maria.get(f"/api/teachback/sessions/{session['id']}/feedback").status_code == 404
    assert maria.post(f"/api/teachback/sessions/{session['id']}/complete").status_code == 404


def test_deleting_the_course_removes_sessions_messages_and_states(alex, started, db_session):
    course, ids, session = started
    explain(alex, session["id"])
    assert alex.delete(f"/api/courses/{course['id']}").status_code == 204
    from app.modules.student_knowledge.model import StudentConceptState
    from app.modules.teachback.model import SessionMessage, TeachbackSession

    assert db_session.query(TeachbackSession).count() == 0
    assert db_session.query(SessionMessage).count() == 0
    assert db_session.query(StudentConceptState).count() == 0
