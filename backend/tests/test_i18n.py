from app.core.i18n import detect_lang, set_lang, t
from app.integrations.llm.schemas import GroundedAnswerResult
from tests.test_teachback_flow import EXPLANATION, scripted_evaluation



def get_tr(api, url):
    return api.client.get(url, headers={**api.headers, "Accept-Language": "tr"})


def test_detect_language_and_translate():
    assert detect_lang("Deadlock nedir ve nasıl önlenir?") == "tr"
    assert detect_lang("What is a deadlock?") == "en"
    assert detect_lang("What is a deadlock?", "tr") == "tr"  # falls back to the request language
    set_lang("tr")
    assert t("Needs {names} first.", names="A") == "Önce A gerekli."
    set_lang("de")  # unsupported -> English
    assert t("Needs {names} first.", names="A") == "Needs A first."


def test_server_texts_follow_accept_language(alex, course_with_concepts, fake_llm):
    course, ids = course_with_concepts
    fake_llm.evaluation = scripted_evaluation(ids)
    en = alex.post("/api/teachback/sessions", json={"course_id": course["id"], "concept_id": ids["Deadlock"]}).json()
    assert en["prompt"] == "Explain Deadlock like you're telling a friend."
    alex.post(f"/api/teachback/sessions/{en['id']}/explanation", json={"text": EXPLANATION})

    session = get_tr(alex, f"/api/teachback/sessions/{en['id']}").json()
    assert session["prompt"] == "Deadlock kavramını bir arkadaşına anlatır gibi anlat."
    feedback = get_tr(alex, f"/api/teachback/sessions/{en['id']}/feedback").json()
    assert "kavramı doğru anlattın" in feedback["summary_feedback"] and "Bu bir hata değil" in feedback["summary_feedback"]
    assert feedback["next_moves"][0]["label"] == "Takip sorusunu yanıtla"
    path = get_tr(alex, f"/api/courses/{course['id']}/learning-path").json()
    assert any("Bunu henüz anlatmadın" in p["reason"] or "yapı taşı" in p["reason"] for p in path)
    # English is still the default
    assert "You explained" in alex.get(f"/api/teachback/sessions/{en['id']}/feedback").json()["summary_feedback"]


def test_assistant_not_covered_text_follows_the_question_language(alex, course_with_concepts, fake_llm):
    course, _ = course_with_concepts
    fake_llm.answer = GroundedAnswerResult(answerable=False, answer="n/a", used_source_refs=[])
    tr = alex.post(f"/api/courses/{course['id']}/assistant/ask", json={"question": "Kuantum fiziğinde dolanıklık nedir?"}).json()
    assert tr["answerable"] is False and "materyallerinde yer almıyor" in tr["answer"]
    en = alex.post(f"/api/courses/{course['id']}/assistant/ask", json={"question": "Who painted the Mona Lisa?"}).json()
    assert en["answerable"] is False and "not covered in your materials" in en["answer"]
