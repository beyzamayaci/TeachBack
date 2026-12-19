from fastapi import APIRouter, Depends

from app.modules.auth.dependencies import get_current_user
from app.modules.auth.model import User
from app.modules.course.dependencies import get_owned_course
from app.modules.course.model import Course
from app.modules.progress.dependencies import get_progress_service
from app.modules.progress.schema import AnalysisOut, ConceptHistoryOut, ProgressOut
from app.modules.progress.service import ProgressService

router = APIRouter(prefix="/api/courses/{course_id}", tags=["progress"])


@router.get("/progress", response_model=ProgressOut)
def get_progress(
    course: Course = Depends(get_owned_course),
    user: User = Depends(get_current_user),
    service: ProgressService = Depends(get_progress_service),
):
    return service.get_progress(course, user)


@router.get("/analysis", response_model=AnalysisOut)
def get_analysis(
    course: Course = Depends(get_owned_course),
    user: User = Depends(get_current_user),
    service: ProgressService = Depends(get_progress_service),
):
    return service.get_analysis(course, user)


@router.get("/concepts/{concept_id}/history", response_model=ConceptHistoryOut)
def get_concept_history(
    concept_id: int,
    course: Course = Depends(get_owned_course),
    user: User = Depends(get_current_user),
    service: ProgressService = Depends(get_progress_service),
):
    return service.get_history(course, user, concept_id)
