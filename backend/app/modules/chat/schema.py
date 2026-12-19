from pydantic import BaseModel, Field


class AskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)


class SourceOut(BaseModel):
    index: int
    material_id: int
    material_title: str
    location: str | None
    excerpt: str


class AskResponse(BaseModel):
    answerable: bool
    answer: str
    sources: list[SourceOut]
    related_concept_ids: list[int]
    suggested_concept_id: int | None
