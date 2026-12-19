from typing import Literal

from pydantic import BaseModel, Field, field_validator

from app.modules.student_knowledge.schema import ConceptStateOut, ConceptStateStatus

RelationTypeLiteral = Literal["prerequisite", "part_of", "causes", "contrasts_with", "depends_on"]


class ConceptCreate(BaseModel):
    name: str = Field(min_length=1, max_length=150)
    description: str | None = None
    difficulty: int = Field(default=1, ge=1, le=5)

    @field_validator("name")
    @classmethod
    def _strip_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Name must not be empty.")
        return value


class ConceptUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=150)
    description: str | None = None
    difficulty: int | None = Field(default=None, ge=1, le=5)

    @field_validator("name")
    @classmethod
    def _strip_name(cls, value: str | None) -> str | None:
        if value is None:
            return value
        value = value.strip()
        if not value:
            raise ValueError("Name must not be empty.")
        return value


class ConceptOut(BaseModel):
    id: int
    course_id: int
    name: str
    description: str | None
    difficulty: int
    state: ConceptStateOut


class ConceptLink(BaseModel):
    edge_id: int
    concept_id: int
    name: str
    relation_type: str


class ConceptDetailOut(ConceptOut):
    prerequisites: list[ConceptLink]  # edges pointing INTO this concept (source concepts)
    dependents: list[ConceptLink]  # edges going OUT of this concept (target concepts)


class GraphNode(BaseModel):
    id: int
    name: str
    difficulty: int
    status: ConceptStateStatus
    mastery_score: float


class GraphEdge(BaseModel):
    id: int
    source_concept_id: int
    target_concept_id: int
    relation_type: str


class GraphOut(BaseModel):
    nodes: list[GraphNode]
    edges: list[GraphEdge]


class EdgeCreate(BaseModel):
    source_concept_id: int
    target_concept_id: int
    relation_type: RelationTypeLiteral = "prerequisite"


class AnalyzeRequest(BaseModel):
    material_ids: list[int] | None = None


class AnalyzeResponse(BaseModel):
    concepts_created: int
    concepts_existing: int
    edges_created: int
    truncated: bool = False  # True if the course had more text than one analysis run reads
