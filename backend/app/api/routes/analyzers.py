"""API routes for Modules 05–11, 15–17, 24, 26 (QR, Screenshot, Job, Loan, APK, Audio, Emergency & PDF)."""

import uuid

from fastapi import APIRouter, Depends, File, Form, Response, UploadFile, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user, get_optional_current_user
from app.models.user import User
from app.schemas.analyzers import (
    APKAnalysisResponse,
    AudioTranscriptResponse,
    EmergencyCaseCreateRequest,
    EmergencyCaseResponse,
    EmergencyCaseUpdateRequest,
    JobAnalyzeRequest,
    JobLoanAnalysisResponse,
    LoanAnalyzeRequest,
    PaymentScreenshotResponse,
    QRAnalysisResponse,
    QRAnalyzePayloadRequest,
)
from app.schemas.auth import MessageResponse
from app.services.apk_audio_service import APKAudioService
from app.services.emergency_service import EmergencyService
from app.services.job_loan_service import JobLoanService
from app.services.notification_dispatcher import notify_high_risk_event
from app.services.qr_payment_service import QRPaymentService, decode_qr_from_image_bytes

qr_router = APIRouter(prefix="/qr-intelligence", tags=["QR & Payment Intelligence"])
screenshot_router = APIRouter(prefix="/payment-screenshot", tags=["Payment Screenshot Analysis"])
job_router = APIRouter(prefix="/job-intelligence", tags=["Job Scam Intelligence"])
loan_router = APIRouter(prefix="/loan-intelligence", tags=["Loan Offer Intelligence"])
apk_router = APIRouter(prefix="/apk-analyzer", tags=["APK Static Analyzer"])
audio_router = APIRouter(prefix="/audio-intelligence", tags=["Voice & Digital Arrest Intelligence"])
emergency_router = APIRouter(prefix="/emergency", tags=["Emergency Response & Recovery"])


@qr_router.post("/analyze-payload", response_model=QRAnalysisResponse)
def analyze_qr_payload(
    payload: QRAnalyzePayloadRequest,
    current_user: User | None = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
) -> QRAnalysisResponse:
    result = QRPaymentService(db).analyze_qr_payload(
        decoded_payload=payload.payload,
        context_note=payload.context_note,
        user=current_user,
        save_to_history=bool(current_user and payload.save_to_history),
    )
    notify_high_risk_event(db, current_user, "QR & UPI Safety Checker", result.risk_category, result.explanation, result.recommended_actions)
    return result


@qr_router.post("/analyze-image", response_model=QRAnalysisResponse)
async def analyze_qr_image(
    file: UploadFile = File(...),
    context_note: str | None = Form(default=None),
    save_to_history: bool = Form(default=True),
    current_user: User | None = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
) -> QRAnalysisResponse:
    raw = await file.read()
    decoded = decode_qr_from_image_bytes(raw)
    result = QRPaymentService(db).analyze_qr_payload(
        decoded_payload=decoded,
        context_note=context_note,
        user=current_user,
        save_to_history=bool(current_user and save_to_history),
    )
    notify_high_risk_event(db, current_user, "QR & UPI Safety Checker", result.risk_category, result.explanation, result.recommended_actions)
    return result


@screenshot_router.post("/analyze", response_model=PaymentScreenshotResponse)
async def analyze_payment_screenshot(
    file: UploadFile = File(...),
    claimed_amount: str | None = Form(default=None),
    utr_number: str | None = Form(default=None),
    visible_text: str | None = Form(default=None),
    save_to_history: bool = Form(default=True),
    current_user: User | None = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
) -> PaymentScreenshotResponse:
    raw = await file.read()
    result = QRPaymentService(db).analyze_payment_screenshot(
        filename=file.filename or "screenshot.png",
        raw_bytes=raw,
        claimed_amount=claimed_amount,
        utr_number=utr_number,
        visible_text=visible_text,
        user=current_user,
        save_to_history=bool(current_user and save_to_history),
    )
    notify_high_risk_event(db, current_user, "Payment Screenshot Checker", result.risk_category, result.explanation, result.recommended_actions)
    return result


@job_router.post("/analyze", response_model=JobLoanAnalysisResponse)
def analyze_job_offer(
    payload: JobAnalyzeRequest,
    current_user: User | None = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
) -> JobLoanAnalysisResponse:
    svc = JobLoanService(db)
    if current_user is None:
        payload.save_to_history = False
    result = svc.analyze_job(payload=payload, user=current_user)
    notify_high_risk_event(db, current_user, "Fake Job Checker", result.risk_category, result.explanation, result.verification_checklist)
    return result


@loan_router.post("/analyze", response_model=JobLoanAnalysisResponse)
def analyze_loan_offer(
    payload: LoanAnalyzeRequest,
    current_user: User | None = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
) -> JobLoanAnalysisResponse:
    svc = JobLoanService(db)
    if current_user is None:
        payload.save_to_history = False
    result = svc.analyze_loan(payload=payload, user=current_user)
    notify_high_risk_event(db, current_user, "Loan & Investment Checker", result.risk_category, result.explanation, result.verification_checklist)
    return result


@apk_router.post("/analyze", response_model=APKAnalysisResponse)
async def analyze_apk_file(
    file: UploadFile = File(...),
    save_to_history: bool = Form(default=True),
    current_user: User | None = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
) -> APKAnalysisResponse:
    raw = await file.read()
    result = APKAudioService(db).analyze_apk(
        filename=file.filename or "upload.apk",
        raw_bytes=raw,
        user=current_user,
        save_to_history=bool(current_user and save_to_history),
    )
    notify_high_risk_event(db, current_user, "APK Safety Analyzer", result.risk_category, result.explanation, result.recommended_actions)
    return result


@audio_router.post("/analyze", response_model=AudioTranscriptResponse)
async def analyze_audio_or_transcript(
    transcript: str = Form(...),
    file: UploadFile | None = File(default=None),
    save_to_history: bool = Form(default=True),
    current_user: User | None = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
) -> AudioTranscriptResponse:
    raw = await file.read() if file is not None else None
    result = APKAudioService(db).analyze_audio_or_call(
        transcript=transcript,
        filename=file.filename if file else None,
        audio_bytes=raw,
        user=current_user,
        save_to_history=bool(current_user and save_to_history),
    )
    notify_high_risk_event(db, current_user, "Call & Voice Safety Analyzer", result.risk_category, result.explanation, result.immediate_safety_guidance)
    return result


@emergency_router.get("/guidance/{scenario}")
def get_emergency_guidance(scenario: str) -> dict:
    return EmergencyService(db=None).get_scenario_guidance(scenario)


@emergency_router.post("/cases", response_model=EmergencyCaseResponse, status_code=status.HTTP_201_CREATED)
def create_emergency_case(
    payload: EmergencyCaseCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> EmergencyCaseResponse:
    return EmergencyService(db).create_case(payload=payload, user=current_user)


@emergency_router.get("/cases", response_model=list[EmergencyCaseResponse])
def list_emergency_cases(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[EmergencyCaseResponse]:
    return EmergencyService(db).list_cases(user=current_user)


@emergency_router.patch("/cases/{case_id}", response_model=EmergencyCaseResponse)
def update_emergency_case(
    case_id: uuid.UUID,
    payload: EmergencyCaseUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> EmergencyCaseResponse:
    return EmergencyService(db).update_case(case_id=case_id, payload=payload, user=current_user)


@emergency_router.post("/cases/{case_id}/tasks/{task_id}/toggle", response_model=EmergencyCaseResponse)
def toggle_recovery_task(
    case_id: uuid.UUID,
    task_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> EmergencyCaseResponse:
    return EmergencyService(db).toggle_task(case_id=case_id, task_id=task_id, user=current_user)


@emergency_router.get("/cases/{case_id}/report.pdf")
def download_case_pdf(
    case_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    pdf_bytes = EmergencyService(db).generate_case_pdf(case_id=case_id, user=current_user)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="scamshield-case-{case_id}.pdf"'},
    )


@emergency_router.delete("/cases/{case_id}", response_model=MessageResponse)
def delete_emergency_case(
    case_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MessageResponse:
    EmergencyService(db).delete_case(case_id=case_id, user=current_user)
    return MessageResponse(message="Emergency case deleted.")
