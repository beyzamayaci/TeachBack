from pydantic import BaseModel, Field, field_validator

from app.core.schemas import UTCDateTime
from app.modules.student_knowledge.schema import StatusCounts


class CourseCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str | None = None

    @field_validator("title")
    @classmethod
    def _strip_title(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Title must not be empty.")
        return value


class CourseUpdate(BaseModel):
    """Only fields that are sent are changed; `description: null` clears the description."""

    title: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = None

    @field_validator("title")
    @classmethod
    def _strip_title(cls, value: str | None) -> str | None:
        if value is None:
            return value
        value = value.strip()
        if not value:
            raise ValueError("Title must not be empty.")
        return value


class CourseOut(BaseModel):
    id: int
    title: str
    description: str | None
    created_at: UTCDateTime
    material_count: int
    concept_count: int
    status_counts: StatusCounts
