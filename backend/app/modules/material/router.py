from fastapi import APIRouter, Depends, File, Form, Query, Response, UploadFile, status

from app.core.config import get_settings
from app.modules.course.dependencies import get_owned_course
from app.modules.course.model import Course
from app.modules.material.dependencies import get_material_service
from app.modules.material.schema import MaterialDetailOut, MaterialOut, MaterialTextCreate
from app.modules.material.service import MaterialService

router = APIRouter(prefix="/api/courses/{course_id}/materials", tags=["materials"])


@router.get("", response_model=list[MaterialOut])
def list_materials(course: Course = Depends(get_owned_course), service: MaterialService = Depends(get_material_service)):
    return service.list_materials(course)


@router.post("", response_model=MaterialOut, status_code=status.HTTP_201_CREATED)
def upload_material(
    file: UploadFile = File(...),
    title: str | None = Form(default=None),
    course: Course = Depends(get_owned_course),
    service: MaterialService = Depends(get_material_service),
):
    # Read one byte more than the limit so an oversized file is detected without reading all of it.
    data = file.file.read(get_settings().max_upload_bytes + 1)
    return service.upload(course, file.filename or "upload", data, title)


@router.post("/text", response_model=MaterialOut, status_code=status.HTTP_201_CREATED)
def add_text_material(
    data: MaterialTextCreate,
    course: Course = Depends(get_owned_course),
    service: MaterialService = Depends(get_material_service),
):
    return service.add_text(course, data.title, data.text)


@router.get("/{material_id}", response_model=MaterialDetailOut)
def get_material(
    material_id: int,
    include_text: bool = Query(default=False),
    course: Course = Depends(get_owned_course),
    service: MaterialService = Depends(get_material_service),
):
    return service.get_material(course, material_id, include_text)


@router.delete("/{material_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_material(
    material_id: int, course: Course = Depends(get_owned_course), service: MaterialService = Depends(get_material_service)
):
    service.delete_material(course, material_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
