from app.core.time import utcnow
from app.modules.course.model import Course
from app.modules.knowledge_graph.repository import ConceptRepository
from app.modules.learning_path.path_rules import compute_path
from app.modules.learning_path.schema import FocusItem, PathItem
from app.modules.student_knowledge.repository import StudentKnowledgeRepository
from app.modules.teachback.service import TeachbackService

_ACTIVITY_RANK = {"follow_up": 0, "review": 1, "teachback": 2, "re_check": 3}


class LearningPathService:
    def __init__(
        self, concepts: ConceptRepository, knowledge: StudentKnowledgeRepository, teachback: TeachbackService
    ) -> None:
        self.concepts = concepts
        self.knowledge = knowledge
        self.teachback = teachback

    def build(self, course: Course, user_id: int, limit: int | None = None) -> list[PathItem]:
        concepts = self.concepts.list_by_course(course.id)
        edges = [(e.source_concept_id, e.target_concept_id, e.relation_type) for e in self.concepts.list_edges(course.id)]
        states = self.knowledge.list_for_course(user_id, course.id)
        pending = {p.target_concept_id for _, p in self.teachback.pending_follow_ups(user_id, course.id)}
        items = compute_path(concepts, edges, states, pending, utcnow())
        return items[:limit] if limit else items

    def focus_next(self, courses: list[Course], user_id: int, limit: int = 3) -> list[FocusItem]:
        """The most useful next steps across all courses: open questions first, then reviews, then new topics."""
        candidates: list[tuple[int, int, int, FocusItem]] = []
        for course_order, course in enumerate(courses):
            for item in self.build(course, user_id):
                if item.activity is None or item.status not in ("up_next", "re_check_due"):
                    continue
                focus = FocusItem(**item.model_dump(), course_id=course.id, course_title=course.title)
                candidates.append((_ACTIVITY_RANK[item.activity], course_order, item.position, focus))
        candidates.sort(key=lambda c: c[:3])
        return [c[3] for c in candidates[:limit]]
