"""Message Intelligence API routes (/api/v1/message-intelligence/*)."""

import uuid

from fastapi import APIRouter, Depends, Query, Request, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_client_ip, get_current_user
from app.models.user import User
from app.schemas.auth import MessageResponse
from app.schemas.feedback import MessageFeedbackRequest, MessageFeedbackResponse
from app.schemas.message import (
    MESSAGE_CATEGORIES,
    SUPPORTED_LANGUAGES,
    MessageAnalysisResponse,
    MessageAnalyzeRequest,
    SaveGuestAnalysisRequest,
    ScanHistoryItem,
    ScanHistoryListResponse,
)
from app.services.feedback_service import FeedbackService
from app.services.history_service import HistoryService
from app.services.message_analysis_service import MessageAnalysisService

router = APIRouter(prefix="/message-intelligence", tags=["Message Intelligence"])


@router.get("/supported-languages")
def get_supported_languages() -> dict:
    return {"languages": SUPPORTED_LANGUAGES}


@router.get("/supported-categories")
def get_supported_categories() -> dict:
    return {"categories": list(MESSAGE_CATEGORIES)}


@router.post("/guest/analyze", response_model=MessageAnalysisResponse)
def analyze_guest_message(
    payload: MessageAnalyzeRequest,
    request: Request,
) -> MessageAnalysisResponse:
    """Analyze a suspicious message in Guest Mode without permanent PostgreSQL storage."""
    return MessageAnalysisService(db=None).analyze_for_guest(
        payload=payload,
        client_ip=get_client_ip(request),
    )


@router.post("/analyze", response_model=MessageAnalysisResponse)
def analyze_authenticated_message(
    payload: MessageAnalyzeRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MessageAnalysisResponse:
    """Analyze a message for an authenticated user and optionally persist to PostgreSQL."""
    return MessageAnalysisService(db=db).analyze_for_user(
        payload=payload,
        user=current_user,
    )


@router.post("/save", response_model=MessageAnalysisResponse, status_code=status.HTTP_201_CREATED)
def save_confirmed_analysis(
    payload: SaveGuestAnalysisRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MessageAnalysisResponse:
    """Explicitly save a guest-analyzed message to cloud history after user login/registration confirmation."""
    analyze_req = MessageAnalyzeRequest(
        message=payload.message,
        category=payload.category,
        language=payload.language,
        sender_information=payload.sender_information,
        save_to_history=True,
    )
    return MessageAnalysisService(db=db).analyze_for_user(
        payload=analyze_req,
        user=current_user,
    )


@router.get("/history", response_model=ScanHistoryListResponse)
def list_scan_history(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    risk_category: str | None = Query(default=None),
    category: str | None = Query(default=None),
    search: str | None = Query(default=None, max_length=120),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ScanHistoryListResponse:
    return HistoryService(db).list_history(
        user=current_user,
        limit=limit,
        offset=offset,
        risk_category=risk_category,
        category=category,
        search=search,
    )


@router.get("/history/{scan_id}", response_model=ScanHistoryItem)
def get_scan_detail(
    scan_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ScanHistoryItem:
    return HistoryService(db).get_scan_detail(scan_id=scan_id, user=current_user)


@router.delete("/history/{scan_id}", response_model=MessageResponse)
def delete_scan(
    scan_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MessageResponse:
    return HistoryService(db).delete_scan(scan_id=scan_id, user=current_user)


@router.delete("/history", response_model=MessageResponse)
def clear_scan_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MessageResponse:
    return HistoryService(db).clear_history(user=current_user)


@router.post(
    "/feedback",
    response_model=MessageFeedbackResponse,
    status_code=status.HTTP_201_CREATED,
)
def submit_scan_feedback(
    payload: MessageFeedbackRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MessageFeedbackResponse:
    return FeedbackService(db).submit_feedback(payload=payload, user=current_user)
