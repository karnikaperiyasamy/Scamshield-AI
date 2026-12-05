"""QR & Payment Request Intelligence + Payment Screenshot Analysis (Modules 05 & 06)."""

from datetime import datetime, timezone
import hashlib
import io
import re
from urllib.parse import parse_qs, urlparse

import cv2
import numpy as np
from PIL import ExifTags, Image
from sqlalchemy.orm import Session

from app.models.analyzers import PaymentScreenshotAnalysis, QRScan
from app.models.user import User
from app.schemas.analyzers import PaymentScreenshotResponse, QRAnalysisResponse
from app.services.url_analysis_service import URLAnalysisService
from app.schemas.safety import URLAnalyzeRequest
from app.utils.exceptions import ValidationAppError

EDITING_SOFTWARE_MARKERS = (
    "photoshop", "canva", "picsart", "snapseed", "gimp", "pixlr", "fotor",
    "illustrator", "inkscape", "lightroom", "coreldraw", "paint.net",
)

UTR_12_DIGIT_RE = re.compile(r"\b\d{12}\b")


def decode_qr_from_image_bytes(raw_bytes: bytes) -> str:
    """Validate uploaded image and decode QR payload using OpenCV."""
    if len(raw_bytes) > 5 * 1024 * 1024:
        raise ValidationAppError("QR image exceeds 5 MB size limit.")
    try:
        pil_img = Image.open(io.BytesIO(raw_bytes))
        pil_img.verify()
    except Exception as exc:
        raise ValidationAppError("Invalid or unsupported image file.") from exc

    arr = np.frombuffer(raw_bytes, dtype=np.uint8)
    img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if img is None:
        raise ValidationAppError("Unable to decode uploaded image bytes.")

    detector = cv2.QRCodeDetector()
    decoded, _points, _ = detector.detectAndDecode(img)
    if not decoded or not decoded.strip():
        raise ValidationAppError(
            "No readable QR code detected in the uploaded image. Try a clearer crop or paste the QR text/UPI URI directly."
        )
    return decoded.strip()


class QRPaymentService:
    """Safely decodes and inspects QR codes, UPI payment URIs, and payment screenshots."""

    def __init__(self, db: Session | None = None) -> None:
        self.db = db

    def analyze_qr_payload(
        self,
        decoded_payload: str,
        context_note: str | None = None,
        user: User | None = None,
        save_to_history: bool = False,
    ) -> QRAnalysisResponse:
        lower = decoded_payload.strip().lower()
        indicators: list[dict] = []
        parsed_fields: dict = {}
        score = 0

        if lower.startswith("upi://pay"):
            payload_type = "upi_payment"
            parsed = urlparse(decoded_payload)
            qs = parse_qs(parsed.query)
            parsed_fields = {k: v[0] for k, v in qs.items() if v}

            pa = parsed_fields.get("pa", "")
            am = parsed_fields.get("am", "")
            tn = parsed_fields.get("tn", "")
            pn = parsed_fields.get("pn", "")

            indicators.append({
                "code": "UPI_OUTGOING_PAYMENT_QR",
                "title": "UPI QR initiates an outgoing payment",
                "severity": "medium",
                "detail": "Scanning a UPI payment QR and entering your PIN always sends money OUT—it never credits money to you.",
            })
            score += 32

            if am:
                indicators.append({
                    "code": "PRESET_AMOUNT",
                    "title": f"QR presets payment amount ({am} {parsed_fields.get('cu', 'INR')})",
                    "severity": "medium",
                    "detail": "Pre-filled payment amounts in unsolicited QRs can cause accidental high transfers.",
                })
                score += 18

            if context_note and re.search(r"\b(receive|refund|prize|cashback|olx|buyer|verify)\b", context_note.lower()):
                indicators.append({
                    "code": "RECEIVE_MONEY_QR_TRAP",
                    "title": "QR presented as a way to receive money/refund",
                    "severity": "high",
                    "detail": "Classic UPI QR scam: attackers send payment QRs claiming you must scan and enter PIN to receive money.",
                })
                score += 48

            if re.search(r"\b(refund|prize|lottery|kyc|fee|claim)\b", f"{tn} {pn}".lower()):
                indicators.append({
                    "code": "SUSPICIOUS_PAYEE_NOTE",
                    "title": "Payee name or transaction note mentions refund/prize/KYC",
                    "severity": "high",
                    "detail": f"Payee/note contains lure terms ('{pn or tn}').",
                })
                score += 35

            if pa and not re.search(r"@[a-z0-9._-]+$", pa.lower()):
                indicators.append({
                    "code": "MALFORMED_UPI_HANDLE",
                    "title": "Unusual or malformed UPI ID format",
                    "severity": "medium",
                    "detail": f"Payee VPA '{pa}' does not match standard UPI handle structure.",
                })
                score += 15

        elif lower.startswith(("http://", "https://", "www.", "javascript:", "file:")):
            payload_type = "url"
            url_res = URLAnalysisService(db=None)._analyze(
                URLAnalyzeRequest(url=decoded_payload, context_note=context_note, save_to_history=False)
            )
            parsed_fields = {
                "hostname": url_res.hostname,
                "is_https": url_res.is_https,
                "is_shortener": url_res.is_shortener,
                "ssrf_blocked": url_res.ssrf_blocked,
            }
            score = url_res.risk_score
            indicators = [ind.model_dump() for ind in url_res.detected_indicators]
        else:
            payload_type = "text"
            parsed_fields = {"raw_length": len(decoded_payload)}
            if re.search(r"\b(otp|pin|password|kyc|http|bit\.ly)\b", lower):
                indicators.append({
                    "code": "SUSPICIOUS_QR_TEXT",
                    "title": "QR text references sensitive or phishing keywords",
                    "severity": "medium",
                    "detail": "Inspect decoded text carefully before acting.",
                })
                score += 40

        score = max(0, min(100, score))
        risk_category = (
            "HIGH RISK"
            if score >= 60
            else "SUSPICIOUS INDICATORS FOUND"
            if score >= 25 or indicators
            else "NO KNOWN RED FLAGS YET — STAY CAUTIOUS"
        )
        evidence_strength = "strong" if score >= 60 else ("moderate" if indicators else "weak")
        confidence = 0.90 if score >= 60 else (0.76 if indicators else 0.62)

        explanation = (
            " ".join(f"{i['title']}: {i['detail']}" for i in indicators[:3])
            if indicators
            else "Decoded QR content did not match known payment-lure or phishing patterns. Verify the recipient before proceeding."
        )
        recommended_actions = [
            "Confirm the payee name and amount inside your official UPI app before authorizing anything.",
            "Remember: receiving money via UPI never requires scanning a QR code or entering your UPI PIN.",
        ]
        actions_to_avoid = [
            "Do not enter your UPI PIN if you expect to receive money.",
            "Do not open shortened or unfamiliar URLs decoded from unsolicited QR codes.",
        ]
        limitations = [
            "SafeSphere AI never initiates payments, cannot block third-party payment apps, and cannot verify real-world merchant ownership without authorized bank APIs.",
        ]

        scan_id = None
        saved = False
        now = datetime.now(timezone.utc)
        if save_to_history and user is not None and self.db is not None:
            row = QRScan(
                user_id=user.id,
                decoded_payload=decoded_payload,
                payload_type=payload_type,
                parsed_fields=parsed_fields,
                risk_category=risk_category,
                risk_score=score,
                confidence=confidence,
                evidence_strength=evidence_strength,
                indicators=indicators,
                explanation=explanation,
                recommendations={
                    "recommended_actions": recommended_actions,
                    "actions_to_avoid": actions_to_avoid,
                },
                limitations=limitations,
            )
            self.db.add(row)
            self.db.commit()
            self.db.refresh(row)
            scan_id = row.id
            saved = True
            now = row.created_at

        return QRAnalysisResponse(
            scan_id=scan_id,
            saved_to_history=saved,
            decoded_payload=decoded_payload,
            payload_type=payload_type,
            parsed_fields=parsed_fields,
            risk_category=risk_category,
            risk_score=score,
            confidence=confidence,
            evidence_strength=evidence_strength,
            indicators=indicators,
            explanation=explanation,
            recommended_actions=recommended_actions,
            actions_to_avoid=actions_to_avoid,
            limitations=limitations,
            analyzed_at=now,
        )

    def analyze_payment_screenshot(
        self,
        filename: str,
        raw_bytes: bytes,
        claimed_amount: str | None = None,
        utr_number: str | None = None,
        visible_text: str | None = None,
        user: User | None = None,
        save_to_history: bool = False,
    ) -> PaymentScreenshotResponse:
        if len(raw_bytes) > 6 * 1024 * 1024:
            raise ValidationAppError("Screenshot exceeds 6 MB maximum size.")
        try:
            img = Image.open(io.BytesIO(raw_bytes))
            img.load()
        except Exception as exc:
            raise ValidationAppError("Uploaded file is not a valid PNG/JPEG/WEBP image.") from exc

        if (img.format or "").upper() not in {"PNG", "JPEG", "JPG", "WEBP"}:
            raise ValidationAppError("Only PNG, JPEG, or WEBP screenshot images are supported.")

        sha256_hex = hashlib.sha256(raw_bytes).hexdigest()
        width, height = img.size
        exif_data: dict[str, str] = {}
        raw_exif = img.getexif()
        for tag_id, val in raw_exif.items():
            tag_name = ExifTags.TAGS.get(tag_id, str(tag_id))
            if tag_name in {"Software", "Make", "Model", "DateTime", "DateTimeOriginal"}:
                exif_data[tag_name] = str(val)[:120]

        indicators: list[dict] = []
        score = 20  # Screenshots alone never prove settlement

        software = exif_data.get("Software", "").lower()
        if any(editor in software for editor in EDITING_SOFTWARE_MARKERS):
            indicators.append({
                "code": "IMAGE_EDITOR_METADATA",
                "title": f"Image metadata indicates editing software ({exif_data.get('Software')})",
                "severity": "high",
                "detail": "Genuine phone payment screenshots normally originate from the device OS/app, not graphic editors.",
            })
            score += 48

        if width < 250 or height < 300:
            indicators.append({
                "code": "LOW_RESOLUTION_CROP",
                "title": "Unusually small or heavily cropped screenshot dimensions",
                "severity": "medium",
                "detail": f"Dimensions {width}x{height}px may obscure status headers or app chrome.",
            })
            score += 18

        cleaned_utr = (utr_number or "").strip()
        if cleaned_utr:
            if not re.fullmatch(r"[A-Za-z0-9]{10,24}", cleaned_utr):
                indicators.append({
                    "code": "INVALID_UTR_FORMAT",
                    "title": "UTR / Reference ID does not match standard banking formats",
                    "severity": "high",
                    "detail": "Standard UPI UTRs are 12 digits and IMPS/NEFT references are 10–22 alphanumeric characters.",
                })
                score += 36
            elif visible_text and cleaned_utr not in visible_text:
                indicators.append({
                    "code": "UTR_TEXT_MISMATCH",
                    "title": "Entered UTR does not match visible receipt text",
                    "severity": "high",
                    "detail": "Discrepancy between claimed UTR and receipt text.",
                })
                score += 35

        if visible_text and claimed_amount:
            numeric_amt = re.sub(r"[^\d.]", "", claimed_amount)
            if numeric_amt and numeric_amt not in visible_text.replace(",", ""):
                indicators.append({
                    "code": "AMOUNT_MISMATCH",
                    "title": "Claimed amount not found in visible screenshot details",
                    "severity": "high",
                    "detail": f"Claimed amount '{claimed_amount}' mismatches visible text.",
                })
                score += 35

        if visible_text and re.search(r"\b(pending|processing|scheduled|failed|on hold|pay fee to unlock)\b", visible_text.lower()):
            indicators.append({
                "code": "NON_COMPLETED_PAYMENT_STATUS",
                "title": "Receipt text shows pending, failed, or conditional status",
                "severity": "high",
                "detail": "Scammers send 'pending/processing' screens or ask for fees to 'release' funds.",
            })
            score += 38

        score = max(0, min(100, score))
        risk_category = (
            "HIGH RISK"
            if score >= 60
            else "SUSPICIOUS INDICATORS FOUND"
            if score >= 30 or indicators
            else "NO KNOWN RED FLAGS YET — STAY CAUTIOUS"
        )
        confidence = 0.84 if indicators else 0.58

        explanation = (
            " ".join(f"{i['title']}: {i['detail']}" for i in indicators[:3])
            if indicators
            else "No image-editor EXIF markers or format inconsistencies were detected. However, forged screenshots can look pixel-identical to genuine receipts—always verify funds directly in your bank statement or UPI app."
        )
        recommended_actions = [
            "Open your own bank app or UPI transaction history and confirm the actual credit balance before releasing goods or services.",
            "Do not ship products or return 'excess' funds based solely on an image sent on WhatsApp.",
        ]
        limitations = [
            "A screenshot NEVER proves money was transferred. Fraudsters routinely edit receipts or strip metadata.",
            "SafeSphere AI cannot query your bank or NPCI/UPI ledger to verify transaction settlement.",
        ]

        image_metadata = {
            "format": img.format,
            "width": width,
            "height": height,
            "exif": exif_data,
        }
        extracted_details = {
            "claimed_amount": claimed_amount,
            "utr_number": cleaned_utr or None,
            "utr_candidates_in_text": UTR_12_DIGIT_RE.findall(visible_text or ""),
        }

        analysis_id = None
        saved = False
        now = datetime.now(timezone.utc)
        if save_to_history and user is not None and self.db is not None:
            row = PaymentScreenshotAnalysis(
                user_id=user.id,
                filename=filename[:255],
                file_sha256=sha256_hex,
                image_metadata=image_metadata,
                extracted_details=extracted_details,
                risk_category=risk_category,
                risk_score=score,
                confidence=confidence,
                indicators=indicators,
                explanation=explanation,
                limitations=limitations,
            )
            self.db.add(row)
            self.db.commit()
            self.db.refresh(row)
            analysis_id = row.id
            saved = True
            now = row.created_at

        return PaymentScreenshotResponse(
            analysis_id=analysis_id,
            saved_to_history=saved,
            filename=filename[:255],
            file_sha256=sha256_hex,
            image_metadata=image_metadata,
            extracted_details=extracted_details,
            risk_category=risk_category,
            risk_score=score,
            confidence=confidence,
            indicators=indicators,
            explanation=explanation,
            recommended_actions=recommended_actions,
            limitations=limitations,
            analyzed_at=now,
        )
