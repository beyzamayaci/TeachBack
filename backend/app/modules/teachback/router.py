from typing import Literal

from fastapi import APIRouter, Depends, Query, Response, status

from app.core.schemas import Page
from app.modules.auth.dependencies import get_current_user
from app.modules.auth.model import User
from app.modules.teachback.dependencies import get_teachback_service
from app.modules.teachback.schema import (
    EvaluationOut,
    ExplanationRequest,
    FeedbackOut,
    FollowUpAnswerOut,
    FollowUpAnswerRequest,
    SessionDetailOut,
    SessionListItem,
    SessionOut,
    StartSessionRequest,
    TransferAnswerOut,
    TransferAnswerRequest,
    TransferOut,
)
from app.modules.teachback.service import TeachbackService

router = APIRouter(prefix="/api/teachback/sessions", tags=["teachback"])


@router.post("", response_model=SessionOut, status_code=status.HTTP_201_CREATED)
def start_session(
    data: StartSessionRequest,
    response: Response,
    user: User = Depends(get_current_user),
    service: TeachbackService = Depends(get_teachback_service),
):
    session, created = service.start_session(user, data.course_id, data.concept_id)
    if not created:  # an open session for this concept is returned instead of a second one
        response.status_code = status.HTTP_200_OK
    return session


@router.get("", response_model=Page[SessionListItem])
def list_sessions(
    course_id: int | None = None,
    status_filter: Literal["active", "completed"] | None = Query(default=None, alias="status"),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    user: User = Depends(get_current_user),
    service: TeachbackService = Depends(get_teachback_service),
):
    items, total = service.list_sessions(user, course_id, status_filter, limit, offset)
    return Page[SessionListItem](items=items, total=total)


@router.get("/{session_id}", response_model=SessionDetailOut)
def get_session(
    session_id: int, user: User = Depends(get_current_user), service: TeachbackService = Depends(get_teachback_service)
):
    return service.get_session(user, session_id)


@router.post("/{session_id}/explanation", response_model=EvaluationOut)
def submit_explanation(
    session_id: int,
    data: ExplanationRequest,
    user: User = Depends(get_current_user),
    service: TeachbackService = Depends(get_teachback_service),
):
    return service.submit_explanation(user, session_id, data.text)


@router.post("/{session_id}/follow-up-answer", response_model=FollowUpAnswerOut)
def submit_follow_up_answer(
    session_id: int,
    data: FollowUpAnswerRequest,
    user: User = Depends(get_current_user),
    service: TeachbackService = Depends(get_teachback_service),
):
    return service.submit_follow_up_answer(user, session_id, data.text, data.skipped)


@router.post("/{session_id}/transfer", response_model=TransferOut)
def get_transfer_task(
    session_id: int, user: User = Depends(get_current_user), service: TeachbackService = Depends(get_teachback_service)
):
    return service.get_transfer_task(user, session_id)


@router.post("/{session_id}/transfer-answer", response_model=TransferAnswerOut)
def submit_transfer_answer(
    session_id: int,
    data: TransferAnswerRequest,
    user: User = Depends(get_current_user),
    service: TeachbackService = Depends(get_teachback_service),
):
    return service.submit_transfer_answer(user, session_id, data.text)


@router.post("/{session_id}/complete", response_model=FeedbackOut)
def complete_session(
    session_id: int, user: User = Depends(get_current_user), service: TeachbackService = Depends(get_teachback_service)
):
    return service.complete_session(user, session_id)


@router.get("/{session_id}/feedback", response_model=FeedbackOut)
def get_feedback(
    session_id: int, user: User = Depends(get_current_user), service: TeachbackService = Depends(get_teachback_service)
):
    return service.get_feedback(user, session_id)
