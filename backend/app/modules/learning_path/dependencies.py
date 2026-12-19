from fastapi import Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.modules.knowledge_graph.repository import ConceptRepository
from app.modules.learning_path.service import LearningPathService
from app.modules.student_knowledge.repository import StudentKnowledgeRepository
from app.modules.teachback.dependencies import get_teachback_service
from app.modules.teachback.service import TeachbackService


def get_learning_path_service(
    db: Session = Depends(get_db), teachback: TeachbackService = Depends(get_teachback_service)
) -> LearningPathService:
    return LearningPathService(ConceptRepository(db), StudentKnowledgeRepository(db), teachback)
