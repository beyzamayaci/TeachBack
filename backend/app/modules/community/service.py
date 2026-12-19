"""Community knowledge: what students of the same school and department find hard, and which courses they share.

Privacy rules, all enforced here:
- only students who chose to share are counted, and only students who share can see the group;
- nothing is shown for a group, term or course with fewer than `community_min_students` students;
- the output holds counts only: no names, ids, emails, or anything a student wrote.
"""
import re
import unicodedata
from collections import Counter, defaultdict
from dataclasses import dataclass

from app.core.config import get_settings
from app.modules.auth.model import User
from app.modules.community.model import UserProfile
from app.modules.community.repository import ProfileRepository
from app.modules.community.schema import (
    CommonCourse,
    CommunityOut,
    CourseExample,
    ProfileIn,
    ProfileOut,
    StrugglingTerm,
)
from app.modules.course.repository import CourseRepository
from app.modules.knowledge_graph.repository import ConceptRepository
from app.modules.teachback.service import TeachbackService

STRUGGLE_RATIO = 0.5  # a term is "hard" when at least half of the assessed students have not got it yet
MAX_TERMS = 12
MAX_COURSES = 8
MAX_EXAMPLES = 4
STATE_BY_STATUS = {"correct": "learned", "partially_correct": "learning", "incorrect": "not_learned", "uncertain": "not_sure"}
_TR_FOLD = str.maketrans({"ı": "i", "İ": "i", "ş": "s", "Ş": "s", "ğ": "g", "Ğ": "g", "ü": "u", "Ü": "u", "ö": "o", "Ö": "o", "ç": "c", "Ç": "c"})


def normalize(text: str) -> str:
    """Grouping key: 'Yaşar  University' and 'yasar university' are the same school."""
    folded = unicodedata.normalize("NFKD", text.translate(_TR_FOLD))
    folded = "".join(ch for ch in folded if not unicodedata.combining(ch))
    return re.sub(r"[^a-z0-9]+", " ", folded.casefold()).strip()


@dataclass
class _Row:
    user_id: int
    course_key: str
    course_title: str
    term_key: str
    term_name: str
    state: str | None  # None: the concept exists in the student's course but was never assessed


class CommunityService:
    def __init__(
        self,
        profiles: ProfileRepository,
        courses: CourseRepository,
        concepts: ConceptRepository,
        teachback: TeachbackService,
    ) -> None:
        self.profiles = profiles
        self.courses = courses
        self.concepts = concepts
        self.teachback = teachback

    # ---- own profile ----------------------------------------------------------------------------
    def get_profile(self, user: User) -> ProfileOut:
        profile = self.profiles.get(user.id)
        if profile is None:
            return ProfileOut()
        return ProfileOut(
            university=profile.university,
            department=profile.department,
            year=profile.year,
            semester=profile.semester,
            past_courses=profile.past_courses or [],
            share_with_community=profile.share_with_community,
            updated_at=profile.updated_at,
        )

    def save_profile(self, user: User, data: ProfileIn) -> ProfileOut:
        profile = self.profiles.get(user.id) or UserProfile(user_id=user.id)
        profile.university = data.university.strip()
        profile.department = data.department.strip()
        profile.university_key = normalize(data.university)
        profile.department_key = normalize(data.department)
        profile.year = data.year.strip()
        profile.semester = data.semester.strip()
        seen: set[str] = set()
        courses = []
        for course in data.past_courses:
            key = normalize(course.name)
            if key and key not in seen:
                seen.add(key)
                courses.append({"name": course.name, "result": course.result})
        profile.past_courses = courses
        profile.share_with_community = data.share_with_community
        self.profiles.save(profile)
        self.profiles.db.commit()
        self.profiles.db.refresh(profile)
        return self.get_profile(user)

    # ---- the community view ---------------------------------------------------------------------
    def get_community(self, user: User) -> CommunityOut:
        minimum = get_settings().community_min_students
        me = self.profiles.get(user.id)
        if me is None or not me.university_key or not me.department_key:
            return CommunityOut(status="no_profile", min_students=minimum)
        base = {"university": me.university, "department": me.department, "min_students": minimum}
        if not me.share_with_community:
            return CommunityOut(status="not_sharing", **base)
        group = self.profiles.sharing_group(me.university_key, me.department_key)
        if len(group) < minimum:
            return CommunityOut(status="too_few", **base)

        rows = self._collect_rows([p.user_id for p in group])
        return CommunityOut(
            status="ok",
            students=len(group),
            struggling_terms=self._struggling_terms(rows, me.user_id, minimum),
            common_courses=self._common_courses(group, rows, me, minimum),
            **base,
        )

    def _collect_rows(self, user_ids: list[int]) -> list[_Row]:
        """The latest known state of every term, per student and course."""
        rows: list[_Row] = []
        for user_id in user_ids:
            latest = {}  # concept_id -> latest assessment status
            for assessment in sorted(self.teachback.assessments(user_id), key=lambda a: (a.assessed_at, a.session_id)):
                latest[assessment.concept_id] = assessment.status
            for course in self.courses.list_by_user(user_id):
                course_key = normalize(course.title)
                if not course_key:
                    continue
                for concept in self.concepts.list_by_course(course.id):
                    term_key = normalize(concept.name)
                    if not term_key:
                        continue
                    status = latest.get(concept.id)
                    rows.append(
                        _Row(
                            user_id, course_key, course.title.strip(), term_key, concept.name.strip(),
                            STATE_BY_STATUS.get(status, "not_sure") if status else None,
                        )
                    )
        return rows

    def _struggling_terms(self, rows: list[_Row], my_id: int, minimum: int) -> list[StrugglingTerm]:
        by_term: dict[tuple[str, str], list[_Row]] = defaultdict(list)
        for row in rows:
            if row.state is not None:
                by_term[(row.course_key, row.term_key)].append(row)
        found: list[StrugglingTerm] = []
        for items in by_term.values():
            students = {r.user_id for r in items}
            if len(students) < minimum:
                continue
            # one vote per student (a student with the same course twice counts once, with the worse state)
            per_student: dict[int, str] = {}
            for r in items:
                old = per_student.get(r.user_id)
                if old is None or _worse(r.state, old):
                    per_student[r.user_id] = r.state  # type: ignore[assignment]
            struggling = sum(1 for s in per_student.values() if s in ("learning", "not_learned"))
            if struggling / len(per_student) < STRUGGLE_RATIO:
                continue
            found.append(
                StrugglingTerm(
                    term=_most_common(r.term_name for r in items),
                    course=_most_common(r.course_title for r in items),
                    students_assessed=len(per_student),
                    struggling=struggling,
                    not_learned=sum(1 for s in per_student.values() if s == "not_learned"),
                    struggling_pct=round(100 * struggling / len(per_student)),
                    your_state=per_student.get(my_id),
                )
            )
        found.sort(key=lambda t: (-t.struggling_pct, -t.struggling, t.term.casefold()))
        return found[:MAX_TERMS]

    def _common_courses(self, group: list[UserProfile], rows: list[_Row], me: UserProfile, minimum: int) -> list[CommonCourse]:
        names: dict[str, Counter] = defaultdict(Counter)  # course key -> spellings
        students: dict[str, set[int]] = defaultdict(set)
        for profile in group:
            for course in profile.past_courses or []:
                key = normalize(course["name"])
                if key:
                    students[key].add(profile.user_id)
                    names[key][course["name"].strip()] += 1
        for row in rows:  # courses a student works on in TeachBack count as taken too
            students[row.course_key].add(row.user_id)
            names[row.course_key][row.course_title] += 1
        my_keys = {normalize(c["name"]) for c in (me.past_courses or [])} | {r.course_key for r in rows if r.user_id == me.user_id}

        out: list[CommonCourse] = []
        for key, who in students.items():
            if len(who) < minimum:
                continue
            out.append(
                CommonCourse(
                    name=names[key].most_common(1)[0][0],
                    students=len(who),
                    examples=self._examples(rows, key, minimum),
                    you_have_it=key in my_keys,
                )
            )
        out.sort(key=lambda c: (-c.students, c.name.casefold()))
        return out[:MAX_COURSES]

    def _examples(self, rows: list[_Row], course_key: str, minimum: int) -> list[CourseExample]:
        """Typical terms of this course. A difficulty figure is only given when enough students were assessed on the term."""
        in_course = [r for r in rows if r.course_key == course_key]
        by_term: dict[str, list[_Row]] = defaultdict(list)
        for row in in_course:
            by_term[row.term_key].append(row)
        ranked = sorted(by_term.values(), key=lambda items: (-len({r.user_id for r in items}), items[0].term_name.casefold()))
        examples: list[CourseExample] = []
        for items in ranked:
            if len({r.user_id for r in items}) < minimum:
                break
            assessed: dict[int, str] = {}
            for r in items:
                if r.state is not None:
                    assessed[r.user_id] = r.state
            pct = None
            if len(assessed) >= minimum:
                pct = round(100 * sum(1 for s in assessed.values() if s in ("learning", "not_learned")) / len(assessed))
            examples.append(CourseExample(term=_most_common(r.term_name for r in items), struggling_pct=pct))
            if len(examples) == MAX_EXAMPLES:
                break
        return examples


_ORDER = {"learned": 0, "not_sure": 1, "learning": 2, "not_learned": 3}


def _worse(a: str | None, b: str) -> bool:
    return _ORDER.get(a or "", -1) > _ORDER.get(b, -1)


def _most_common(values) -> str:
    return Counter(values).most_common(1)[0][0]
