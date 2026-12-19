"""Imports every ORM model so Base.metadata is complete (used by Alembic and tests)."""
from app.modules.auth.model import User  # noqa: F401
from app.modules.course.model import Course  # noqa: F401
from app.modules.knowledge_graph.model import Concept, ConceptEdge  # noqa: F401
from app.modules.material.model import Material  # noqa: F401
from app.modules.student_knowledge.model import StudentConceptState  # noqa: F401
from app.modules.teachback.model import SessionMessage, TeachbackSession  # noqa: F401
from app.modules.community.model import UserProfile  # noqa: F401
