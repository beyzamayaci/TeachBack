import io

from pptx import Presentation
from pypdf import PdfWriter

from tests.conftest import add_lecture, create_course, make_pdf_bytes


def upload(api, course_id, filename, data, title=None, content_type="application/octet-stream"):
    form = {"title": title} if title else None
    return api.post(f"/api/courses/{course_id}/materials", files={"file": (filename, data, content_type)}, data=form)


def test_text_material_crud(alex):
    course = create_course(alex)
    material = add_lecture(alex, course["id"])
    assert material["has_file"] is False
    assert material["page_count"] == 4  # four [[slide N]] markers
    assert material["char_count"] > 100

    listed = alex.get(f"/api/courses/{course['id']}/materials").json()
    assert [m["id"] for m in listed] == [material["id"]]

    no_text = alex.get(f"/api/courses/{course['id']}/materials/{material['id']}").json()
    assert no_text["raw_text"] is None
    with_text = alex.get(f"/api/courses/{course['id']}/materials/{material['id']}?include_text=true").json()
    assert "Mutual exclusion" in with_text["raw_text"]

    assert alex.delete(f"/api/courses/{course['id']}/materials/{material['id']}").status_code == 204
    assert alex.get(f"/api/courses/{course['id']}/materials/{material['id']}").status_code == 404


def test_upload_txt_keeps_text_and_stores_file(alex, client):
    course = create_course(alex)
    response = upload(alex, course["id"], "notes.txt", "Semaphores count resources.\nMutexes lock.".encode(), title="Week 3")
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["title"] == "Week 3" and body["has_file"] is True and body["page_count"] is None
    stored = list(client.app.state.storage.base_dir.iterdir())
    assert len(stored) == 1 and stored[0].suffix == ".txt"
    # title defaults to the file name
    again = upload(alex, course["id"], "notes2.txt", b"Some more notes about paging.").json()
    assert again["title"] == "notes2.txt"


def test_upload_pdf_extracts_text_with_page_markers(alex):
    course = create_course(alex)
    response = upload(alex, course["id"], "Lecture.pdf", make_pdf_bytes("Deadlock needs four conditions"))
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["page_count"] == 1
    text = alex.get(f"/api/courses/{course['id']}/materials/{body['id']}?include_text=true").json()["raw_text"]
    assert text.startswith("[[page 1]]") and "Deadlock needs four conditions" in text


def test_scanned_pdf_is_rejected_and_nothing_is_saved(alex, client):
    course = create_course(alex)
    writer = PdfWriter()
    writer.add_blank_page(width=200, height=200)  # a page without selectable text, like a scan
    buffer = io.BytesIO()
    writer.write(buffer)
    response = upload(alex, course["id"], "scan.pdf", buffer.getvalue())
    assert response.status_code == 422
    assert "scan" in response.json()["error"]["message"].lower()
    assert alex.get(f"/api/courses/{course['id']}/materials").json() == []
    assert not client.app.state.storage.base_dir.exists() or not list(client.app.state.storage.base_dir.iterdir())


def test_upload_pptx_has_slide_markers(alex):
    presentation = Presentation()
    for title in ("Intro to deadlocks", "Banker's algorithm"):
        slide = presentation.slides.add_slide(presentation.slide_layouts[1])
        slide.shapes.title.text = title
        slide.placeholders[1].text = f"Details about {title}"
    buffer = io.BytesIO()
    presentation.save(buffer)
    course = create_course(alex)
    response = upload(alex, course["id"], "Week 8.pptx", buffer.getvalue())
    assert response.status_code == 201, response.text
    assert response.json()["page_count"] == 2
    text = alex.get(f"/api/courses/{course['id']}/materials/{response.json()['id']}?include_text=true").json()["raw_text"]
    assert "[[slide 2]]" in text and "Banker's algorithm" in text


def test_bad_uploads(alex):
    course = create_course(alex)
    assert upload(alex, course["id"], "virus.exe", b"MZ....").status_code == 422
    assert upload(alex, course["id"], "empty.txt", b"").status_code == 422
    assert upload(alex, course["id"], "corrupt.pdf", b"this is not a pdf").status_code == 422
    assert upload(alex, course["id"], "corrupt.pptx", b"this is not a pptx").status_code == 422
    assert alex.post(f"/api/courses/{course['id']}/materials/text", json={"title": "x", "text": "   "}).status_code == 422


def test_oversized_upload_is_413(alex, client):
    from app.core.config import get_settings
    from app.modules.material.dependencies import get_material_service
    from app.modules.material.extractor import TextExtractor
    from app.modules.material.repository import MaterialRepository
    from app.modules.material.service import MaterialService
    from app.core.database import get_db
    from fastapi import Depends
    from app.integrations.file_storage import get_file_storage

    def small_limit_service(db=Depends(get_db), storage=Depends(get_file_storage)):
        return MaterialService(db, MaterialRepository(db), storage, TextExtractor(), max_upload_bytes=10)

    client.app.dependency_overrides[get_material_service] = small_limit_service
    course = create_course(alex)
    # the router reads max_upload_bytes + 1 from settings; the service enforces its own limit
    response = upload(alex, course["id"], "big.txt", b"x" * 50)
    assert response.status_code == 413
    assert response.json()["error"]["code"] == "file_too_large"


def test_material_of_another_course_is_404(alex):
    first = create_course(alex, "A")
    second = create_course(alex, "B")
    material = add_lecture(alex, first["id"])
    assert alex.get(f"/api/courses/{second['id']}/materials/{material['id']}").status_code == 404
    assert alex.delete(f"/api/courses/{second['id']}/materials/{material['id']}").status_code == 404
