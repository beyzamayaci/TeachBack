import io
import os

# Settings used by the whole test run (set before the app is imported).
os.environ.setdefault("JWT_SECRET", "test-secret-test-secret-test-secret")
os.environ.setdefault("APP_ENV", "test")

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import app.models  # noqa: F401
from app.core.database import Base, get_db
from app.integrations.file_storage import LocalFileStorage, get_file_storage
from app.integrations.llm import get_llm_client
from app.main import create_app
from tests.fakes import FakeLLMClient


@pytest.fixture()
def engine():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)

    @event.listens_for(engine, "connect")
    def _enable_foreign_keys(dbapi_connection, _):
        dbapi_connection.execute("PRAGMA foreign_keys=ON")  # so ON DELETE CASCADE works like in MySQL

    Base.metadata.create_all(engine)
    yield engine
    engine.dispose()


@pytest.fixture()
def db_session(engine):
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    session = factory()
    yield session
    session.close()


@pytest.fixture()
def fake_llm() -> FakeLLMClient:
    return FakeLLMClient()


@pytest.fixture()
def client(engine, fake_llm, tmp_path):
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    def _get_db():
        db = factory()
        try:
            yield db
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    app = create_app()
    app.dependency_overrides[get_db] = _get_db
    app.dependency_overrides[get_llm_client] = lambda: fake_llm
    storage = LocalFileStorage(str(tmp_path / "uploads"))
    app.dependency_overrides[get_file_storage] = lambda: storage
    app.state.storage = storage
    with TestClient(app) as test_client:
        test_client.app = app
        yield test_client


# ---------------------------------------------------------------------------- helpers
class Api:
    """Small helper that wraps authenticated calls for tests."""

    def __init__(self, client: TestClient, token: str, user: dict) -> None:
        self.client = client
        self.headers = {"Authorization": f"Bearer {token}"}
        self.user = user

    def get(self, url, **kw):
        return self.client.get(url, headers=self.headers, **kw)

    def post(self, url, **kw):
        return self.client.post(url, headers=self.headers, **kw)

    def patch(self, url, **kw):
        return self.client.patch(url, headers=self.headers, **kw)

    def delete(self, url, **kw):
        return self.client.delete(url, headers=self.headers, **kw)


def register(client: TestClient, email: str = "alex@example.com", name: str = "Alex Demir") -> Api:
    response = client.post(
        "/api/auth/register", json={"full_name": name, "email": email, "password": "correct-horse-battery"}
    )
    assert response.status_code == 201, response.text
    body = response.json()
    return Api(client, body["access_token"], body["user"])


@pytest.fixture()
def alex(client) -> Api:
    return register(client)


@pytest.fixture()
def maria(client) -> Api:
    return register(client, "maria@example.com", "Maria Kaya")


LECTURE_TEXT = (
    "[[slide 4]]\nDeadlock: a set of processes each waiting for a resource held by another process in the set.\n\n"
    "[[slide 6]]\nMutual exclusion: a resource can be used by only one process at a time.\n"
    "Hold and wait: a process holds one resource while waiting for another.\n\n"
    "[[slide 7]]\nNo preemption: a held resource cannot be forcibly taken away.\n"
    "Circular wait: processes form a cycle, each waiting on the next.\n\n"
    "[[slide 15]]\nThe Banker's algorithm checks whether a request leaves the system in a safe state.\n"
)


def create_course(api: Api, title: str = "Operating Systems") -> dict:
    response = api.post("/api/courses", json={"title": title, "description": "CENG 301"})
    assert response.status_code == 201, response.text
    return response.json()


def add_lecture(api: Api, course_id: int, text: str = LECTURE_TEXT, title: str = "Lecture 7 - Deadlocks") -> dict:
    response = api.post(f"/api/courses/{course_id}/materials/text", json={"title": title, "text": text})
    assert response.status_code == 201, response.text
    return response.json()


def concepts_by_name(api: Api, course_id: int) -> dict[str, int]:
    response = api.get(f"/api/courses/{course_id}/concepts")
    assert response.status_code == 200, response.text
    return {c["name"]: c["id"] for c in response.json()}


@pytest.fixture()
def course_with_concepts(alex, fake_llm):
    """A course with a lecture and the analysed concept graph."""
    course = create_course(alex)
    add_lecture(alex, course["id"])
    response = alex.post(f"/api/courses/{course['id']}/analyze")
    assert response.status_code == 200, response.text
    return course, concepts_by_name(alex, course["id"])


def make_pdf_bytes(text: str) -> bytes:
    """A tiny valid one-page PDF that contains selectable text."""
    stream = f"BT /F1 18 Tf 72 720 Td ({text}) Tj ET".encode()
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R "
        b"/Resources << /Font << /F1 5 0 R >> >> >>",
        b"<< /Length " + str(len(stream)).encode() + b" >>\nstream\n" + stream + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    out = io.BytesIO()
    out.write(b"%PDF-1.4\n")
    offsets = []
    for number, body in enumerate(objects, start=1):
        offsets.append(out.tell())
        out.write(f"{number} 0 obj\n".encode() + body + b"\nendobj\n")
    xref = out.tell()
    out.write(f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode())
    for offset in offsets:
        out.write(f"{offset:010d} 00000 n \n".encode())
    out.write(f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode())
    return out.getvalue()
