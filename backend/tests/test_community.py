from app.integrations.llm.schemas import EvaluationResult
from app.modules.community.service import normalize
from tests.conftest import add_lecture, concepts_by_name, create_course, register
from tests.fakes import result
from tests.test_dashboard_path_progress import start
from tests.test_teachback_flow import EXPLANATION, Q_CYCLE, Q_HOLD, explain

SCHOOL = {"university": "Yasar University", "department": "Software Engineering", "year": "3rd year", "semester": "Fall"}


def put_profile(api, **overrides):
    return api.client.put("/api/me/profile", json={**SCHOOL, **overrides}, headers=api.headers)


def get_community(api):
    return api.client.get("/api/community", headers=api.headers).json()


def student(client, fake_llm, n, hold="incorrect", cycle="correct", school=SCHOOL, **profile):
    """A registered student with the school profile who explained Deadlock in 'Operating Systems'."""
    api = register(client, f"s{n}@example.com", f"Student {n}")
    assert put_profile(api, **{**school, **profile}).status_code == 200
    course = create_course(api)
    add_lecture(api, course["id"])
    assert api.post(f"/api/courses/{course['id']}/analyze").status_code == 200
    ids = concepts_by_name(api, course["id"])
    fake_llm.evaluation = EvaluationResult(
        concept_results=[result(ids["Hold and wait"], hold, Q_HOLD), result(ids["Circular wait"], cycle, Q_CYCLE)]
    )
    explain(api, start(api, course, ids["Deadlock"])["id"])
    return api


def test_normalize_groups_spelling_variants():
    assert normalize("  Yaşar   University ") == normalize("yasar university") == "yasar university"
    assert normalize("Bilgisayar Mühendisliği") == normalize("BILGISAYAR MUHENDISLIGI")
    assert normalize("!!!") == ""


def test_profile_round_trip_and_dedupes_courses(alex):
    assert alex.get("/api/me/profile").json()["university"] == ""
    body = put_profile(
        alex, past_courses=[{"name": "Data Structures", "result": "passed"}, {"name": "data  structures", "result": "failed"}]
    ).json()
    assert body["university"] == "Yasar University" and body["share_with_community"] is True
    assert body["past_courses"] == [{"name": "Data Structures", "result": "passed"}]
    assert alex.get("/api/me/profile").json()["department"] == "Software Engineering"
    assert put_profile(alex, past_courses=[{"name": "", "result": "passed"}]).status_code == 422


def test_without_a_school_there_is_no_community(alex):
    assert get_community(alex)["status"] == "no_profile"
    put_profile(alex, university="Yasar University", department="  ")
    assert get_community(alex)["status"] == "no_profile"


def test_group_below_the_minimum_shows_nothing(client, fake_llm):
    a = student(client, fake_llm, 1)
    student(client, fake_llm, 2)
    body = get_community(a)
    assert body["status"] == "too_few" and body["students"] is None
    assert body["struggling_terms"] == [] and body["common_courses"] == []


def test_community_shows_struggling_terms_and_common_courses(client, fake_llm):
    apis = [
        student(client, fake_llm, 1, hold="incorrect", past_courses=[{"name": "Data Structures", "result": "passed"}]),
        student(client, fake_llm, 2, hold="partially_correct", past_courses=[{"name": "data structures", "result": "failed"}]),
        student(client, fake_llm, 3, hold="incorrect", past_courses=[{"name": "Data Structures", "result": "passed"}]),
        student(client, fake_llm, 4, hold="correct"),
    ]
    body = get_community(apis[0])
    assert body["status"] == "ok" and body["students"] == 4
    terms = {t["term"]: t for t in body["struggling_terms"]}
    assert set(terms) == {"Hold and wait"}  # Circular wait was right for everyone: not listed
    hold = terms["Hold and wait"]
    assert (hold["students_assessed"], hold["struggling"], hold["not_learned"], hold["struggling_pct"]) == (4, 3, 2, 75)
    assert hold["course"] == "Operating Systems" and hold["your_state"] == "not_learned"
    assert get_community(apis[3])["struggling_terms"][0]["your_state"] == "learned"

    courses = {c["name"]: c for c in body["common_courses"]}
    assert courses["Data Structures"]["students"] == 3 and courses["Data Structures"]["you_have_it"] is True
    assert courses["Data Structures"]["examples"] == []  # nobody works on it in TeachBack yet: no invented examples
    os_course = courses["Operating Systems"]
    assert os_course["students"] == 4 and os_course["you_have_it"] is True
    example = {e["term"]: e["struggling_pct"] for e in os_course["examples"]}
    assert example["Hold and wait"] == 75 and example["Circular wait"] == 0


def test_a_term_needs_enough_assessed_students(client, fake_llm):
    apis = [student(client, fake_llm, n, hold="incorrect") for n in (1, 2)]
    apis.append(register(client, "s3@example.com", "Student 3"))
    put_profile(apis[2])  # third member of the group, but never assessed anything
    body = get_community(apis[0])
    assert body["status"] == "ok" and body["struggling_terms"] == []  # only 2 assessed: below the minimum


def test_only_the_same_school_and_department_count(client, fake_llm):
    other = {"university": "Ege University", "department": "Software Engineering"}
    outsider = [student(client, fake_llm, n, school=other) for n in (10, 11, 12)]
    mine = [student(client, fake_llm, n) for n in (1, 2)]
    assert get_community(mine[0])["status"] == "too_few"  # the three outsiders do not count
    assert get_community(outsider[0])["students"] == 3
    # spelling variants of the same school do join the group
    student(client, fake_llm, 3, school={"university": "yaşar  university", "department": "SOFTWARE ENGINEERING"})
    assert get_community(mine[0])["students"] == 3


def test_opting_out_hides_you_and_the_group(client, fake_llm):
    apis = [student(client, fake_llm, n) for n in (1, 2, 3)]
    assert get_community(apis[0])["students"] == 3
    assert put_profile(apis[0], share_with_community=False).json()["share_with_community"] is False
    assert get_community(apis[0])["status"] == "not_sharing"  # no data in, no data out
    assert get_community(apis[1])["status"] == "too_few"  # and she no longer counts for the others


def test_output_holds_counts_only(client, fake_llm):
    apis = [student(client, fake_llm, n) for n in (1, 2, 3)]
    text = str(get_community(apis[0]))
    for secret in ("Student 1", "s1@example.com", "tests@", EXPLANATION[:30], "user_id"):
        assert secret not in text


def test_community_requires_login(client):
    assert client.get("/api/community").status_code == 401
    assert client.put("/api/me/profile", json={}).status_code == 401


# ------------------------------------------------------------------------------------ demo data
def test_seed_creates_demo_data_that_the_app_can_show(client, engine):
    from sqlalchemy.orm import sessionmaker

    from app import seed

    factory = sessionmaker(bind=engine, expire_on_commit=False)
    assert "Created 6 demo students" in seed.run_seed(client, factory)
    assert "already exists" in seed.run_seed(client, factory)  # running twice changes nothing

    login = client.post("/api/auth/login", json={"email": "demo@teachback.dev", "password": seed.PASSWORD})
    assert login.status_code == 200
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
    community = client.get("/api/community", headers=headers).json()
    assert community["status"] == "ok" and community["students"] == 6
    hard = {t["term"] for t in community["struggling_terms"]}
    assert {"Hold and wait", "Banker's algorithm"} <= hard and "Circular wait" not in hard
    assert {c["name"] for c in community["common_courses"]} >= {"Data Structures", "Operating Systems"}

    course = client.get("/api/courses", headers=headers).json()[0]
    analysis = client.get(f"/api/courses/{course['id']}/analysis", headers=headers).json()
    assert analysis["active_days"] == 5 and analysis["days"][-1]["assessments"] >= 1  # activity spread over several days
    assert client.get("/api/dashboard", headers=headers).json()["streak_days"] == 2

    with factory() as db:
        assert seed.reset(db) == 6
    assert client.post("/api/auth/login", json={"email": "demo@teachback.dev", "password": seed.PASSWORD}).status_code == 401


# ------------------------------------------------------------------------------------ team mock dataset
def test_dataset_import_uses_real_uploads_and_never_invents_results(client, fake_llm):
    from app import seed_dataset

    lines: list[str] = []
    fake_llm.evaluation = lambda concept, criteria, explanation: EvaluationResult(
        concept_results=[result(c.concept_id, "uncertain", None, confidence="low") for c in criteria]
    )
    report = seed_dataset.run_dataset(client, llm=fake_llm, say=lines.append)
    assert report["users"] == 5 and report["courses"] == 10 and report["materials"] == 20
    assert len(report["scenarios"]) >= 1 and all(r["expected"] for r in report["scenarios"])

    login = client.post("/api/auth/login", json={"email": "deniz@example.com", "password": seed_dataset.PASSWORD})
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
    assert client.get("/api/me/profile", headers=headers).json()["department"] == "Computer Engineering"
    courses = client.get("/api/courses", headers=headers).json()
    assert {c["title"] for c in courses} == {"Operating Systems", "Human Computer Interaction", "Introduction to Statistics"}
    materials = client.get(f"/api/courses/{courses[0]['id']}/materials", headers=headers).json()
    assert len(materials) == 2 and all(m["has_file"] and m["char_count"] > 100 for m in materials)  # the PDFs were really parsed

    again = seed_dataset.run_dataset(client, llm=fake_llm, say=lines.append)  # nothing is overwritten
    assert again["users"] == 0 and again["skipped_users"] == 5


def test_dataset_import_without_a_model_only_adds_users_courses_and_pdfs(client, monkeypatch):
    from app import seed_dataset
    from app.core.config import get_settings

    monkeypatch.setattr(get_settings(), "anthropic_api_key", "")
    lines: list[str] = []
    report = seed_dataset.run_dataset(client, say=lines.append)
    assert report["users"] == 5 and report["scenarios"] == [] and any("No ANTHROPIC_API_KEY" in l for l in lines)
