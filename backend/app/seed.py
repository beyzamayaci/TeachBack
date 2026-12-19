"""Demo data for development and demos:  python -m app.seed   (add --reset to delete the demo data first).

It uses the app's own API in-process with a scripted model, so the data has exactly the shape real use creates and
Claude is never called. Safe to run twice: if the demo accounts exist it does nothing. Every demo account ends in
@teachback.dev, so --reset removes only them.
"""
import argparse
import sys
from datetime import datetime, timedelta

from fastapi.testclient import TestClient
from sqlalchemy import delete, select, update

from app.core.database import get_session_factory
from app.core.time import utcnow
from app.integrations.llm import get_llm_client
from app.integrations.llm.base import LLMClient
from app.integrations.llm.schemas import (
    ConceptExtractionResult,
    ExtractedConcept,
    ExtractedRelation,
    EvaluationResult,
    FollowUpQuestionResult,
    LLMConceptResult,
    TransferTaskResult,
)

DEMO_DOMAIN = "@teachback.dev"
PASSWORD = "Demo12345!"
SCHOOL = {"university": "Yaşar University", "department": "Software Engineering", "year": "3rd year", "semester": "Fall"}

OS_TEXT = (
    "[[slide 4]]\nDeadlock: a set of processes each waiting for a resource held by another process in the set.\n\n"
    "[[slide 6]]\nMutual exclusion: a resource can be used by only one process at a time.\n"
    "Hold and wait: a process holds one resource while waiting for another.\n\n"
    "[[slide 7]]\nNo preemption: a held resource cannot be forcibly taken away.\n"
    "Circular wait: processes form a cycle, each waiting on the next.\n\n"
    "[[slide 15]]\nThe Banker's algorithm checks whether a request leaves the system in a safe state.\n\n"
    "[[slide 20]]\nPaging: memory is split into fixed-size pages so a process need not be stored in one block.\n"
)
DS_TEXT = (
    "[[slide 2]]\nLinked list: nodes that each point to the next node.\n"
    "Stack: last in, first out. Queue: first in, first out.\n\n"
    "[[slide 5]]\nBinary tree: every node has at most two children.\n\n"
    "[[slide 8]]\nHash table: a hash function maps a key to a slot, and collisions must be handled.\n"
)
EXTRACTIONS = {
    "Operating Systems": ConceptExtractionResult(
        concepts=[
            ExtractedConcept(name="Deadlock", description="Processes wait for each other forever.", difficulty=3),
            ExtractedConcept(name="Mutual exclusion", description="One process uses a resource at a time.", difficulty=1),
            ExtractedConcept(name="Hold and wait", description="A process keeps a resource while waiting.", difficulty=2),
            ExtractedConcept(name="No preemption", description="A held resource cannot be taken away.", difficulty=2),
            ExtractedConcept(name="Circular wait", description="Processes wait in a cycle.", difficulty=2),
            ExtractedConcept(name="Banker's algorithm", description="Checks that a request keeps the system safe.", difficulty=4),
            ExtractedConcept(name="Paging", description="Memory split into fixed-size pages.", difficulty=3),
        ],
        relations=[
            ExtractedRelation(source="Hold and wait", target="Deadlock", relation_type="part_of"),
            ExtractedRelation(source="Circular wait", target="Deadlock", relation_type="part_of"),
            ExtractedRelation(source="No preemption", target="Deadlock", relation_type="part_of"),
            ExtractedRelation(source="Mutual exclusion", target="Deadlock", relation_type="prerequisite"),
            ExtractedRelation(source="Deadlock", target="Banker's algorithm", relation_type="prerequisite"),
        ],
    ),
    "Data Structures": ConceptExtractionResult(
        concepts=[
            ExtractedConcept(name="Linked list", description="Nodes pointing to the next node.", difficulty=2),
            ExtractedConcept(name="Stack", description="Last in, first out.", difficulty=1),
            ExtractedConcept(name="Queue", description="First in, first out.", difficulty=1),
            ExtractedConcept(name="Binary tree", description="Each node has at most two children.", difficulty=3),
            ExtractedConcept(name="Hash table", description="Keys mapped to slots by a hash function.", difficulty=3),
        ],
        relations=[ExtractedRelation(source="Linked list", target="Binary tree", relation_type="prerequisite")],
    ),
}
MATERIALS = {"Operating Systems": ("Lecture 7 - Deadlocks", OS_TEXT), "Data Structures": ("Lecture 2 - Basics", DS_TEXT)}

C, P, W, U, N = "correct", "partially_correct", "incorrect", "uncertain", "not_mentioned"
# (days ago, course, concept to teach back, {concept: status}). Concepts not listed count as not mentioned.
DEADLOCK = "Deadlock"


def _os_session(days, target, plan):
    return (days, "Operating Systems", target, plan)


# The jury account: a few days of activity with a mix of results.
DEMO_ACCOUNT = ("demo", "Demo Öğrenci", [
    _os_session(6, DEADLOCK, {DEADLOCK: P, "Hold and wait": C, "Circular wait": C, "No preemption": P, "Mutual exclusion": N}),
    _os_session(4, "Hold and wait", {"Hold and wait": C}),
    _os_session(3, "No preemption", {"No preemption": P}),
    _os_session(1, "Banker's algorithm", {"Banker's algorithm": W}),
    _os_session(0, "Paging", {"Paging": C}),
], ["Data Structures", "Discrete Mathematics"])

PEERS = [
    ("ayse", "Ayşe Yılmaz", [
        _os_session(8, DEADLOCK, {DEADLOCK: C, "Hold and wait": W, "Circular wait": C, "No preemption": W, "Mutual exclusion": C}),
        _os_session(5, "Banker's algorithm", {"Banker's algorithm": W}),
        (2, "Data Structures", "Hash table", {"Hash table": W}),
    ], ["Data Structures", "Discrete Mathematics", "Calculus I"]),
    ("mehmet", "Mehmet Kaya", [
        _os_session(7, DEADLOCK, {DEADLOCK: P, "Hold and wait": P, "Circular wait": C, "No preemption": W}),
        _os_session(3, "Banker's algorithm", {"Banker's algorithm": P}),
        (1, "Data Structures", "Hash table", {"Hash table": P}),
    ], ["Data Structures", "Calculus I"]),
    ("zeynep", "Zeynep Arslan", [
        _os_session(9, DEADLOCK, {DEADLOCK: C, "Hold and wait": C, "Circular wait": C, "No preemption": P}),
        _os_session(4, "Banker's algorithm", {"Banker's algorithm": W}),
        (6, "Data Structures", "Hash table", {"Hash table": C}),
    ], ["Data Structures", "Discrete Mathematics"]),
    ("can", "Can Demir", [
        _os_session(5, DEADLOCK, {DEADLOCK: W, "Hold and wait": W, "Circular wait": P, "No preemption": W}),
        _os_session(2, "Paging", {"Paging": P}),
    ], ["Data Structures", "Calculus I", "Discrete Mathematics"]),
    ("elif", "Elif Şahin", [
        _os_session(6, DEADLOCK, {DEADLOCK: P, "Hold and wait": W, "Circular wait": C, "No preemption": C}),
        _os_session(1, "Banker's algorithm", {"Banker's algorithm": W}),
    ], ["Data Structures"]),
]


class ScriptedLLM(LLMClient):
    """Returns the planned status for each concept. Never touches the network."""

    def __init__(self) -> None:
        self.plan: dict[str, str] = {}

    def extract_concepts(self, text):
        return EXTRACTIONS["Operating Systems" if "Deadlock" in text else "Data Structures"]

    def evaluate_explanation(self, concept_name, criteria, explanation, sources):
        quote = explanation[:60].strip()  # an exact quote of the student's own text, as the rules require
        results = []
        for criterion in criteria:
            status = self.plan.get(criterion.name, N)
            results.append(
                LLMConceptResult(
                    concept_id=criterion.concept_id,
                    status=status,
                    student_evidence=None if status == N else quote,
                    expected_understanding="What the course says.",
                    reasoning="Because of what the student wrote.",
                    confidence="low" if status == U else "high",
                    follow_up_needed=False,
                )
            )
        return EvaluationResult(concept_results=results)

    def answer_question(self, question, sources):  # not needed for the demo data
        raise NotImplementedError

    def generate_follow_up(self, *args, **kwargs):  # only reached if a plan uses "uncertain"
        return FollowUpQuestionResult(question="Can you give one example of this in your own words?", why_asked="Your explanation left this open.")

    def generate_transfer_task(self, *args, **kwargs):
        return TransferTaskResult(scenario="Describe a new situation where you would use this idea. What happens?")

    def evaluate_answer(self, *args, **kwargs):
        raise NotImplementedError


def _explanation(concept: str) -> str:
    return f"This is how I understand {concept} in my own words, after reading the lecture slides carefully."


def _seed_student(client: TestClient, llm: ScriptedLLM, key: str, name: str, sessions, past_courses) -> list[tuple[int, int]]:
    """Creates one student with the given activity. Returns [(session_id, days_ago)] so the dates can be moved back."""
    response = client.post("/api/auth/register", json={"full_name": name, "email": f"{key}{DEMO_DOMAIN}", "password": PASSWORD})
    response.raise_for_status()
    headers = {"Authorization": f"Bearer {response.json()['access_token']}"}
    client.put(
        "/api/me/profile", headers=headers,
        json={**SCHOOL, "past_courses": [{"name": c, "result": "passed"} for c in past_courses], "share_with_community": True},
    ).raise_for_status()

    courses: dict[str, tuple[int, dict[str, int]]] = {}
    created: list[tuple[int, int]] = []
    for days_ago, course_title, target, plan in sessions:
        if course_title not in courses:
            course = client.post("/api/courses", headers=headers, json={"title": course_title}).json()
            title, text = MATERIALS[course_title]
            client.post(f"/api/courses/{course['id']}/materials/text", headers=headers, json={"title": title, "text": text}).raise_for_status()
            client.post(f"/api/courses/{course['id']}/analyze", headers=headers).raise_for_status()
            ids = {c["name"]: c["id"] for c in client.get(f"/api/courses/{course['id']}/concepts", headers=headers).json()}
            courses[course_title] = (course["id"], ids)
        course_id, ids = courses[course_title]
        llm.plan = plan
        session = client.post("/api/teachback/sessions", headers=headers, json={"course_id": course_id, "concept_id": ids[target]})
        session.raise_for_status()
        session_id = session.json()["id"]
        client.post(f"/api/teachback/sessions/{session_id}/explanation", headers=headers, json={"text": _explanation(target)}).raise_for_status()
        client.post(f"/api/teachback/sessions/{session_id}/complete", headers=headers).raise_for_status()
        created.append((session_id, days_ago))
    return created


def _move_back_in_time(db, created: list[tuple[int, int]]) -> None:
    """Spreads the activity over past days, so streaks, the daily chart and 're-check' hints look real."""
    from app.modules.student_knowledge.model import StudentConceptState
    from app.modules.teachback.model import SessionMessage, TeachbackSession

    noon = utcnow().replace(hour=12, minute=0, second=0, microsecond=0)
    for session_id, days_ago in created:
        day: datetime = noon - timedelta(days=days_ago)
        if days_ago == 0:
            day = min(day, utcnow() - timedelta(minutes=30))
        messages = list(db.scalars(select(SessionMessage).where(SessionMessage.session_id == session_id).order_by(SessionMessage.id)))
        for i, message in enumerate(messages):
            message.created_at = day + timedelta(minutes=i)
        db.execute(update(TeachbackSession).where(TeachbackSession.id == session_id).values(created_at=day, updated_at=day + timedelta(minutes=len(messages))))
    db.flush()
    # each student's concept states carry the time of that student's latest session
    latest_by_user: dict[int, int] = {}
    for session_id, days_ago in created:
        user_id = db.scalar(select(TeachbackSession.user_id).where(TeachbackSession.id == session_id))
        latest_by_user[user_id] = min(days_ago, latest_by_user.get(user_id, days_ago))
    for user_id, days_ago in latest_by_user.items():
        db.execute(update(StudentConceptState).where(StudentConceptState.user_id == user_id).values(last_assessed_at=noon - timedelta(days=days_ago)))
    db.commit()


def reset(db) -> int:
    from app.modules.auth.model import User

    ids = list(db.scalars(select(User.id).where(User.email.like(f"%{DEMO_DOMAIN}"))))
    if ids:
        db.execute(delete(User).where(User.id.in_(ids)))  # the database cascades to courses, sessions, profiles
        db.commit()
    return len(ids)


def run_seed(client: TestClient, session_factory) -> str:
    from app.modules.auth.model import User

    with session_factory() as db:
        if db.scalar(select(User.id).where(User.email == f"{DEMO_ACCOUNT[0]}{DEMO_DOMAIN}")):
            return "Demo data already exists. Use --reset to rebuild it."
    llm = ScriptedLLM()
    previous = client.app.dependency_overrides.get(get_llm_client)
    client.app.dependency_overrides[get_llm_client] = lambda: llm
    try:
        created: list[tuple[int, int]] = []
        for key, name, sessions, past in [DEMO_ACCOUNT, *PEERS]:
            created += _seed_student(client, llm, key, name, sessions, past)
    finally:
        if previous is None:
            client.app.dependency_overrides.pop(get_llm_client, None)
        else:
            client.app.dependency_overrides[get_llm_client] = previous
    with session_factory() as db:
        _move_back_in_time(db, created)
    return f"Created {1 + len(PEERS)} demo students ({DEMO_DOMAIN}), password {PASSWORD}. Jury account: {DEMO_ACCOUNT[0]}{DEMO_DOMAIN}"


def main() -> int:
    parser = argparse.ArgumentParser(description="Add demo data.")
    parser.add_argument("--reset", action="store_true", help="delete the demo accounts and their data first")
    args = parser.parse_args()
    from app.main import create_app

    factory = get_session_factory()
    if args.reset:
        with factory() as db:
            print(f"Removed {reset(db)} demo accounts.")
    with TestClient(create_app()) as client:
        print(run_seed(client, factory))
    return 0


if __name__ == "__main__":
    sys.exit(main())
