from fastapi import Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.modules.course.dependencies import get_student_knowledge_service
from app.modules.knowledge_graph.repository import ConceptRepository
from app.modules.progress.service import ProgressService
from app.modules.student_knowledge.service import StudentKnowledgeService
from app.modules.teachback.dependencies import get_teachback_service
from app.modules.teachback.service import TeachbackService


def get_progress_service(
    db: Session = Depends(get_db),
    knowledge: StudentKnowledgeService = Depends(get_student_knowledge_service),
    teachback: TeachbackService = Depends(get_teachback_service),
) -> ProgressService:
    return ProgressService(ConceptRepository(db), knowledge, teachback)
