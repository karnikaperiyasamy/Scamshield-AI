"""API routes for Module 03 (Before-You-Act AI) and Module 04 (URL Threat Intelligence)."""

import uuid

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_client_ip, get_current_user
from app.models.user import User
from app.schemas.auth import MessageResponse
from app.schemas.safety import (
    SCENARIO_TYPES,
    BeforeYouActHistoryItem,
    BeforeYouActRequest,
    BeforeYouActResponse,
    URLAnalysisResponse,
    URLAnalyzeRequest,
    URLHistoryItem,
)
from app.services.before_you_act_service import BeforeYouActService
from app.services.url_analysis_service import URLAnalysisService

before_you_act_router = APIRouter(prefix="/before-you-act", tags=["Before-You-Act AI"])
url_router = APIRouter(prefix="/url-intelligence", tags=["URL & Website Intelligence"])


@before_you_act_router.get("/scenarios")
def list_scenarios() -> dict:
    return {"scenarios": list(SCENARIO_TYPES)}


@before_you_act_router.post("/guest/evaluate", response_model=BeforeYouActResponse)
def guest_evaluate_scenario(
    payload: BeforeYouActRequest,
    request: Request,
) -> BeforeYouActResponse:
    return BeforeYouActService(db=None).evaluate_guest(
        payload=payload,
        client_ip=get_client_ip(request),
    )


@before_you_act_router.post("/evaluate", response_model=BeforeYouActResponse)
def evaluate_scenario(
    payload: BeforeYouActRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> BeforeYouActResponse:
    return BeforeYouActService(db=db).evaluate_for_user(payload=payload, user=current_user)


@before_you_act_router.get("/history", response_model=list[BeforeYouActHistoryItem])
def list_before_you_act_history(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[BeforeYouActHistoryItem]:
    return BeforeYouActService(db=db).list_history(user=current_user, limit=limit, offset=offset)


@before_you_act_router.delete("/history/{assessment_id}", response_model=MessageResponse)
def delete_before_you_act_item(
    assessment_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MessageResponse:
    BeforeYouActService(db=db).delete_history_item(assessment_id=assessment_id, user=current_user)
    return MessageResponse(message="Assessment deleted.")


@url_router.post("/guest/analyze", response_model=URLAnalysisResponse)
def guest_analyze_url(
    payload: URLAnalyzeRequest,
    request: Request,
) -> URLAnalysisResponse:
    return URLAnalysisService(db=None).analyze_guest(
        payload=payload,
        client_ip=get_client_ip(request),
    )


@url_router.post("/analyze", response_model=URLAnalysisResponse)
def analyze_url(
    payload: URLAnalyzeRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> URLAnalysisResponse:
    return URLAnalysisService(db=db).analyze_for_user(payload=payload, user=current_user)


@url_router.get("/history", response_model=list[URLHistoryItem])
def list_url_history(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[URLHistoryItem]:
    return URLAnalysisService(db=db).list_history(user=current_user, limit=limit, offset=offset)


@url_router.delete("/history/{scan_id}", response_model=MessageResponse)
def delete_url_scan(
    scan_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MessageResponse:
    URLAnalysisService(db=db).delete_scan(scan_id=scan_id, user=current_user)
    return MessageResponse(message="URL scan deleted.")
