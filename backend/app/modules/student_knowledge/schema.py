from typing import Literal

from pydantic import BaseModel

from app.core.schemas import UTCDateTime

ConceptStateStatus = Literal["not_started", "needs_review", "misconception", "mastered"]


class ConceptStateOut(BaseModel):
    status: ConceptStateStatus = "not_started"
    mastery_score: float = 0.0
    last_assessed_at: UTCDateTime | None = None


class StatusCounts(BaseModel):
    mastered: int = 0
    needs_review: int = 0
    misconception: int = 0
    not_started: int = 0
