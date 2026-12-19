"""The TeachBack learning loop: explain -> analyse -> follow-up -> apply -> review."""
import logging
from dataclasses import dataclass, field

from sqlalchemy.orm import Session

from app.core.i18n import t
from app.core.exceptions import AppError, ConflictError, NotFoundError, UnprocessableError
from app.core.time import utcnow
from app.integrations.llm.base import LLMClient
from app.integrations.llm.schemas import CriterionInput, SourceChunkInput
from app.modules.auth.model import User
from app.modules.course.repository import CourseRepository
from app.modules.knowledge_graph.model import Concept
from app.modules.knowledge_graph.repository import ConceptRepository
from app.modules.material.retrieval import RetrievalService
from app.modules.student_knowledge.service import AssessedResult, StateUpdate, StudentKnowledgeService
from app.modules.teachback import evaluation as ev
from app.modules.teachback.model import SessionMessage, TeachbackSession
from app.modules.teachback.repository import TeachbackRepository
from app.modules.teachback.schema import (
    ConceptResult,
    EvaluationOut,
    FeedbackOut,
    FollowUpAnswerOut,
    FollowUpOut,
    LoopStepOut,
    MessageOut,
    NextMove,
    PendingFollowUp,
    SessionDetailOut,
    SessionListItem,
    SessionOut,
    SourceRefOut,
    StateUpdateOut,
    TransferAnswerOut,
    TransferOut,
)

logger = logging.getLogger(__name__)

MAX_CRITERIA = 8
CHUNKS_PER_CONCEPT = 2
MAX_FOLLOW_UP_ROUNDS = 2
CRITERION_RELATIONS = ("prerequisite", "part_of")


def _meta_type(message: SessionMessage) -> str:
    return (message.agent_metadata or {}).get("type", "")


def find_pending_follow_up(messages: list[SessionMessage]) -> PendingFollowUp | None:
    pending: PendingFollowUp | None = None
    for message in messages:
        message_type = _meta_type(message)
        if message_type == "follow_up_question":
            meta = message.agent_metadata or {}
            pending = PendingFollowUp(
                message_id=message.id,
                question=message.content,
                target_concept_id=meta["target_concept_id"],
                why_asked=meta.get("why_asked", ""),
            )
        elif message_type == "follow_up_answer":
            pending = None
    return pending


def find_open_transfer(messages: list[SessionMessage]) -> SessionMessage | None:
    open_task: SessionMessage | None = None
    for message in messages:
        if _meta_type(message) == "transfer_task":
            open_task = message
        elif _meta_type(message) == "transfer_answer":
            open_task = None
    return open_task


def latest_results_from_messages(messages: list[SessionMessage]) -> dict[int, ConceptResult]:
    collected: list[ConceptResult] = []
    for message in messages:
        if message.role == "agent" and _meta_type(message) in ev.EVALUATION_TYPES:
            collected.extend(ev.parse_results(message.agent_metadata))
    return ev.merge_latest(collected)


@dataclass
class EvalContext:
    criteria: list[CriterionInput]
    sources: list[SourceChunkInput] = field(default_factory=list)
    source_lookup: dict[str, SourceRefOut] = field(default_factory=dict)

    def sources_for(self, criterion: CriterionInput) -> list[SourceChunkInput]:
        return [s for s in self.sources if s.ref in criterion.source_refs]


class TeachbackService:
    def __init__(
        self,
        db: Session,
        sessions: TeachbackRepository,
        concepts: ConceptRepository,
        courses: CourseRepository,
        retrieval: RetrievalService,
        knowledge: StudentKnowledgeService,
        llm: LLMClient,
    ) -> None:
        self.db = db
        self.sessions = sessions
        self.concepts = concepts
        self.courses = courses
        self.retrieval = retrieval
        self.knowledge = knowledge
        self.llm = llm

    # =================================================================== sessions
    def start_session(self, user: User, course_id: int, concept_id: int) -> tuple[SessionOut, bool]:
        """Returns the session and whether it was newly created."""
        if self.courses.get_owned(course_id, user.id) is None:
            raise NotFoundError("Course not found.")
        concept = self.concepts.get_in_course(course_id, concept_id)
        if concept is None:
            raise NotFoundError("Concept not found.")
        existing = self.sessions.find_active(user.id, concept.id)
        if existing is not None:
            return self._session_out(existing, concept.name), False
        session = self.sessions.add_session(
            TeachbackSession(user_id=user.id, course_id=course_id, concept_id=concept.id, status="active")
        )
        self.db.commit()
        return self._session_out(session, concept.name), True

    def list_sessions(
        self, user: User, course_id: int | None, status: str | None, limit: int, offset: int
    ) -> tuple[list[SessionListItem], int]:
        sessions, total = self.sessions.list_sessions(user.id, course_id, status, limit, offset)
        names = {cid: c.name for cid, c in self.concepts.get_many({s.concept_id for s in sessions}).items()}
        messages = self.sessions.list_messages_for_sessions([s.id for s in sessions])
        items = []
        for session in sessions:
            latest = latest_results_from_messages(messages[session.id]).values()
            items.append(
                SessionListItem(
                    **self._session_out(session, names.get(session.concept_id, "")).model_dump(),
                    latest_summary=ev.count_by_status(latest),
                )
            )
        return items, total

    def get_session(self, user: User, session_id: int) -> SessionDetailOut:
        session = self._require_session(user, session_id)
        concept = self.concepts.get_many([session.concept_id]).get(session.concept_id)
        messages = self.sessions.list_messages(session.id)
        return SessionDetailOut(
            **self._session_out(session, concept.name if concept else "").model_dump(),
            messages=[self._message_out(m) for m in messages],
            pending_follow_up=find_pending_follow_up(messages),
        )

    # =================================================================== step 1-2: explanation
    def submit_explanation(self, user: User, session_id: int, text: str) -> EvaluationOut:
        session = self._require_active_session(user, session_id)
        messages = self.sessions.list_messages(session.id)
        if any(_meta_type(m) == "explanation" for m in messages):
            raise ConflictError("This session already has an explanation.")
        concept = self._require_session_concept(session)
        text = text.strip()

        # AI work first: nothing is saved if it fails.
        context = self._build_context(session.course_id, self._criteria_concepts(session.course_id, concept))
        raw = self.llm.evaluate_explanation(concept.name, context.criteria, text, context.sources)
        results = ev.reconcile_results(raw.concept_results, context.criteria, [(text, True)], context.source_lookup)
        follow_up = self._maybe_follow_up(ev.pick_follow_up_candidate(results), context, text, [])

        # Database writes: one transaction.
        self._add_message(session, "student", text, {"type": "explanation"})
        evaluation_message = self._add_message(
            session, "agent", ev.build_summary(results),
            {"type": "evaluation", "concept_results": [r.model_dump(mode="json") for r in results]},
        )
        self._add_follow_up_message(session, follow_up)
        updates = self.knowledge.apply_results(user.id, session.id, self._assessed(results))
        session.updated_at = utcnow()
        self.db.commit()
        return EvaluationOut(
            message_id=evaluation_message.id,
            original_explanation=text,
            concept_results=results,
            follow_up=follow_up,
            state_updates=self._updates_out(updates),
        )

    # =================================================================== step 3: follow-up
    def submit_follow_up_answer(self, user: User, session_id: int, text: str, skipped: bool) -> FollowUpAnswerOut:
        session = self._require_active_session(user, session_id)
        messages = self.sessions.list_messages(session.id)
        pending = find_pending_follow_up(messages)
        if pending is None:
            raise ConflictError("There is no follow-up question to answer.")
        text = text.strip()
        if not skipped and not text:
            raise UnprocessableError("Write an answer, or choose \"I'm not sure yet\".")
        latest = latest_results_from_messages(messages)

        if skipped:  # the concept stays open; we do not push another question
            self._add_message(session, "student", "", {"type": "follow_up_answer", "skipped": True})
            session.updated_at = utcnow()
            self.db.commit()
            return FollowUpAnswerOut(concept_result=latest[pending.target_concept_id], follow_up=None, state_updates=[])

        concept = self.concepts.get_in_course(session.course_id, pending.target_concept_id)
        if concept is None:
            raise NotFoundError("Concept not found.")
        explanation = self._original_explanation(messages)
        context = self._build_context(session.course_id, [concept])
        criterion = context.criteria[0]
        raw = self.llm.evaluate_answer("follow_up", criterion, pending.question, text, explanation, context.sources)
        result = ev.sanitize_result(
            raw.concept_result.model_copy(update={"concept_id": concept.id}),
            concept.name,
            [(text, False), (explanation, True)],
            context.source_lookup,
            fallback_expected=concept.description or "",
        )
        rounds = sum(1 for m in messages if _meta_type(m) == "follow_up_question")
        next_follow_up = None
        if rounds < MAX_FOLLOW_UP_ROUNDS:
            asked = [m.content for m in messages if _meta_type(m) == "follow_up_question"]
            next_follow_up = self._maybe_follow_up(ev.pick_follow_up_candidate([result]), context, explanation, asked)

        self._add_message(session, "student", text, {"type": "follow_up_answer", "skipped": False})
        self._add_message(
            session, "agent", ev.build_summary([result]),
            {"type": "follow_up_evaluation", "concept_results": [result.model_dump(mode="json")]},
        )
        self._add_follow_up_message(session, next_follow_up)
        updates = self.knowledge.apply_results(user.id, session.id, self._assessed([result]))
        session.updated_at = utcnow()
        self.db.commit()
        return FollowUpAnswerOut(concept_result=result, follow_up=next_follow_up, state_updates=self._updates_out(updates))

    # =================================================================== step 4: transfer
    def get_transfer_task(self, user: User, session_id: int) -> TransferOut:
        session = self._require_active_session(user, session_id)
        messages = self.sessions.list_messages(session.id)
        if not any(_meta_type(m) == "explanation" for m in messages):
            raise ConflictError("Explain the concept first.")
        if find_pending_follow_up(messages) is not None:
            raise ConflictError("Answer or skip the follow-up question first.")
        open_task = find_open_transfer(messages)
        if open_task is not None:
            return TransferOut(message_id=open_task.id, scenario=open_task.content, target_concept_id=session.concept_id)
        if any(_meta_type(m) == "transfer_answer" for m in messages):
            raise ConflictError("This session already has a transfer answer.")

        concept = self._require_session_concept(session)
        context = self._build_context(session.course_id, [concept])
        explanation = self._original_explanation(messages)
        task = self.llm.generate_transfer_task(context.criteria[0], explanation, context.sources)
        message = self._add_message(
            session, "agent", task.scenario.strip(),
            {"type": "transfer_task", "target_concept_id": concept.id},
        )
        session.updated_at = utcnow()
        self.db.commit()
        return TransferOut(message_id=message.id, scenario=message.content, target_concept_id=concept.id)

    def submit_transfer_answer(self, user: User, session_id: int, text: str) -> TransferAnswerOut:
        session = self._require_active_session(user, session_id)
        messages = self.sessions.list_messages(session.id)
        task = find_open_transfer(messages)
        if task is None:
            raise ConflictError("There is no transfer scenario to answer.")
        text = text.strip()
        if not text:
            raise UnprocessableError("Write an answer first.")
        concept = self._require_session_concept(session)
        context = self._build_context(session.course_id, [concept])
        raw = self.llm.evaluate_answer(
            "transfer", context.criteria[0], task.content, text, self._original_explanation(messages), context.sources
        )
        result = ev.sanitize_result(
            raw.concept_result.model_copy(update={"concept_id": concept.id}),
            concept.name,
            [(text, False)],
            context.source_lookup,
            fallback_expected=concept.description or "",
        )
        self._add_message(session, "student", text, {"type": "transfer_answer"})
        self._add_message(
            session, "agent", ev.build_summary([result]),
            {"type": "transfer_evaluation", "concept_results": [result.model_dump(mode="json")]},
        )
        updates = self.knowledge.apply_results(user.id, session.id, self._assessed([result]))
        session.updated_at = utcnow()
        self.db.commit()
        return TransferAnswerOut(concept_results=[result], state_updates=self._updates_out(updates))

    # =================================================================== step 5: review
    def complete_session(self, user: User, session_id: int) -> FeedbackOut:
        session = self._require_session(user, session_id)
        messages = self.sessions.list_messages(session.id)
        if not any(_meta_type(m) == "explanation" for m in messages):
            raise ConflictError("Explain the concept before completing the session.")
        if session.status != "completed":  # completing twice returns the saved report unchanged
            results = list(latest_results_from_messages(messages).values())
            session.status = "completed"
            session.overall_score = ev.compute_overall_score(results)
            session.summary_feedback = ev.build_summary(results)
            session.updated_at = utcnow()
            self.db.commit()
        return self._feedback(session, messages)

    def get_feedback(self, user: User, session_id: int) -> FeedbackOut:
        session = self._require_session(user, session_id)
        messages = self.sessions.list_messages(session.id)
        if not any(_meta_type(m) == "explanation" for m in messages):
            raise ConflictError("There is no explanation in this session yet.")
        return self._feedback(session, messages)

    # =================================================================== queries used by other modules
    def pending_follow_ups(self, user_id: int, course_id: int | None = None) -> list[tuple[TeachbackSession, PendingFollowUp]]:
        active = self.sessions.list_active_sessions(user_id, course_id)
        grouped = self.sessions.list_messages_for_sessions([s.id for s in active])
        found = []
        for session in active:
            pending = find_pending_follow_up(grouped[session.id])
            if pending is not None:
                found.append((session, pending))
        return found

    def assessments(self, user_id: int, course_id: int | None = None) -> list[ev.Assessment]:
        """Every really assessed (not `not_mentioned`, not skipped) concept result, oldest first, from all of the user's sessions."""
        found: list[ev.Assessment] = []
        for message, session in self.sessions.list_agent_messages_with_sessions(user_id, course_id):
            message_type = _meta_type(message)
            if message_type not in ev.EVALUATION_TYPES:
                continue
            for result in ev.parse_results(message.agent_metadata):
                # Skipped criteria (confidence "not_assessed") were never evaluated, so they are not evidence.
                if result.status == "not_mentioned" or result.confidence == "not_assessed":
                    continue
                found.append(
                    ev.Assessment(
                        concept_id=result.concept_id,
                        session_id=session.id,
                        assessed_at=message.created_at,
                        status=result.status,
                        student_evidence=result.student_evidence,
                        source_type=ev.SOURCE_TYPE_BY_MESSAGE_TYPE[message_type],
                    )
                )
        return found

    def activity_dates(self, user_id: int, since):
        """Dates (UTC) on which the user wrote or received at least one session message."""
        return self.sessions.activity_dates(user_id, since)

    def todays_loop(self, user_id: int) -> list[LoopStepOut]:
        """The three loop steps of the concept the user worked on most recently."""
        session = self.sessions.latest_session(user_id)
        if session is None:
            return []
        concept = self.concepts.get_many([session.concept_id]).get(session.concept_id)
        messages = self.sessions.list_messages(session.id)
        explained = any(_meta_type(m) == "explanation" for m in messages)
        pending = find_pending_follow_up(messages)
        transfer_answered = any(_meta_type(m) == "transfer_answer" for m in messages)
        if not explained:
            states = ("ready", "locked", "locked")
        else:
            clear = "ready" if pending is not None else "done"
            use = "done" if transfer_answered else ("ready" if clear == "done" else "locked")
            states = ("done", clear, use)
        name = concept.name if concept else ""
        steps = ("explain", "clear_it_up", "use_it_for_real")
        return [
            LoopStepOut(step=step, session_id=session.id, concept_id=session.concept_id, concept_name=name, state=state)
            for step, state in zip(steps, states)
        ]

    # =================================================================== helpers
    def _require_session(self, user: User, session_id: int) -> TeachbackSession:
        session = self.sessions.get_owned(session_id, user.id)
        if session is None:
            raise NotFoundError("Session not found.")
        return session

    def _require_active_session(self, user: User, session_id: int) -> TeachbackSession:
        session = self._require_session(user, session_id)
        if session.status != "active":
            raise ConflictError("This session is already completed.")
        return session

    def _require_session_concept(self, session: TeachbackSession) -> Concept:
        concept = self.concepts.get_in_course(session.course_id, session.concept_id)
        if concept is None:
            raise NotFoundError("Concept not found.")
        return concept

    def _criteria_concepts(self, course_id: int, concept: Concept) -> list[Concept]:
        """The concept itself plus the concepts it is built from (its prerequisites and parts)."""
        edges = self.concepts.list_edges(course_id)
        ids: list[int] = []
        for edge in edges:
            if (
                edge.target_concept_id == concept.id
                and edge.relation_type in CRITERION_RELATIONS
                and edge.source_concept_id not in ids
            ):
                ids.append(edge.source_concept_id)
        related = self.concepts.get_many(ids)
        parts = [related[i] for i in ids if i in related]
        return [concept] + parts[: MAX_CRITERIA - 1]

    def _build_context(self, course_id: int, concepts: list[Concept]) -> EvalContext:
        index = self.retrieval.build_index(course_id)
        context = EvalContext(criteria=[])
        ref_by_chunk: dict = {}
        for concept in concepts:
            refs: list[str] = []
            for hit in index.search(f"{concept.name} {concept.description or ''}", CHUNKS_PER_CONCEPT):
                chunk = hit.chunk
                ref = ref_by_chunk.get(chunk)
                if ref is None:
                    ref = f"S{len(context.sources) + 1}"
                    ref_by_chunk[chunk] = ref
                    context.sources.append(
                        SourceChunkInput(ref=ref, title=chunk.material_title, location=chunk.location, text=chunk.text)
                    )
                    context.source_lookup[ref] = SourceRefOut(
                        material_id=chunk.material_id, material_title=chunk.material_title, location=chunk.location
                    )
                refs.append(ref)
            context.criteria.append(
                CriterionInput(concept_id=concept.id, name=concept.name, description=concept.description, source_refs=refs)
            )
        return context

    def _maybe_follow_up(
        self, candidate: ConceptResult | None, context: EvalContext, explanation: str, asked: list[str]
    ) -> FollowUpOut | None:
        """Asks the AI for one follow-up question. A failure here must not lose the evaluation, so it is logged."""
        if candidate is None:
            return None
        criterion = next((c for c in context.criteria if c.concept_id == candidate.concept_id), None)
        if criterion is None:
            return None
        try:
            generated = self.llm.generate_follow_up(
                criterion, explanation, candidate.reasoning, asked, context.sources_for(criterion)
            )
        except AppError as exc:
            logger.warning("Follow-up question could not be generated: %s", exc.code)
            return None
        return FollowUpOut(
            question=generated.question.strip(), target_concept_id=candidate.concept_id, why_asked=generated.why_asked.strip()
        )

    def _add_message(self, session: TeachbackSession, role: str, content: str, metadata: dict) -> SessionMessage:
        return self.sessions.add_message(
            SessionMessage(session_id=session.id, role=role, content=content, agent_metadata=metadata)
        )

    def _add_follow_up_message(self, session: TeachbackSession, follow_up: FollowUpOut | None) -> None:
        if follow_up is not None:
            self._add_message(
                session, "agent", follow_up.question,
                {"type": "follow_up_question", "target_concept_id": follow_up.target_concept_id, "why_asked": follow_up.why_asked},
            )

    @staticmethod
    def _original_explanation(messages: list[SessionMessage]) -> str:
        return next((m.content for m in messages if _meta_type(m) == "explanation"), "")

    @staticmethod
    def _assessed(results: list[ConceptResult]) -> list[AssessedResult]:
        return [AssessedResult(r.concept_id, r.status, r.student_evidence) for r in results]

    @staticmethod
    def _updates_out(updates: list[StateUpdate]) -> list[StateUpdateOut]:
        return [StateUpdateOut(concept_id=u.concept_id, status=u.status, mastery_score=u.mastery_score) for u in updates]

    @staticmethod
    def _session_out(session: TeachbackSession, concept_name: str) -> SessionOut:
        return SessionOut(
            id=session.id,
            course_id=session.course_id,
            concept_id=session.concept_id,
            concept_name=concept_name,
            status=session.status,
            overall_score=session.overall_score,
            summary_feedback=session.summary_feedback,
            created_at=session.created_at,
            updated_at=session.updated_at,
            prompt=t("Explain {name} like you're telling a friend.", name=concept_name),
        )

    @staticmethod
    def _message_out(message: SessionMessage) -> MessageOut:
        results = ev.parse_results(message.agent_metadata) if message.agent_metadata else []
        return MessageOut(
            id=message.id,
            role=message.role,
            type=_meta_type(message),
            content=message.content,
            created_at=message.created_at,
            concept_results=results or None,
        )

    def _feedback(self, session: TeachbackSession, messages: list[SessionMessage]) -> FeedbackOut:
        concept = self.concepts.get_many([session.concept_id]).get(session.concept_id)
        concept_name = concept.name if concept else ""
        latest = latest_results_from_messages(messages)
        results = list(latest.values())
        pending = find_pending_follow_up(messages) if session.status == "active" else None
        transfer_done = any(_meta_type(m) == "transfer_answer" for m in messages)
        return FeedbackOut(
            session_id=session.id,
            concept_name=concept_name,
            status=session.status,
            overall_score=session.overall_score if session.status == "completed" else ev.compute_overall_score(results),
            summary_feedback=ev.build_summary(results),
            original_explanation=self._original_explanation(messages),
            confirmed=[r for r in results if r.status in ev.EVIDENCE_REQUIRED],
            not_confirmed=[r for r in results if r.status not in ev.EVIDENCE_REQUIRED],
            next_moves=self._next_moves(concept_name, session, results, pending, transfer_done),
        )

    @staticmethod
    def _next_moves(
        concept_name: str,
        session: TeachbackSession,
        results: list[ConceptResult],
        pending: PendingFollowUp | None,
        transfer_done: bool,
    ) -> list[NextMove]:
        moves: list[NextMove] = []
        if pending is not None:
            moves.append(
                NextMove(
                    type="follow_up", label=t("Answer the follow-up"), concept_id=pending.target_concept_id,
                    why=t("One question will settle what we couldn't tell yet."),
                )
            )
        for status, why in (
            ("incorrect", "Your explanation of {name} had a mix-up, so a short review will help."),
            ("partially_correct", "Your explanation of {name} was partly right and is worth a second look."),
        ):
            found = next((r for r in results if r.status == status), None)
            if found is not None:
                moves.append(
                    NextMove(type="review", label=t("Review {name}", name=found.concept_name), concept_id=found.concept_id,
                             why=t(why, name=found.concept_name))
                )
        if pending is None and not transfer_done and session.status in ("active", "completed"):
            moves.append(
                NextMove(
                    type="transfer", label=t("Try a new scenario"), concept_id=session.concept_id,
                    why=t("Use {name} on a problem you haven't seen.", name=concept_name),
                )
            )
        unexplained = next((r for r in results if r.status == "not_mentioned"), None)
        if unexplained is not None:
            moves.append(
                NextMove(type="teachback", label=t("Explain {name}", name=unexplained.concept_name), concept_id=unexplained.concept_id,
                         why=t("You haven't explained it yet. That isn't a mistake."))
            )
        return moves[:3]
