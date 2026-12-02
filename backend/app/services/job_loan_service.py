"""Fake Job & Recruitment Intelligence + Loan & Financial Offer Intelligence (Modules 08 & 09)."""

from datetime import datetime, timezone
import re

from sqlalchemy.orm import Session

from app.models.analyzers import JobAnalysis, LoanAnalysis
from app.models.user import User
from app.schemas.analyzers import JobAnalyzeRequest, JobLoanAnalysisResponse, LoanAnalyzeRequest
from app.services.rule_engine import analyze_with_rules

FREE_EMAIL_PROVIDERS = {"gmail.com", "yahoo.com", "hotmail.com", "outlook.com", "rediffmail.com", "proton.me"}


class JobLoanService:
    """Evaluates job/internship offers and loan/financial offers for advance-fee and impersonation risks."""

    def __init__(self, db: Session | None = None) -> None:
        self.db = db

    def analyze_job(
        self,
        payload: JobAnalyzeRequest,
        user: User | None = None,
    ) -> JobLoanAnalysisResponse:
        rule_res = analyze_with_rules(
            payload.offer_text,
            category="Job Offer",
            sender_information=payload.recruiter_email,
        )
        indicators = [ind.model_dump() for ind in rule_res.indicators]
        score = rule_res.rule_score
        lower = payload.offer_text.lower()

        if payload.recruiter_email and "@" in payload.recruiter_email:
            domain = payload.recruiter_email.split("@", 1)[1].strip().lower()
            if domain in FREE_EMAIL_PROVIDERS:
                indicators.append({
                    "code": "FREE_EMAIL_RECRUITER",
                    "title": f"Recruiter uses free email domain (@{domain})",
                    "severity": "medium",
                    "description": "Established companies generally communicate from their official corporate domain.",
                })
                score += 20

        if re.search(r"\b(aadhaar|pan|bank passbook|cancelled cheque|selfie with id)\b", lower) and re.search(
            r"\b(before interview|immediate|telegram|whatsapp)\b", lower
        ):
            indicators.append({
                "code": "EARLY_SENSITIVE_ID_HARVEST",
                "title": "Requests sensitive identity/bank documents over informal chat before formal onboarding",
                "severity": "high",
                "description": "Share PAN/Aadhaar only via verified HR portals after formal offer verification.",
            })
            score += 28

        score = max(0, min(100, score))
        risk_category = (
            "HIGH RISK"
            if score >= 60
            else "SUSPICIOUS INDICATORS FOUND"
            if score >= 25 or indicators
            else "NO KNOWN RED FLAGS YET — STAY CAUTIOUS"
        )
        explanation = (
            " ".join(f"{i['title']}: {i.get('description', '')}" for i in indicators[:3])
            if indicators
            else "No obvious fee-based or task-scam patterns matched. Still verify the recruiter independently on the company's official careers page."
        )
        checklist = [
            "Search the company's official website independently and verify the job listing exists there.",
            "Confirm the recruiter's email domain matches the official corporate domain.",
            "Never pay registration, interview, training, or laptop deposit fees to secure employment.",
        ]
        limitations = [
            "ScamShield AI cannot conclusively declare a company fraudulent from weak signals alone; verify via official corporate channels and MCA/CIN records.",
        ]

        analysis_id = None
        saved = False
        now = datetime.now(timezone.utc)
        if payload.save_to_history and user is not None and self.db is not None:
            row = JobAnalysis(
                user_id=user.id,
                company_name=payload.company_name,
                recruiter_email=payload.recruiter_email,
                website=payload.website,
                offer_text=payload.offer_text,
                risk_category=risk_category,
                risk_score=score,
                indicators=indicators,
                explanation=explanation,
                verification_checklist=checklist,
            )
            self.db.add(row)
            self.db.commit()
            self.db.refresh(row)
            analysis_id = row.id
            saved = True
            now = row.created_at

        return JobLoanAnalysisResponse(
            analysis_id=analysis_id,
            saved_to_history=saved,
            risk_category=risk_category,
            risk_score=score,
            indicators=indicators,
            explanation=explanation,
            verification_checklist=checklist,
            limitations=limitations,
            analyzed_at=now,
        )

    def analyze_loan(
        self,
        payload: LoanAnalyzeRequest,
        user: User | None = None,
    ) -> JobLoanAnalysisResponse:
        rule_res = analyze_with_rules(payload.offer_text, category="Investment Message")
        indicators = [ind.model_dump() for ind in rule_res.indicators]
        score = rule_res.rule_score
        lower = payload.offer_text.lower()

        if re.search(r"\b(processing fee|file charge|gst charge|insurance fee|advance emi|noc fee)\b", lower) and re.search(
            r"\b(pay|transfer|send|deposit|upi|before disbursal)\b", lower
        ):
            indicators.append({
                "code": "ADVANCE_LOAN_FEE",
                "title": "Demands upfront fee before loan disbursal",
                "severity": "high",
                "description": "RBI-regulated lenders deduct applicable processing charges from sanctioned proceeds rather than asking for personal UPI transfers upfront.",
            })
            score += 42

        if re.search(r"\b(contacts permission|gallery access|install apk|whatsapp approval|no cibil|zero documents)\b", lower):
            indicators.append({
                "code": "PREDATORY_LOAN_APP_SIGNAL",
                "title": "Signs of predatory instant-loan app (APK sideload, contact harvesting, or no-check claims)",
                "severity": "high",
                "description": "Unverified loan apps often harvest contacts/photos to extort borrowers.",
            })
            score += 36

        score = max(0, min(100, score))
        risk_category = (
            "HIGH RISK"
            if score >= 60
            else "SUSPICIOUS INDICATORS FOUND"
            if score >= 25 or indicators
            else "NO KNOWN RED FLAGS YET — STAY CAUTIOUS"
        )
        explanation = (
            " ".join(f"{i['title']}: {i.get('description', '')}" for i in indicators[:3])
            if indicators
            else "No upfront-fee or predatory-app markers were matched. Confirm the lender's RBI NBFC/bank registration before applying."
        )
        checklist = [
            "Verify the lender or lending partner on the official RBI NBFC/Bank registry.",
            "Never pay upfront processing/GST fees via personal UPI or QR codes before loan disbursement.",
            "Only install financial apps from official app stores and review requested permissions.",
        ]
        limitations = [
            "ScamShield AI does not perform live credit-bureau checks or verify RBI regulatory status automatically.",
        ]

        analysis_id = None
        saved = False
        now = datetime.now(timezone.utc)
        if payload.save_to_history and user is not None and self.db is not None:
            row = LoanAnalysis(
                user_id=user.id,
                lender_name=payload.lender_name,
                app_or_website=payload.app_or_website,
                offer_text=payload.offer_text,
                risk_category=risk_category,
                risk_score=score,
                indicators=indicators,
                explanation=explanation,
                verification_checklist=checklist,
            )
            self.db.add(row)
            self.db.commit()
            self.db.refresh(row)
            analysis_id = row.id
            saved = True
            now = row.created_at

        return JobLoanAnalysisResponse(
            analysis_id=analysis_id,
            saved_to_history=saved,
            risk_category=risk_category,
            risk_score=score,
            indicators=indicators,
            explanation=explanation,
            verification_checklist=checklist,
            limitations=limitations,
            analyzed_at=now,
        )
