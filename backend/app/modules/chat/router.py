from fastapi import APIRouter, Depends

from app.modules.chat.dependencies import get_assistant_service
from app.modules.chat.schema import AskRequest, AskResponse
from app.modules.chat.service import AssistantService
from app.modules.course.dependencies import get_owned_course
from app.modules.course.model import Course

router = APIRouter(prefix="/api/courses/{course_id}/assistant", tags=["assistant"])


@router.post("/ask", response_model=AskResponse)
def ask(
    data: AskRequest,
    course: Course = Depends(get_owned_course),
    service: AssistantService = Depends(get_assistant_service),
):
    return service.ask(course, data.question)
