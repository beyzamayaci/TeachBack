from fastapi import Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.integrations.llm import LLMClient, get_llm_client
from app.modules.course.dependencies import get_student_knowledge_service
from app.modules.course.repository import CourseRepository
from app.modules.knowledge_graph.repository import ConceptRepository
from app.modules.material.dependencies import get_retrieval_service
from app.modules.material.retrieval import RetrievalService
from app.modules.student_knowledge.service import StudentKnowledgeService
from app.modules.teachback.repository import TeachbackRepository
from app.modules.teachback.service import TeachbackService


def get_teachback_service(
    db: Session = Depends(get_db),
    retrieval: RetrievalService = Depends(get_retrieval_service),
    knowledge: StudentKnowledgeService = Depends(get_student_knowledge_service),
    llm: LLMClient = Depends(get_llm_client),
) -> TeachbackService:
    return TeachbackService(
        db, TeachbackRepository(db), ConceptRepository(db), CourseRepository(db), retrieval, knowledge, llm
    )
