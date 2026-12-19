from tests.conftest import add_lecture, create_course


def test_course_crud(alex):
    created = create_course(alex)
    assert created["title"] == "Operating Systems"
    assert created["material_count"] == 0 and created["concept_count"] == 0
    assert created["status_counts"] == {"mastered": 0, "needs_review": 0, "misconception": 0, "not_started": 0}

    listed = alex.get("/api/courses").json()
    assert [c["id"] for c in listed] == [created["id"]]

    updated = alex.patch(f"/api/courses/{created['id']}", json={"title": "OS", "description": None})
    assert updated.status_code == 200
    assert updated.json()["title"] == "OS" and updated.json()["description"] is None

    # only the sent fields change
    only_desc = alex.patch(f"/api/courses/{created['id']}", json={"description": "new"}).json()
    assert only_desc["title"] == "OS" and only_desc["description"] == "new"

    assert alex.delete(f"/api/courses/{created['id']}").status_code == 204
    assert alex.get(f"/api/courses/{created['id']}").status_code == 404


def test_title_is_required_and_trimmed(alex):
    assert alex.post("/api/courses", json={"title": "   "}).status_code == 422
    assert alex.post("/api/courses", json={}).status_code == 422
    assert alex.post("/api/courses", json={"title": "  Databases "}).json()["title"] == "Databases"


def test_other_users_course_is_404_everywhere(alex, maria):
    course = create_course(alex)
    cid = course["id"]
    assert maria.get(f"/api/courses/{cid}").status_code == 404
    assert maria.patch(f"/api/courses/{cid}", json={"title": "x"}).status_code == 404
    assert maria.delete(f"/api/courses/{cid}").status_code == 404
    assert maria.get(f"/api/courses/{cid}/materials").status_code == 404
    assert maria.get(f"/api/courses/{cid}/concepts").status_code == 404
    assert maria.get(f"/api/courses/{cid}/graph").status_code == 404
    assert maria.get(f"/api/courses/{cid}/learning-path").status_code == 404
    assert maria.get(f"/api/courses/{cid}/progress").status_code == 404
    assert maria.post(f"/api/courses/{cid}/assistant/ask", json={"question": "hi"}).status_code == 404
    assert maria.get("/api/courses").json() == []
    assert alex.get(f"/api/courses/{cid}").status_code == 200  # untouched


def test_counts_and_cascade_delete(alex, course_with_concepts, db_session):
    course, concepts = course_with_concepts
    detail = alex.get(f"/api/courses/{course['id']}").json()
    assert detail["material_count"] == 1
    assert detail["concept_count"] == 5
    assert detail["status_counts"]["not_started"] == 5  # concepts without a state row count as not_started

    assert alex.delete(f"/api/courses/{course['id']}").status_code == 204
    from app.modules.knowledge_graph.model import Concept, ConceptEdge
    from app.modules.material.model import Material

    assert db_session.query(Material).count() == 0
    assert db_session.query(Concept).count() == 0
    assert db_session.query(ConceptEdge).count() == 0
