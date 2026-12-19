"""Concept extraction: material text -> concepts and relations (LLM), saved in one transaction."""
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, NotFoundError
from app.integrations.llm.base import LLMClient
from app.integrations.llm.schemas import RELATION_TYPES
from app.modules.course.model import Course
from app.modules.knowledge_graph.graph_utils import PREREQUISITE, build_prerequisite_graph, would_create_cycle
from app.modules.knowledge_graph.model import Concept, ConceptEdge
from app.modules.knowledge_graph.repository import ConceptRepository
from app.modules.knowledge_graph.schema import AnalyzeResponse
from app.modules.material.model import Material
from app.modules.material.repository import MaterialRepository
from app.modules.material.retrieval import split_into_chunks


def build_windows(materials: list[Material], window_chars: int) -> list[str]:
    """Cuts the material text into windows small enough for one LLM call, keeping page/slide labels."""
    windows: list[str] = []
    current = ""
    for material in materials:
        for chunk in split_into_chunks(material.id, material.title, material.raw_text):
            label = f"[{chunk.material_title} - {chunk.location}]" if chunk.location else f"[{chunk.material_title}]"
            piece = f"{label}\n{chunk.text}"
            if current and len(current) + len(piece) + 2 > window_chars:
                windows.append(current)
                current = ""
            current = f"{current}\n\n{piece}" if current else piece
    if current:
        windows.append(current)
    return windows


class ConceptExtractionService:
    def __init__(
        self,
        db: Session,
        concepts: ConceptRepository,
        materials: MaterialRepository,
        llm: LLMClient,
        window_chars: int,
        max_windows: int,
    ) -> None:
        self.db = db
        self.concepts = concepts
        self.materials = materials
        self.llm = llm
        self.window_chars = window_chars
        self.max_windows = max_windows

    def analyze(self, course: Course, material_ids: list[int] | None) -> AnalyzeResponse:
        materials = self.materials.list_by_course(course.id, material_ids)
        if material_ids is not None and len({m.id for m in materials}) != len(set(material_ids)):
            raise NotFoundError("Material not found.")
        if not materials:
            raise ConflictError("The course has no materials to analyse.")

        windows = build_windows(materials, self.window_chars)
        truncated = len(windows) > self.max_windows
        windows = windows[: self.max_windows]

        # 1) All LLM calls first: if one fails nothing is saved.
        found: dict[str, dict] = {}  # lowercase name -> {name, description, difficulty}
        relations: list[tuple[str, str, str]] = []
        for window in windows:
            result = self.llm.extract_concepts(window)
            for concept in result.concepts:
                key = concept.name.strip().lower()
                if key and key not in found:
                    found[key] = {
                        "name": concept.name.strip(),
                        "description": concept.description.strip(),
                        "difficulty": concept.difficulty,
                    }
            for relation in result.relations:
                relations.append((relation.source.strip().lower(), relation.target.strip().lower(), relation.relation_type))

        # 2) One transaction for all writes.
        existing = {c.name.strip().lower(): c for c in self.concepts.list_by_course(course.id)}
        by_key: dict[str, Concept] = dict(existing)
        created = 0
        for key, data in found.items():
            if key in existing:
                continue
            concept = self.concepts.add(
                Concept(
                    course_id=course.id,
                    name=data["name"][:150],
                    description=data["description"] or None,
                    difficulty=data["difficulty"],
                )
            )
            by_key[key] = concept
            created += 1

        graph = build_prerequisite_graph(
            ((e.source_concept_id, e.target_concept_id, e.relation_type) for e in self.concepts.list_edges(course.id)),
            (c.id for c in by_key.values()),
        )
        edges_created = 0
        for source_key, target_key, relation_type in relations:
            source, target = by_key.get(source_key), by_key.get(target_key)
            if source is None or target is None or source.id == target.id or relation_type not in RELATION_TYPES:
                continue
            if self.concepts.edge_exists(source.id, target.id):
                continue
            if relation_type == PREREQUISITE:
                if would_create_cycle(graph, source.id, target.id):
                    continue
                graph.add_edge(source.id, target.id)
            self.concepts.add_edge(
                ConceptEdge(
                    course_id=course.id,
                    source_concept_id=source.id,
                    target_concept_id=target.id,
                    relation_type=relation_type,
                )
            )
            edges_created += 1

        self.db.commit()
        return AnalyzeResponse(
            concepts_created=created,
            concepts_existing=len([k for k in found if k in existing]),
            edges_created=edges_created,
            truncated=truncated,
        )
