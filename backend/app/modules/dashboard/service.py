from datetime import date, datetime, timedelta

from app.core.time import utcnow
from app.modules.auth.model import User
from app.modules.auth.schema import UserOut
from app.modules.course.repository import CourseRepository
from app.modules.course.service import CourseService
from app.modules.dashboard.schema import DashboardOut, DayActivity, PendingFollowUpCard
from app.modules.knowledge_graph.repository import ConceptRepository
from app.modules.learning_path.service import LearningPathService
from app.modules.teachback.service import TeachbackService

STREAK_LOOKBACK_DAYS = 365
RECENT_SESSIONS = 3


def compute_streak(active_days: set[date], today: date) -> int:
    """Consecutive active days ending today, or ending yesterday if the student has not worked yet today."""
    day = today if today in active_days else today - timedelta(days=1)
    streak = 0
    while day in active_days:
        streak += 1
        day -= timedelta(days=1)
    return streak


class DashboardService:
    def __init__(
        self,
        courses: CourseService,
        course_repository: CourseRepository,
        concepts: ConceptRepository,
        teachback: TeachbackService,
        learning_path: LearningPathService,
    ) -> None:
        self.courses = courses
        self.course_repository = course_repository
        self.concepts = concepts
        self.teachback = teachback
        self.learning_path = learning_path

    def build(self, user: User) -> DashboardOut:
        course_models = self.course_repository.list_by_user(user.id)
        today = utcnow().date()
        active_days = self.teachback.activity_dates(user.id, datetime.combine(today - timedelta(days=STREAK_LOOKBACK_DAYS), datetime.min.time()))
        recent, _ = self.teachback.list_sessions(user, None, None, RECENT_SESSIONS, 0)
        return DashboardOut(
            user=UserOut.model_validate(user),
            pending_follow_up=self._pending_follow_up(user, {c.id: c.title for c in course_models}),
            todays_loop=self.teachback.todays_loop(user.id),
            focus_next=self.learning_path.focus_next(course_models, user.id),
            recent_sessions=recent,
            courses=self.courses.list_courses(user),
            streak_days=compute_streak(active_days, today),
            week_activity=[
                DayActivity(date=(day).isoformat(), active=day in active_days)
                for day in (today - timedelta(days=offset) for offset in range(6, -1, -1))
            ],
        )

    def _pending_follow_up(self, user: User, course_titles: dict[int, str]) -> PendingFollowUpCard | None:
        pending = self.teachback.pending_follow_ups(user.id)  # newest session first
        if not pending:
            return None
        session, follow_up = pending[0]
        concept = self.concepts.get_many([follow_up.target_concept_id]).get(follow_up.target_concept_id)
        return PendingFollowUpCard(
            session_id=session.id,
            concept_id=follow_up.target_concept_id,
            concept_name=concept.name if concept else "",
            course_id=session.course_id,
            course_title=course_titles.get(session.course_id, ""),
        )
