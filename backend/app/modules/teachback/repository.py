from datetime import date, datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modules.teachback.model import SessionMessage, TeachbackSession


class TeachbackRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    # ---- sessions ----
    def add_session(self, session: TeachbackSession) -> TeachbackSession:
        self.db.add(session)
        self.db.flush()
        return session

    def get_owned(self, session_id: int, user_id: int) -> TeachbackSession | None:
        return self.db.scalar(
            select(TeachbackSession).where(TeachbackSession.id == session_id, TeachbackSession.user_id == user_id)
        )

    def find_active(self, user_id: int, concept_id: int) -> TeachbackSession | None:
        return self.db.scalar(
            select(TeachbackSession)
            .where(
                TeachbackSession.user_id == user_id,
                TeachbackSession.concept_id == concept_id,
                TeachbackSession.status == "active",
            )
            .order_by(TeachbackSession.id.desc())
        )

    def list_sessions(
        self, user_id: int, course_id: int | None, status: str | None, limit: int, offset: int
    ) -> tuple[list[TeachbackSession], int]:
        conditions = [TeachbackSession.user_id == user_id]
        if course_id is not None:
            conditions.append(TeachbackSession.course_id == course_id)
        if status is not None:
            conditions.append(TeachbackSession.status == status)
        total = self.db.scalar(select(func.count()).select_from(TeachbackSession).where(*conditions)) or 0
        rows = self.db.scalars(
            select(TeachbackSession)
            .where(*conditions)
            .order_by(TeachbackSession.created_at.desc(), TeachbackSession.id.desc())
            .limit(limit)
            .offset(offset)
        )
        return list(rows), total

    def list_active_sessions(self, user_id: int, course_id: int | None = None) -> list[TeachbackSession]:
        conditions = [TeachbackSession.user_id == user_id, TeachbackSession.status == "active"]
        if course_id is not None:
            conditions.append(TeachbackSession.course_id == course_id)
        return list(
            self.db.scalars(select(TeachbackSession).where(*conditions).order_by(TeachbackSession.id.desc()))
        )

    def latest_session(self, user_id: int) -> TeachbackSession | None:
        return self.db.scalar(
            select(TeachbackSession)
            .where(TeachbackSession.user_id == user_id)
            .order_by(TeachbackSession.updated_at.desc(), TeachbackSession.id.desc())
        )

    # ---- messages ----
    def add_message(self, message: SessionMessage) -> SessionMessage:
        self.db.add(message)
        self.db.flush()
        return message

    def list_messages(self, session_id: int) -> list[SessionMessage]:
        return list(
            self.db.scalars(select(SessionMessage).where(SessionMessage.session_id == session_id).order_by(SessionMessage.id))
        )

    def list_messages_for_sessions(self, session_ids: list[int]) -> dict[int, list[SessionMessage]]:
        grouped: dict[int, list[SessionMessage]] = {sid: [] for sid in session_ids}
        if not session_ids:
            return grouped
        rows = self.db.scalars(
            select(SessionMessage).where(SessionMessage.session_id.in_(session_ids)).order_by(SessionMessage.id)
        )
        for row in rows:
            grouped[row.session_id].append(row)
        return grouped

    def list_agent_messages_with_sessions(
        self, user_id: int, course_id: int | None = None
    ) -> list[tuple[SessionMessage, TeachbackSession]]:
        conditions = [TeachbackSession.user_id == user_id, SessionMessage.role == "agent"]
        if course_id is not None:
            conditions.append(TeachbackSession.course_id == course_id)
        rows = self.db.execute(
            select(SessionMessage, TeachbackSession)
            .join(TeachbackSession, TeachbackSession.id == SessionMessage.session_id)
            .where(*conditions)
            .order_by(SessionMessage.id)
        )
        return [(message, session) for message, session in rows]

    def activity_dates(self, user_id: int, since: datetime) -> set[date]:
        rows = self.db.scalars(
            select(SessionMessage.created_at)
            .join(TeachbackSession, TeachbackSession.id == SessionMessage.session_id)
            .where(TeachbackSession.user_id == user_id, SessionMessage.created_at >= since)
        )
        return {created.date() for created in rows}
