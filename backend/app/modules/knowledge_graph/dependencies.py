from fastapi import Depends
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.integrations.llm import LLMClient, get_llm_client
from app.modules.course.dependencies import get_student_knowledge_service
from app.modules.knowledge_graph.extraction_service import ConceptExtractionService
from app.modules.knowledge_graph.repository import ConceptRepository
from app.modules.knowledge_graph.service import KnowledgeGraphService
from app.modules.material.repository import MaterialRepository
from app.modules.student_knowledge.service import StudentKnowledgeService


def get_knowledge_graph_service(
    db: Session = Depends(get_db), knowledge: StudentKnowledgeService = Depends(get_student_knowledge_service)
) -> KnowledgeGraphService:
    return KnowledgeGraphService(db, ConceptRepository(db), knowledge)


def get_extraction_service(
    db: Session = Depends(get_db), llm: LLMClient = Depends(get_llm_client)
) -> ConceptExtractionService:
    settings = get_settings()
    return ConceptExtractionService(
        db,
        ConceptRepository(db),
        MaterialRepository(db),
        llm,
        settings.extraction_window_chars,
        settings.extraction_max_windows,
    )
