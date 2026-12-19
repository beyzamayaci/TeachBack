"""Imports the team's mock dataset (seed_data/mock_dataset_02):  python -m app.seed_dataset

What it does, always through the app's own API (so uploads are really parsed and nothing is written by hand):
  1. registers the students and saves their school profile;
  2. creates their courses and uploads the lecture PDFs;
  3. only when a model is available (ANTHROPIC_API_KEY is set): finds the concepts of every course, then submits the
     dataset's student explanations as TeachBack sessions and prints the AI's real result next to `expected_status`.

`expected_status` is a test expectation in the dataset, never stored as a result: no evaluation history is made up.
The sessions are left open, so follow-up and transfer questions can be tried by hand. Running it again skips students
that already exist.
"""
import argparse
import json
import re
import sys
from pathlib import Path

from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.core.database import get_session_factory
from app.integrations.llm import get_llm_client

DEFAULT_DIR = Path(__file__).resolve().parent.parent / "seed_data" / "mock_dataset_02"
PASSWORD = "Demo12345!"  # development only
YEARS = {0: "Prep", 1: "1st year", 2: "2nd year", 3: "3rd year", 4: "4th year"}


def _tokens(text: str) -> set[str]:
    return {w for w in re.findall(r"[a-z0-9]+", text.casefold()) if len(w) > 2}


def _best_concept(concepts: dict[str, int], *phrases: str) -> tuple[str, int] | None:
    """The extracted concept that shares the most words with the scenario's target concept (then its topic)."""
    for phrase in phrases:
        wanted = _tokens(phrase)
        scored = [(len(wanted & _tokens(name)), name) for name in concepts]
        scored = [s for s in scored if s[0] > 0]
        if scored:
            best = max(scored, key=lambda s: (s[0], -len(s[1])))
            return best[1], concepts[best[1]]
    return None


def run_dataset(client: TestClient, directory: Path = DEFAULT_DIR, llm=None, password: str = PASSWORD, say=print) -> dict:
    data = json.loads((directory / "demo_data.json").read_text(encoding="utf-8"))
    courses = {c["id"]: c for c in data["courses"]}
    report = {"users": 0, "skipped_users": 0, "courses": 0, "materials": 0, "scenarios": []}

    model_available = llm is not None or bool(get_settings().anthropic_api_key)
    previous = client.app.dependency_overrides.get(get_llm_client)
    if llm is not None:
        client.app.dependency_overrides[get_llm_client] = lambda: llm
    try:
        enrolled: dict[str, list[dict]] = {}  # dataset course id -> students (with their own course record)
        for user in data["users"]:
            response = client.post("/api/auth/register", json={"full_name": user["name"], "email": user["email"], "password": password})
            if response.status_code != 201:
                say(f"skip {user['email']}: already exists" if response.status_code == 409 else f"skip {user['email']}: {response.text}")
                report["skipped_users"] += 1
                continue
            headers = {"Authorization": f"Bearer {response.json()['access_token']}"}
            report["users"] += 1
            client.put(
                "/api/me/profile", headers=headers,
                json={
                    "university": user["university"], "department": user["department"],
                    "year": YEARS.get(user["year"], ""), "semester": user["semester"], "past_courses": [], "share_with_community": True,
                },
            ).raise_for_status()
            for course_id in user["course_ids"]:
                spec = courses[course_id]
                created = client.post("/api/courses", headers=headers, json={"title": spec["title"], "description": spec["description"]})
                created.raise_for_status()
                db_course = created.json()["id"]
                report["courses"] += 1
                for material in spec["materials"]:
                    path = directory / material["path"]
                    upload = client.post(
                        f"/api/courses/{db_course}/materials", headers=headers,
                        files={"file": (path.name, path.read_bytes(), "application/pdf")}, data={"title": material["title"]},
                    )
                    upload.raise_for_status()
                    report["materials"] += 1
                enrolled.setdefault(course_id, []).append({"user": user, "headers": headers, "course": db_course})
        say(f"students: {report['users']} new, {report['skipped_users']} skipped; courses: {report['courses']}; PDFs uploaded: {report['materials']}")

        if not enrolled:
            return report
        if not model_available:
            say("No ANTHROPIC_API_KEY: concepts and TeachBack scenarios were skipped. Set the key and run again with new students, "
                "or use the app: open a course and press 'Find concepts', then paste the explanations from demo_data.json.")
            return report

        concepts_of: dict[tuple[str, int], dict[str, int]] = {}
        for course_id, students in enrolled.items():
            for s in students:
                analyzed = client.post(f"/api/courses/{s['course']}/analyze", headers=s["headers"])
                analyzed.raise_for_status()
                concepts_of[(s["user"]["email"], s["course"])] = {
                    c["name"]: c["id"] for c in client.get(f"/api/courses/{s['course']}/concepts", headers=s["headers"]).json()
                }

        by_course: dict[str, list[dict]] = {}
        for scenario in data["teachback_scenarios"]:
            by_course.setdefault(scenario["course_id"], []).append(scenario)
        for course_id, scenarios in by_course.items():
            students = enrolled.get(course_id)
            if not students:
                continue
            for index, scenario in enumerate(scenarios):
                student = students[index % len(students)]  # spread the scenarios over the students of that course
                concepts = concepts_of[(student["user"]["email"], student["course"])]
                row = {"student": student["user"]["email"], "course": courses[course_id]["title"], "topic": scenario["topic"],
                       "target_concept": scenario["target_concept"], "expected": scenario["expected_status"], "actual": None, "matched": None}
                match = _best_concept(concepts, scenario["target_concept"], scenario["topic"])
                if match is None:
                    row["actual"] = "no matching concept"
                else:
                    name, concept_id = match
                    row["matched"] = name
                    session = client.post("/api/teachback/sessions", headers=student["headers"], json={"course_id": student["course"], "concept_id": concept_id})
                    session.raise_for_status()
                    evaluation = client.post(
                        f"/api/teachback/sessions/{session.json()['id']}/explanation", headers=student["headers"],
                        json={"text": scenario["student_explanation"]},
                    )
                    evaluation.raise_for_status()
                    results = {r["concept_id"]: r["status"] for r in evaluation.json()["concept_results"]}
                    row["actual"] = results.get(concept_id, "not assessed")
                report["scenarios"].append(row)
        for row in report["scenarios"]:
            say(f"  {row['course']} / {row['topic']}: expected {row['expected']}, AI said {row['actual']} (concept: {row['matched']}, student: {row['student']})")
        return report
    finally:
        if llm is not None:
            if previous is None:
                client.app.dependency_overrides.pop(get_llm_client, None)
            else:
                client.app.dependency_overrides[get_llm_client] = previous


def main() -> int:
    parser = argparse.ArgumentParser(description="Import the team's mock dataset.")
    parser.add_argument("--dir", type=Path, default=DEFAULT_DIR, help="folder with demo_data.json and materials/")
    args = parser.parse_args()
    from app.main import create_app

    get_session_factory()  # fail early if the database is not configured
    with TestClient(create_app()) as client:
        run_dataset(client, args.dir)
    return 0


if __name__ == "__main__":
    sys.exit(main())
