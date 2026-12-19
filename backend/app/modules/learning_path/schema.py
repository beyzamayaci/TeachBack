from typing import Literal

from pydantic import BaseModel

PathStatus = Literal["done", "up_next", "unlocks_later", "later", "re_check_due"]
PathActivity = Literal["teachback", "review", "follow_up", "re_check"]


class PathItem(BaseModel):
    position: int
    concept_id: int
    name: str
    status: PathStatus
    activity: PathActivity | None
    reason: str
    blocked_by: list[int]


class FocusItem(PathItem):
    course_id: int
    course_title: str
