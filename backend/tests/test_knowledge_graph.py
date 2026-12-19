from app.integrations.llm.schemas import ConceptExtractionResult, ExtractedConcept, ExtractedRelation
from app.core.exceptions import AIInvalidOutputError, AITimeoutError
from tests.conftest import add_lecture, concepts_by_name, create_course


def test_analyze_creates_concepts_and_valid_edges_only(alex, fake_llm):
    course = create_course(alex)
    add_lecture(alex, course["id"])
    response = alex.post(f"/api/courses/{course['id']}/analyze")
    assert response.status_code == 200, response.text
    assert response.json() == {"concepts_created": 5, "concepts_existing": 0, "edges_created": 4, "truncated": False}

    graph = alex.get(f"/api/courses/{course['id']}/graph").json()
    assert len(graph["nodes"]) == 5 and len(graph["edges"]) == 4
    ids = concepts_by_name(alex, course["id"])
    pairs = {(e["source_concept_id"], e["target_concept_id"], e["relation_type"]) for e in graph["edges"]}
    assert (ids["Mutual exclusion"], ids["Deadlock"], "prerequisite") in pairs
    assert (ids["Hold and wait"], ids["Deadlock"], "part_of") in pairs
    # dropped by the service: self loop, cycle, unknown concept, invented relation type
    assert (ids["Deadlock"], ids["Mutual exclusion"], "prerequisite") not in pairs
    assert all(n["status"] == "not_started" and n["mastery_score"] == 0 for n in graph["nodes"])


def test_analyze_twice_does_not_duplicate(alex, fake_llm):
    course = create_course(alex)
    add_lecture(alex, course["id"])
    alex.post(f"/api/courses/{course['id']}/analyze")
    second = alex.post(f"/api/courses/{course['id']}/analyze").json()
    assert second == {"concepts_created": 0, "concepts_existing": 5, "edges_created": 0, "truncated": False}
    assert len(alex.get(f"/api/courses/{course['id']}/concepts").json()) == 5


def test_analyze_needs_materials_and_valid_material_ids(alex, fake_llm):
    course = create_course(alex)
    assert alex.post(f"/api/courses/{course['id']}/analyze").status_code == 409
    material = add_lecture(alex, course["id"])
    assert alex.post(f"/api/courses/{course['id']}/analyze", json={"material_ids": [material["id"] + 99]}).status_code == 404
    assert alex.post(f"/api/courses/{course['id']}/analyze", json={"material_ids": [material["id"]]}).status_code == 200
    assert fake_llm.called("extract_concepts") == 1


def test_analyze_ai_failure_saves_nothing(alex, fake_llm):
    course = create_course(alex)
    add_lecture(alex, course["id"])
    fake_llm.error = AIInvalidOutputError("bad json")
    response = alex.post(f"/api/courses/{course['id']}/analyze")
    assert response.status_code == 502 and response.json()["error"]["code"] == "ai_invalid_output"
    fake_llm.error = AITimeoutError("slow")
    assert alex.post(f"/api/courses/{course['id']}/analyze").status_code == 504
    assert alex.get(f"/api/courses/{course['id']}/concepts").json() == []


def test_analyze_reads_long_courses_in_windows_and_reports_truncation(alex, fake_llm, monkeypatch):
    from app.core.config import get_settings

    monkeypatch.setattr(get_settings(), "extraction_window_chars", 300)
    monkeypatch.setattr(get_settings(), "extraction_max_windows", 2)
    course = create_course(alex)
    text = "\n".join(f"[[page {i}]]\n" + ("Scheduling policies are many. " * 8) for i in range(1, 12))
    add_lecture(alex, course["id"], text=text, title="Book")
    fake_llm.extraction = ConceptExtractionResult(concepts=[ExtractedConcept(name="Scheduling")], relations=[])
    response = alex.post(f"/api/courses/{course['id']}/analyze").json()
    assert fake_llm.called("extract_concepts") == 2
    assert response["truncated"] is True and response["concepts_created"] == 1


def test_manual_concept_crud(alex):
    course = create_course(alex)
    cid = course["id"]
    created = alex.post(f"/api/courses/{cid}/concepts", json={"name": "Paging", "difficulty": 3})
    assert created.status_code == 201
    concept = created.json()
    assert concept["state"] == {"status": "not_started", "mastery_score": 0.0, "last_assessed_at": None}

    assert alex.post(f"/api/courses/{cid}/concepts", json={"name": "paging"}).status_code == 409  # same name, any case
    assert alex.post(f"/api/courses/{cid}/concepts", json={"name": "X", "difficulty": 6}).status_code == 422

    patched = alex.patch(f"/api/courses/{cid}/concepts/{concept['id']}", json={"description": "Memory pages", "difficulty": 4})
    assert patched.json()["description"] == "Memory pages" and patched.json()["difficulty"] == 4
    other = alex.post(f"/api/courses/{cid}/concepts", json={"name": "Segmentation"}).json()
    assert alex.patch(f"/api/courses/{cid}/concepts/{other['id']}", json={"name": "Paging"}).status_code == 409

    assert alex.delete(f"/api/courses/{cid}/concepts/{concept['id']}").status_code == 204
    assert alex.get(f"/api/courses/{cid}/concepts/{concept['id']}").status_code == 404


def test_concept_detail_lists_links_in_both_directions(alex, course_with_concepts):
    course, ids = course_with_concepts
    detail = alex.get(f"/api/courses/{course['id']}/concepts/{ids['Deadlock']}").json()
    assert {l["name"] for l in detail["prerequisites"]} == {"Hold and wait", "Circular wait", "No preemption", "Mutual exclusion"}
    assert detail["dependents"] == []
    mutual = alex.get(f"/api/courses/{course['id']}/concepts/{ids['Mutual exclusion']}").json()
    assert [l["name"] for l in mutual["dependents"]] == ["Deadlock"] and mutual["prerequisites"] == []


def test_edge_rules(alex):
    course = create_course(alex)
    cid = course["id"]
    a, b, c = (alex.post(f"/api/courses/{cid}/concepts", json={"name": n}).json()["id"] for n in "ABC")
    ok = alex.post(f"/api/courses/{cid}/edges", json={"source_concept_id": a, "target_concept_id": b})
    assert ok.status_code == 201 and ok.json()["relation_type"] == "prerequisite"
    assert alex.post(f"/api/courses/{cid}/edges", json={"source_concept_id": b, "target_concept_id": c}).status_code == 201

    assert alex.post(f"/api/courses/{cid}/edges", json={"source_concept_id": a, "target_concept_id": a}).status_code == 422
    assert alex.post(f"/api/courses/{cid}/edges", json={"source_concept_id": a, "target_concept_id": b}).status_code == 409
    cycle = alex.post(f"/api/courses/{cid}/edges", json={"source_concept_id": c, "target_concept_id": a})
    assert cycle.status_code == 422 and "cycle" in cycle.json()["error"]["message"]
    # a non-prerequisite relation does not need to be acyclic
    contrast = alex.post(f"/api/courses/{cid}/edges", json={"source_concept_id": c, "target_concept_id": a, "relation_type": "contrasts_with"})
    assert contrast.status_code == 201
    assert alex.post(f"/api/courses/{cid}/edges", json={"source_concept_id": a, "target_concept_id": c, "relation_type": "magic"}).status_code == 422
    assert alex.post(f"/api/courses/{cid}/edges", json={"source_concept_id": a, "target_concept_id": 9999}).status_code == 404

    assert alex.delete(f"/api/courses/{cid}/edges/{ok.json()['id']}").status_code == 204
    assert alex.delete(f"/api/courses/{cid}/edges/{ok.json()['id']}").status_code == 404


def test_edge_cannot_cross_courses(alex):
    first = create_course(alex, "One")
    second = create_course(alex, "Two")
    a = alex.post(f"/api/courses/{first['id']}/concepts", json={"name": "A"}).json()["id"]
    b = alex.post(f"/api/courses/{second['id']}/concepts", json={"name": "B"}).json()["id"]
    assert alex.post(f"/api/courses/{first['id']}/edges", json={"source_concept_id": a, "target_concept_id": b}).status_code == 404
    assert alex.get(f"/api/courses/{first['id']}/concepts/{b}").status_code == 404
