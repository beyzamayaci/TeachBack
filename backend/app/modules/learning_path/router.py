from fastapi import APIRouter, Depends, Query

from app.modules.auth.dependencies import get_current_user
from app.modules.auth.model import User
from app.modules.course.dependencies import get_owned_course
from app.modules.course.model import Course
from app.modules.learning_path.dependencies import get_learning_path_service
from app.modules.learning_path.schema import PathItem
from app.modules.learning_path.service import LearningPathService

router = APIRouter(prefix="/api/courses/{course_id}", tags=["learning path"])


@router.get("/learning-path", response_model=list[PathItem])
def get_learning_path(
    limit: int = Query(default=10, ge=1, le=200),
    course: Course = Depends(get_owned_course),
    user: User = Depends(get_current_user),
    service: LearningPathService = Depends(get_learning_path_service),
):
    return service.build(course, user.id, limit)
