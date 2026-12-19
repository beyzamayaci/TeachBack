from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modules.course.model import Course
from app.modules.knowledge_graph.model import Concept
from app.modules.material.model import Material


class CourseRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list_by_user(self, user_id: int) -> list[Course]:
        return list(self.db.scalars(select(Course).where(Course.user_id == user_id).order_by(Course.created_at.desc(), Course.id.desc())))

    def get_owned(self, course_id: int, user_id: int) -> Course | None:
        return self.db.scalar(select(Course).where(Course.id == course_id, Course.user_id == user_id))

    def add(self, course: Course) -> Course:
        self.db.add(course)
        self.db.flush()
        return course

    def delete(self, course: Course) -> None:
        self.db.delete(course)
        self.db.flush()

    def count_materials(self, course_id: int) -> int:
        return self.db.scalar(select(func.count()).select_from(Material).where(Material.course_id == course_id)) or 0

    def concept_ids(self, course_id: int) -> list[int]:
        return list(self.db.scalars(select(Concept.id).where(Concept.course_id == course_id)))
