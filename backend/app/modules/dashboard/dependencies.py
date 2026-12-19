from fastapi import Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.modules.course.dependencies import get_course_service
from app.modules.course.repository import CourseRepository
from app.modules.course.service import CourseService
from app.modules.dashboard.service import DashboardService
from app.modules.knowledge_graph.repository import ConceptRepository
from app.modules.learning_path.dependencies import get_learning_path_service
from app.modules.learning_path.service import LearningPathService
from app.modules.teachback.dependencies import get_teachback_service
from app.modules.teachback.service import TeachbackService


def get_dashboard_service(
    db: Session = Depends(get_db),
    courses: CourseService = Depends(get_course_service),
    teachback: TeachbackService = Depends(get_teachback_service),
    learning_path: LearningPathService = Depends(get_learning_path_service),
) -> DashboardService:
    return DashboardService(courses, CourseRepository(db), ConceptRepository(db), teachback, learning_path)
