from fastapi import Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.modules.auth.dependencies import get_current_user
from app.modules.auth.model import User
from app.modules.course.model import Course
from app.modules.course.repository import CourseRepository
from app.modules.course.service import CourseService
from app.modules.student_knowledge.repository import StudentKnowledgeRepository
from app.modules.student_knowledge.service import StudentKnowledgeService


def get_student_knowledge_service(db: Session = Depends(get_db)) -> StudentKnowledgeService:
    return StudentKnowledgeService(db, StudentKnowledgeRepository(db))


def get_course_service(
    db: Session = Depends(get_db),
    knowledge: StudentKnowledgeService = Depends(get_student_knowledge_service),
) -> CourseService:
    return CourseService(db, CourseRepository(db), knowledge)


def get_owned_course(
    course_id: int,
    user: User = Depends(get_current_user),
    service: CourseService = Depends(get_course_service),
) -> Course:
    """Path dependency: the course must exist and belong to the current user (404 otherwise)."""
    return service.require_owned(course_id, user)
