from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.modules.auth.model import User
from app.modules.course.model import Course
from app.modules.course.repository import CourseRepository
from app.modules.course.schema import CourseCreate, CourseOut, CourseUpdate
from app.modules.student_knowledge.service import StudentKnowledgeService


class CourseService:
    def __init__(self, db: Session, courses: CourseRepository, knowledge: StudentKnowledgeService) -> None:
        self.db = db
        self.courses = courses
        self.knowledge = knowledge

    def list_courses(self, user: User) -> list[CourseOut]:
        return [self._to_out(course, user.id) for course in self.courses.list_by_user(user.id)]

    def get_course(self, course: Course, user: User) -> CourseOut:
        return self._to_out(course, user.id)

    def create_course(self, user: User, data: CourseCreate) -> CourseOut:
        course = self.courses.add(Course(user_id=user.id, title=data.title, description=data.description))
        self.db.commit()
        return self._to_out(course, user.id)

    def update_course(self, course: Course, user: User, data: CourseUpdate) -> CourseOut:
        if "title" in data.model_fields_set and data.title is not None:
            course.title = data.title
        if "description" in data.model_fields_set:
            course.description = data.description
        self.db.commit()
        return self._to_out(course, user.id)

    def delete_course(self, course: Course) -> None:
        self.courses.delete(course)  # the database cascades to materials, concepts, edges, sessions, states
        self.db.commit()

    def require_owned(self, course_id: int, user: User) -> Course:
        course = self.courses.get_owned(course_id, user.id)
        if course is None:
            raise NotFoundError("Course not found.")
        return course

    def _to_out(self, course: Course, user_id: int) -> CourseOut:
        concept_ids = self.courses.concept_ids(course.id)
        return CourseOut(
            id=course.id,
            title=course.title,
            description=course.description,
            created_at=course.created_at,
            material_count=self.courses.count_materials(course.id),
            concept_count=len(concept_ids),
            status_counts=self.knowledge.status_counts(user_id, course.id, concept_ids),
        )
