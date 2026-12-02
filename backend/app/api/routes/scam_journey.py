"""API routes for Scam Journey Intelligence & Relationship Graph (/api/v1/scam-journey/*)."""

import uuid

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.models.user import User
from app.schemas.auth import MessageResponse
from app.schemas.scam_journey import (
    EvidenceCreateRequest,
    IncidentCreateRequest,
    IncidentDetailResponse,
    IncidentSummaryResponse,
    IncidentUpdateRequest,
    RelationshipCreateRequest,
)
from app.services.scam_journey_service import ScamJourneyService

router = APIRouter(prefix="/scam-journey", tags=["Scam Journey Intelligence"])


@router.post("/incidents", response_model=IncidentDetailResponse, status_code=status.HTTP_201_CREATED)
def create_incident(
    payload: IncidentCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> IncidentDetailResponse:
    return ScamJourneyService(db).create_incident(payload=payload, user=current_user)


@router.get("/incidents", response_model=list[IncidentSummaryResponse])
def list_incidents(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[IncidentSummaryResponse]:
    return ScamJourneyService(db).list_incidents(user=current_user)


@router.get("/incidents/{incident_id}", response_model=IncidentDetailResponse)
def get_incident_detail(
    incident_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> IncidentDetailResponse:
    return ScamJourneyService(db).get_incident_detail(incident_id=incident_id, user=current_user)


@router.patch("/incidents/{incident_id}", response_model=IncidentDetailResponse)
def update_incident(
    incident_id: uuid.UUID,
    payload: IncidentUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> IncidentDetailResponse:
    return ScamJourneyService(db).update_incident(
        incident_id=incident_id, payload=payload, user=current_user
    )


@router.post("/incidents/{incident_id}/evidence", response_model=IncidentDetailResponse)
def add_evidence(
    incident_id: uuid.UUID,
    payload: EvidenceCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> IncidentDetailResponse:
    return ScamJourneyService(db).add_evidence(
        incident_id=incident_id, payload=payload, user=current_user
    )


@router.post("/incidents/{incident_id}/relationships", response_model=IncidentDetailResponse)
def add_manual_relationship(
    incident_id: uuid.UUID,
    payload: RelationshipCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> IncidentDetailResponse:
    return ScamJourneyService(db).add_manual_relationship(
        incident_id=incident_id, payload=payload, user=current_user
    )


@router.delete("/incidents/{incident_id}", response_model=MessageResponse)
def delete_incident(
    incident_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MessageResponse:
    ScamJourneyService(db).delete_incident(incident_id=incident_id, user=current_user)
    return MessageResponse(message="Incident deleted.")
