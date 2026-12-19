from fastapi import APIRouter, Depends, Response, status

from app.modules.auth.dependencies import get_current_user
from app.modules.auth.model import User
from app.modules.course.dependencies import get_owned_course
from app.modules.course.model import Course
from app.modules.knowledge_graph.dependencies import get_extraction_service, get_knowledge_graph_service
from app.modules.knowledge_graph.extraction_service import ConceptExtractionService
from app.modules.knowledge_graph.schema import (
    AnalyzeRequest,
    AnalyzeResponse,
    ConceptCreate,
    ConceptDetailOut,
    ConceptOut,
    ConceptUpdate,
    EdgeCreate,
    GraphEdge,
    GraphOut,
)
from app.modules.knowledge_graph.service import KnowledgeGraphService

router = APIRouter(prefix="/api/courses/{course_id}", tags=["concept graph"])


@router.post("/analyze", response_model=AnalyzeResponse)
def analyze_course(
    body: AnalyzeRequest | None = None,
    course: Course = Depends(get_owned_course),
    service: ConceptExtractionService = Depends(get_extraction_service),
):
    return service.analyze(course, body.material_ids if body else None)


@router.get("/concepts", response_model=list[ConceptOut])
def list_concepts(
    course: Course = Depends(get_owned_course),
    user: User = Depends(get_current_user),
    service: KnowledgeGraphService = Depends(get_knowledge_graph_service),
):
    return service.list_concepts(course, user)


@router.post("/concepts", response_model=ConceptOut, status_code=status.HTTP_201_CREATED)
def create_concept(
    data: ConceptCreate,
    course: Course = Depends(get_owned_course),
    user: User = Depends(get_current_user),
    service: KnowledgeGraphService = Depends(get_knowledge_graph_service),
):
    return service.create_concept(course, user, data)


@router.get("/concepts/{concept_id}", response_model=ConceptDetailOut)
def get_concept(
    concept_id: int,
    course: Course = Depends(get_owned_course),
    user: User = Depends(get_current_user),
    service: KnowledgeGraphService = Depends(get_knowledge_graph_service),
):
    return service.get_concept(course, user, concept_id)


@router.patch("/concepts/{concept_id}", response_model=ConceptOut)
def update_concept(
    concept_id: int,
    data: ConceptUpdate,
    course: Course = Depends(get_owned_course),
    user: User = Depends(get_current_user),
    service: KnowledgeGraphService = Depends(get_knowledge_graph_service),
):
    return service.update_concept(course, user, concept_id, data)


@router.delete("/concepts/{concept_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_concept(
    concept_id: int,
    course: Course = Depends(get_owned_course),
    service: KnowledgeGraphService = Depends(get_knowledge_graph_service),
):
    service.delete_concept(course, concept_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/graph", response_model=GraphOut)
def get_graph(
    course: Course = Depends(get_owned_course),
    user: User = Depends(get_current_user),
    service: KnowledgeGraphService = Depends(get_knowledge_graph_service),
):
    return service.get_graph(course, user)


@router.post("/edges", response_model=GraphEdge, status_code=status.HTTP_201_CREATED)
def create_edge(
    data: EdgeCreate,
    course: Course = Depends(get_owned_course),
    service: KnowledgeGraphService = Depends(get_knowledge_graph_service),
):
    return service.add_edge(course, data)


@router.delete("/edges/{edge_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_edge(
    edge_id: int,
    course: Course = Depends(get_owned_course),
    service: KnowledgeGraphService = Depends(get_knowledge_graph_service),
):
    service.delete_edge(course, edge_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
