"""API routes for Family Guardian, Education, Health Center, Community Intel, Notifications & Admin."""

import uuid

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user, get_optional_current_user, require_role
from app.models.user import User, UserRole
from app.schemas.auth import MessageResponse
from app.schemas.ecosystem import (
    AdminAuditLogResponse,
    CommunityReportCreateRequest,
    CommunityReportModerateRequest,
    CommunityReportResponse,
    NotificationResponse,
    QuizSubmitRequest,
    TrustedContactCreateRequest,
    TrustedContactResponse,
)
from app.schemas.user import UserProfileResponse
from app.services.ecosystem_service import EcosystemService

family_router = APIRouter(prefix="/family", tags=["Family Guardian"])
learn_router = APIRouter(prefix="/learn", tags=["Scam Awareness & Education"])
health_router = APIRouter(prefix="/health-center", tags=["Cybersecurity Health Center"])
community_router = APIRouter(prefix="/community", tags=["Community Threat Intelligence"])
notifications_router = APIRouter(prefix="/notifications", tags=["Notifications"])
admin_router = APIRouter(prefix="/admin", tags=["Administration"])


@family_router.post("/contacts", response_model=TrustedContactResponse, status_code=status.HTTP_201_CREATED)
def invite_trusted_contact(
    payload: TrustedContactCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TrustedContactResponse:
    return EcosystemService(db).invite_contact(payload, current_user)


@family_router.get("/contacts", response_model=list[TrustedContactResponse])
def list_trusted_contacts(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[TrustedContactResponse]:
    return EcosystemService(db).list_contacts(current_user)


@family_router.post("/contacts/{contact_id}/consent", response_model=TrustedContactResponse)
def update_trusted_contact_consent(
    contact_id: uuid.UUID,
    decision: str = Query(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TrustedContactResponse:
    return EcosystemService(db).update_contact_consent(contact_id, decision, current_user)


@family_router.delete("/contacts/{contact_id}", response_model=MessageResponse)
def delete_trusted_contact(
    contact_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MessageResponse:
    EcosystemService(db).delete_contact(contact_id, current_user)
    return MessageResponse(message="Trusted contact removed.")


@learn_router.get("/modules")
def list_learning_modules(
    lang: str = Query(default="en"),
    current_user: User | None = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
) -> dict:
    return EcosystemService(db).get_education_modules(current_user, lang=lang)


@learn_router.post("/quiz")
def submit_learning_quiz(
    payload: QuizSubmitRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    return EcosystemService(db).submit_quiz(payload, current_user)


@health_router.get("")
def get_health_center(
    lang: str = Query(default="en"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    return EcosystemService(db).get_health_center(current_user, lang=lang)


@health_router.post("/checklist/{item_key}/toggle")
def toggle_health_checklist(
    item_key: str,
    lang: str = Query(default="en"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    return EcosystemService(db).toggle_health_item(item_key, current_user, lang=lang)


@community_router.post("/reports", response_model=CommunityReportResponse, status_code=status.HTTP_201_CREATED)
def submit_community_report(
    payload: CommunityReportCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CommunityReportResponse:
    return EcosystemService(db).submit_community_report(payload, current_user)


@community_router.get("/trends", response_model=list[CommunityReportResponse])
def list_validated_community_trends(
    region: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> list[CommunityReportResponse]:
    return EcosystemService(db).list_validated_community_reports(region=region)


@notifications_router.get("", response_model=list[NotificationResponse])
def list_notifications(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[NotificationResponse]:
    return EcosystemService(db).list_notifications(current_user)


@notifications_router.post("/{notification_id}/read", response_model=NotificationResponse)
def mark_notification_read(
    notification_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> NotificationResponse:
    return EcosystemService(db).mark_notification_read(notification_id, current_user)


@admin_router.get("/overview")
def admin_overview(
    _: User = Depends(require_role(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> dict:
    return EcosystemService(db).get_admin_overview()


@admin_router.get("/users", response_model=list[UserProfileResponse])
def admin_users(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    _: User = Depends(require_role(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> list[UserProfileResponse]:
    return EcosystemService(db).admin_list_users(limit=limit, offset=offset)


@admin_router.get("/reports", response_model=list[CommunityReportResponse])
def admin_reports(
    _: User = Depends(require_role(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> list[CommunityReportResponse]:
    return EcosystemService(db).admin_list_pending_reports()


@admin_router.post("/reports/{report_id}/moderate", response_model=CommunityReportResponse)
def admin_moderate_report(
    report_id: uuid.UUID,
    payload: CommunityReportModerateRequest,
    admin_user: User = Depends(require_role(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> CommunityReportResponse:
    return EcosystemService(db).admin_moderate_report(report_id, payload, admin_user)


@admin_router.get("/audit-logs", response_model=list[AdminAuditLogResponse])
def admin_audit_logs(
    _: User = Depends(require_role(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> list[AdminAuditLogResponse]:
    return EcosystemService(db).admin_list_audit_logs()
