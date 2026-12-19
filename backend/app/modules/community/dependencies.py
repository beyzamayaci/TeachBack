from fastapi import Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.modules.community.repository import ProfileRepository
from app.modules.community.service import CommunityService
from app.modules.course.repository import CourseRepository
from app.modules.knowledge_graph.repository import ConceptRepository
from app.modules.teachback.dependencies import get_teachback_service
from app.modules.teachback.service import TeachbackService


def get_community_service(
    db: Session = Depends(get_db), teachback: TeachbackService = Depends(get_teachback_service)
) -> CommunityService:
    return CommunityService(ProfileRepository(db), CourseRepository(db), ConceptRepository(db), teachback)
