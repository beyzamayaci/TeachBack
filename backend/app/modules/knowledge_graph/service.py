from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, NotFoundError, UnprocessableError
from app.modules.auth.model import User
from app.modules.course.model import Course
from app.modules.knowledge_graph.graph_utils import PREREQUISITE, build_prerequisite_graph, would_create_cycle
from app.modules.knowledge_graph.model import Concept, ConceptEdge
from app.modules.knowledge_graph.repository import ConceptRepository
from app.modules.knowledge_graph.schema import (
    ConceptCreate,
    ConceptDetailOut,
    ConceptLink,
    ConceptOut,
    ConceptUpdate,
    EdgeCreate,
    GraphEdge,
    GraphNode,
    GraphOut,
)
from app.modules.student_knowledge.service import StudentKnowledgeService


class KnowledgeGraphService:
    def __init__(self, db: Session, concepts: ConceptRepository, knowledge: StudentKnowledgeService) -> None:
        self.db = db
        self.concepts = concepts
        self.knowledge = knowledge

    # ---- concepts ----
    def list_concepts(self, course: Course, user: User) -> list[ConceptOut]:
        concepts = self.concepts.list_by_course(course.id)
        states = self.knowledge.states_for_concepts(user.id, [c.id for c in concepts])
        return [self._to_out(c, states[c.id]) for c in concepts]

    def create_concept(self, course: Course, user: User, data: ConceptCreate) -> ConceptOut:
        if self.concepts.find_by_name(course.id, data.name):
            raise ConflictError("A concept with this name already exists in the course.")
        concept = self.concepts.add(
            Concept(course_id=course.id, name=data.name, description=data.description, difficulty=data.difficulty)
        )
        self.db.commit()
        return self._to_out(concept, self.knowledge.to_out(None))

    def get_concept(self, course: Course, user: User, concept_id: int) -> ConceptDetailOut:
        concept = self.require_concept(course, concept_id)
        edges = self.concepts.list_edges(course.id)
        related_ids = {e.source_concept_id for e in edges if e.target_concept_id == concept.id} | {
            e.target_concept_id for e in edges if e.source_concept_id == concept.id
        }
        names = {cid: c.name for cid, c in self.concepts.get_many(related_ids).items()}
        state = self.knowledge.states_for_concepts(user.id, [concept.id])[concept.id]
        prerequisites = [
            ConceptLink(edge_id=e.id, concept_id=e.source_concept_id, name=names[e.source_concept_id], relation_type=e.relation_type)
            for e in edges
            if e.target_concept_id == concept.id
        ]
        dependents = [
            ConceptLink(edge_id=e.id, concept_id=e.target_concept_id, name=names[e.target_concept_id], relation_type=e.relation_type)
            for e in edges
            if e.source_concept_id == concept.id
        ]
        return ConceptDetailOut(
            **self._to_out(concept, state).model_dump(), prerequisites=prerequisites, dependents=dependents
        )

    def update_concept(self, course: Course, user: User, concept_id: int, data: ConceptUpdate) -> ConceptOut:
        concept = self.require_concept(course, concept_id)
        fields = data.model_fields_set
        if "name" in fields and data.name is not None:
            other = self.concepts.find_by_name(course.id, data.name)
            if other is not None and other.id != concept.id:
                raise ConflictError("A concept with this name already exists in the course.")
            concept.name = data.name
        if "description" in fields:
            concept.description = data.description
        if "difficulty" in fields and data.difficulty is not None:
            concept.difficulty = data.difficulty
        self.db.commit()
        state = self.knowledge.states_for_concepts(user.id, [concept.id])[concept.id]
        return self._to_out(concept, state)

    def delete_concept(self, course: Course, concept_id: int) -> None:
        concept = self.require_concept(course, concept_id)
        self.concepts.delete(concept)  # edges, sessions and states cascade in the database
        self.db.commit()

    # ---- graph ----
    def get_graph(self, course: Course, user: User) -> GraphOut:
        concepts = self.concepts.list_by_course(course.id)
        states = self.knowledge.states_for_concepts(user.id, [c.id for c in concepts])
        nodes = [
            GraphNode(
                id=c.id,
                name=c.name,
                difficulty=c.difficulty,
                status=states[c.id].status,
                mastery_score=states[c.id].mastery_score,
            )
            for c in concepts
        ]
        edges = [
            GraphEdge(
                id=e.id,
                source_concept_id=e.source_concept_id,
                target_concept_id=e.target_concept_id,
                relation_type=e.relation_type,
            )
            for e in self.concepts.list_edges(course.id)
        ]
        return GraphOut(nodes=nodes, edges=edges)

    def add_edge(self, course: Course, data: EdgeCreate) -> GraphEdge:
        if data.source_concept_id == data.target_concept_id:
            raise UnprocessableError("A concept cannot be related to itself.")
        self.require_concept(course, data.source_concept_id)
        self.require_concept(course, data.target_concept_id)
        if self.concepts.edge_exists(data.source_concept_id, data.target_concept_id):
            raise ConflictError("These two concepts are already related.")
        if data.relation_type == PREREQUISITE:
            graph = build_prerequisite_graph(
                (e.source_concept_id, e.target_concept_id, e.relation_type) for e in self.concepts.list_edges(course.id)
            )
            if would_create_cycle(graph, data.source_concept_id, data.target_concept_id):
                raise UnprocessableError("This prerequisite would create a cycle.")
        try:
            edge = self.concepts.add_edge(
                ConceptEdge(
                    course_id=course.id,
                    source_concept_id=data.source_concept_id,
                    target_concept_id=data.target_concept_id,
                    relation_type=data.relation_type,
                )
            )
            self.db.commit()
        except IntegrityError as exc:
            self.db.rollback()
            raise ConflictError("These two concepts are already related.") from exc
        return GraphEdge(
            id=edge.id,
            source_concept_id=edge.source_concept_id,
            target_concept_id=edge.target_concept_id,
            relation_type=edge.relation_type,
        )

    def delete_edge(self, course: Course, edge_id: int) -> None:
        edge = self.concepts.get_edge(course.id, edge_id)
        if edge is None:
            raise NotFoundError("Relation not found.")
        self.concepts.delete_edge(edge)
        self.db.commit()

    # ---- helpers ----
    def require_concept(self, course: Course, concept_id: int) -> Concept:
        concept = self.concepts.get_in_course(course.id, concept_id)
        if concept is None:
            raise NotFoundError("Concept not found.")
        return concept

    @staticmethod
    def _to_out(concept: Concept, state) -> ConceptOut:
        return ConceptOut(
            id=concept.id,
            course_id=concept.course_id,
            name=concept.name,
            description=concept.description,
            difficulty=concept.difficulty,
            state=state,
        )
