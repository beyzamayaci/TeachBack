from typing import Literal

from pydantic import BaseModel, Field, field_validator

from app.core.schemas import UTCDateTime


class PastCourseIn(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    result: Literal["passed", "failed"] = "passed"

    @field_validator("name")
    @classmethod
    def _strip(cls, value: str) -> str:
        return value.strip()


class ProfileIn(BaseModel):
    university: str = Field(default="", max_length=150)
    department: str = Field(default="", max_length=150)
    year: str = Field(default="", max_length=30)
    semester: str = Field(default="", max_length=30)
    past_courses: list[PastCourseIn] = Field(default_factory=list, max_length=60)
    share_with_community: bool = True


class ProfileOut(BaseModel):
    university: str = ""
    department: str = ""
    year: str = ""
    semester: str = ""
    past_courses: list[PastCourseIn] = Field(default_factory=list)
    share_with_community: bool = True
    updated_at: UTCDateTime | None = None


class StrugglingTerm(BaseModel):
    term: str
    course: str
    students_assessed: int
    struggling: int  # students whose latest result on this term is incorrect or partly correct
    not_learned: int  # of those, students with a clearly incorrect result
    struggling_pct: int
    your_state: str | None = None  # learned | learning | not_learned | not_sure, or null if you were not assessed


class CourseExample(BaseModel):
    term: str
    struggling_pct: int | None = None  # only when enough students were assessed on it


class CommonCourse(BaseModel):
    name: str
    students: int
    examples: list[CourseExample]
    you_have_it: bool = False


class CommunityOut(BaseModel):
    # no_profile: school or department missing | not_sharing: you opted out, so you do not see the group either
    # too_few: fewer students than the privacy minimum | ok
    status: Literal["no_profile", "not_sharing", "too_few", "ok"]
    university: str = ""
    department: str = ""
    min_students: int
    students: int | None = None  # only revealed once the group reaches the minimum
    struggling_terms: list[StrugglingTerm] = Field(default_factory=list)
    common_courses: list[CommonCourse] = Field(default_factory=list)
