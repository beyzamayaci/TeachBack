from fastapi import APIRouter, Depends, Response, status

from app.modules.auth.dependencies import get_current_user
from app.modules.auth.model import User
from app.modules.course.dependencies import get_course_service, get_owned_course
from app.modules.course.model import Course
from app.modules.course.schema import CourseCreate, CourseOut, CourseUpdate
from app.modules.course.service import CourseService

router = APIRouter(prefix="/api/courses", tags=["courses"])


@router.get("", response_model=list[CourseOut])
def list_courses(user: User = Depends(get_current_user), service: CourseService = Depends(get_course_service)):
    return service.list_courses(user)


@router.post("", response_model=CourseOut, status_code=status.HTTP_201_CREATED)
def create_course(
    data: CourseCreate, user: User = Depends(get_current_user), service: CourseService = Depends(get_course_service)
):
    return service.create_course(user, data)


@router.get("/{course_id}", response_model=CourseOut)
def get_course(
    course: Course = Depends(get_owned_course),
    user: User = Depends(get_current_user),
    service: CourseService = Depends(get_course_service),
):
    return service.get_course(course, user)


@router.patch("/{course_id}", response_model=CourseOut)
def update_course(
    data: CourseUpdate,
    course: Course = Depends(get_owned_course),
    user: User = Depends(get_current_user),
    service: CourseService = Depends(get_course_service),
):
    return service.update_course(course, user, data)


@router.delete("/{course_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_course(course: Course = Depends(get_owned_course), service: CourseService = Depends(get_course_service)):
    service.delete_course(course)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
