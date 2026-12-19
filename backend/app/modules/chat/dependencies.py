from fastapi import Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.integrations.llm import LLMClient, get_llm_client
from app.modules.chat.service import AssistantService
from app.modules.knowledge_graph.repository import ConceptRepository
from app.modules.material.dependencies import get_retrieval_service
from app.modules.material.retrieval import RetrievalService


def get_assistant_service(
    db: Session = Depends(get_db),
    retrieval: RetrievalService = Depends(get_retrieval_service),
    llm: LLMClient = Depends(get_llm_client),
) -> AssistantService:
    return AssistantService(retrieval, ConceptRepository(db), llm)
