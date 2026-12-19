from pydantic import BaseModel, Field

from app.core.schemas import UTCDateTime


class MaterialTextCreate(BaseModel):
    title: str = Field(min_length=1, max_length=255)
    text: str = Field(min_length=1)


class MaterialOut(BaseModel):
    id: int
    course_id: int
    title: str
    has_file: bool
    char_count: int
    page_count: int | None
    created_at: UTCDateTime


class MaterialDetailOut(MaterialOut):
    raw_text: str | None = None
