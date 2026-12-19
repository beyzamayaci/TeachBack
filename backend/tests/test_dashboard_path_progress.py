from app.integrations.llm.schemas import EvaluationResult
from tests.conftest import add_lecture, create_course
from tests.fakes import result
from tests.test_teachback_flow import EXPLANATION, Q_CYCLE, Q_HOLD, Q_VAGUE, concept_states, explain, scripted_evaluation


def start(api, course, concept_id):
    response = api.post("/api/teachback/sessions", json={"course_id": course["id"], "concept_id": concept_id})
    assert response.status_code in (200, 201), response.text
    return response.json()


# ------------------------------------------------------------------------------------ learning path
def test_learning_path_before_any_assessment(alex, course_with_concepts):
    course, ids = course_with_concepts
    items = alex.get(f"/api/courses/{course['id']}/learning-path").json()
    assert [i["name"] for i in items] == ["Mutual exclusion", "Hold and wait", "Circular wait", "No preemption", "Deadlock"]
    assert [i["position"] for i in items] == [1, 2, 3, 4, 5]
    assert all(i["status"] == "up_next" and i["activity"] == "teachback" for i in items[:4])
    deadlock = items[4]
    # only "Mutual exclusion" is a prerequisite; the other three are part_of edges and do not block
    assert deadlock["status"] == "unlocks_later" and deadlock["reason"] == "Needs Mutual exclusion first."
    assert deadlock["blocked_by"] == [items[0]["concept_id"]]
    assert len(alex.get(f"/api/courses/{course['id']}/learning-path?limit=2").json()) == 2
    assert alex.get(f"/api/courses/{course['id']}/learning-path?limit=0").status_code == 422


def test_learning_path_follows_the_evidence(alex, course_with_concepts, fake_llm):
    course, ids = course_with_concepts
    fake_llm.evaluation = scripted_evaluation(ids)
    session = start(alex, course, ids["Deadlock"])
    explain(alex, session["id"])
    items = {i["name"]: i for i in alex.get(f"/api/courses/{course['id']}/learning-path").json()}
    assert items["Hold and wait"]["status"] == "done" and items["Circular wait"]["status"] == "done"
    assert items["No preemption"]["activity"] == "follow_up" and "One question" in items["No preemption"]["reason"]
    assert items["Deadlock"]["activity"] == "review" and "mix-up" in items["Deadlock"]["reason"]
    assert items["Mutual exclusion"]["activity"] == "teachback"  # not mentioned: still to explain, never marked wrong
    assert "building block of Deadlock" in items["Mutual exclusion"]["reason"]


# ------------------------------------------------------------------------------------ dashboard
def test_dashboard_for_a_new_user(alex):
    body = alex.get("/api/dashboard").json()
    assert body["user"]["email"] == "alex@example.com"
    assert body["pending_follow_up"] is None and body["todays_loop"] == [] and body["focus_next"] == []
    assert body["recent_sessions"] == [] and body["courses"] == [] and body["streak_days"] == 0
    assert len(body["week_activity"]) == 7 and not any(d["active"] for d in body["week_activity"])


def test_dashboard_with_an_open_follow_up(alex, course_with_concepts, fake_llm):
    course, ids = course_with_concepts
    fake_llm.evaluation = scripted_evaluation(ids)
    session = start(alex, course, ids["Deadlock"])
    explain(alex, session["id"])
    body = alex.get("/api/dashboard").json()

    assert body["pending_follow_up"] == {
        "session_id": session["id"], "concept_id": ids["No preemption"], "concept_name": "No preemption",
        "course_id": course["id"], "course_title": "Operating Systems",
    }
    assert [(s["step"], s["state"]) for s in body["todays_loop"]] == [
        ("explain", "done"), ("clear_it_up", "ready"), ("use_it_for_real", "locked"),
    ]
    assert body["focus_next"][0]["activity"] == "follow_up" and body["focus_next"][0]["course_title"] == "Operating Systems"
    assert len(body["focus_next"]) == 3
    assert body["recent_sessions"][0]["id"] == session["id"]
    assert body["courses"][0]["status_counts"]["mastered"] == 2
    assert body["streak_days"] == 1 and body["week_activity"][-1]["active"] is True


def test_dashboard_loop_unlocks_transfer_after_the_follow_up(alex, course_with_concepts, fake_llm):
    course, ids = course_with_concepts
    fake_llm.evaluation = scripted_evaluation(ids)
    session = start(alex, course, ids["Deadlock"])
    explain(alex, session["id"])
    alex.post(f"/api/teachback/sessions/{session['id']}/follow-up-answer", json={"text": "", "skipped": True})
    loop = alex.get("/api/dashboard").json()["todays_loop"]
    assert [s["state"] for s in loop] == ["done", "done", "ready"]
    assert alex.get("/api/dashboard").json()["pending_follow_up"] is None


def test_dashboard_only_shows_own_data(alex, maria, course_with_concepts, fake_llm):
    course, ids = course_with_concepts
    fake_llm.evaluation = scripted_evaluation(ids)
    explain(alex, start(alex, course, ids["Deadlock"])["id"])
    other = maria.get("/api/dashboard").json()
    assert other["courses"] == [] and other["pending_follow_up"] is None and other["recent_sessions"] == []


def test_streak_counting():
    from datetime import date, timedelta

    from app.modules.dashboard.service import compute_streak

    today = date(2026, 12, 19)
    days = {today - timedelta(days=n) for n in (0, 1, 2, 4)}
    assert compute_streak(days, today) == 3
    assert compute_streak({today - timedelta(days=1), today - timedelta(days=2)}, today) == 2  # not worked yet today
    assert compute_streak({today - timedelta(days=3)}, today) == 0
    assert compute_streak(set(), today) == 0


# ------------------------------------------------------------------------------------ progress
def test_progress_compares_only_the_same_concept_across_sessions(alex, course_with_concepts, fake_llm):
    course, ids = course_with_concepts
    cid = course["id"]
    # session 1 on Deadlock: Hold and wait is partly right, Circular wait is correct
    fake_llm.evaluation = EvaluationResult(
        concept_results=[
            result(ids["Hold and wait"], "partially_correct", Q_HOLD),
            result(ids["Circular wait"], "correct", Q_CYCLE),
        ]
    )
    first = start(alex, course, ids["Deadlock"])
    explain(alex, first["id"])
    alex.post(f"/api/teachback/sessions/{first['id']}/complete")

    progress = alex.get(f"/api/courses/{cid}/progress").json()
    assert progress["comparisons"] == []  # one session is not enough to compare
    assert {c["name"] for c in progress["not_enough_evidence"]} == {"Hold and wait", "Circular wait"}

    # session 2 on Hold and wait: now correct
    fake_llm.evaluation = EvaluationResult(concept_results=[result(ids["Hold and wait"], "correct", Q_HOLD)])
    second = start(alex, course, ids["Hold and wait"])
    explain(alex, second["id"], EXPLANATION)

    progress = alex.get(f"/api/courses/{cid}/progress").json()
    assert len(progress["comparisons"]) == 1
    comparison = progress["comparisons"][0]
    assert comparison["name"] == "Hold and wait"
    assert (comparison["first_status"], comparison["latest_status"]) == ("partially_correct", "correct")
    assert comparison["first_assessed_at"].endswith("Z") and comparison["latest_assessed_at"] >= comparison["first_assessed_at"]
    assert [c["name"] for c in progress["not_enough_evidence"]] == ["Circular wait"]
    assert progress["status_counts"]["mastered"] == 2 and progress["status_counts"]["needs_review"] == 0


def test_progress_ignores_not_mentioned_and_one_session_with_several_steps(alex, course_with_concepts, fake_llm):
    course, ids = course_with_concepts
    fake_llm.evaluation = scripted_evaluation(ids)
    session = start(alex, course, ids["Deadlock"])
    explain(alex, session["id"])
    alex.post(f"/api/teachback/sessions/{session['id']}/follow-up-answer", json={"text": "", "skipped": True})
    progress = alex.get(f"/api/courses/{course['id']}/progress").json()
    assert progress["comparisons"] == []
    names = {c["name"] for c in progress["not_enough_evidence"]}
    assert "Mutual exclusion" not in names  # not mentioned is not an assessment
    assert {"Deadlock", "Hold and wait", "Circular wait", "No preemption"} == names


def test_concept_history(alex, course_with_concepts, fake_llm):
    course, ids = course_with_concepts
    cid = course["id"]
    fake_llm.evaluation = scripted_evaluation(ids)
    session = start(alex, course, ids["Deadlock"])
    explain(alex, session["id"])
    history = alex.get(f"/api/courses/{cid}/concepts/{ids['No preemption']}/history").json()
    assert history["name"] == "No preemption"
    assert [(a["status"], a["source_type"], a["student_evidence"]) for a in history["assessments"]] == [("uncertain", "explanation", Q_VAGUE)]
    assert alex.get(f"/api/courses/{cid}/concepts/{ids['Mutual exclusion']}/history").json()["assessments"] == []
    assert alex.get(f"/api/courses/{cid}/concepts/99999/history").status_code == 404


# ------------------------------------------------------------------------------------ analysis
def test_analysis_shows_daily_activity_and_term_states(alex, maria, course_with_concepts, fake_llm):
    course, ids = course_with_concepts
    cid = course["id"]
    empty = alex.get(f"/api/courses/{cid}/analysis").json()
    assert len(empty["days"]) == 14 and empty["total_assessments"] == 0 and empty["active_days"] == 0
    assert {t["state"] for t in empty["terms"]} == {"not_checked"}  # no evidence is not "not learned"

    fake_llm.evaluation = EvaluationResult(
        concept_results=[
            result(ids["Hold and wait"], "correct", Q_HOLD),
            result(ids["Circular wait"], "partially_correct", Q_CYCLE),
            result(ids["No preemption"], "incorrect", "the CPU scheduler gives too much time to one process"),
            result(ids["Mutual exclusion"], "not_mentioned", None),
        ]
    )
    explain(alex, start(alex, course, ids["Deadlock"])["id"])
    body = alex.get(f"/api/courses/{cid}/analysis").json()
    states = {t["name"]: t["state"] for t in body["terms"]}
    assert states["Hold and wait"] == "learned" and states["Circular wait"] == "learning"
    assert states["No preemption"] == "not_learned"
    assert states["Mutual exclusion"] == "not_checked"  # not mentioned is not incorrect
    today = body["days"][-1]
    assert today["assessments"] == 3 and today["concepts"] == 3 and today["learned"] == 1
    assert body["active_days"] == 1 and all(d["assessments"] == 0 for d in body["days"][:-1])
    assert maria.get(f"/api/courses/{cid}/analysis").status_code == 404  # not her course


def test_explanation_has_no_minimum_length(alex, course_with_concepts, fake_llm):
    course, ids = course_with_concepts
    fake_llm.evaluation = scripted_evaluation(ids)
    session = start(alex, course, ids["Deadlock"])
    assert explain(alex, session["id"], "short").status_code == 200
