from pydantic import BaseModel

from app.modules.auth.schema import UserOut
from app.modules.course.schema import CourseOut
from app.modules.learning_path.schema import FocusItem
from app.modules.teachback.schema import LoopStepOut, SessionListItem


class PendingFollowUpCard(BaseModel):
    session_id: int
    concept_id: int
    concept_name: str
    course_id: int
    course_title: str


class DayActivity(BaseModel):
    date: str  # YYYY-MM-DD (UTC)
    active: bool


class DashboardOut(BaseModel):
    user: UserOut
    pending_follow_up: PendingFollowUpCard | None
    todays_loop: list[LoopStepOut]
    focus_next: list[FocusItem]
    recent_sessions: list[SessionListItem]
    courses: list[CourseOut]
    streak_days: int
    week_activity: list[DayActivity]
