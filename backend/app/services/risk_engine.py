"""Universal Risk Assessment engine combining rule detections and optional AI semantic analysis."""

from datetime import datetime, timezone

from app.schemas.message import (
    AnalysisMethodType,
    DetectedIndicator,
    EvidenceStrengthType,
    MessageAnalysisResponse,
    RecommendationsBundle,
    RiskCategoryType,
)
from app.services.ai_service import AIAnalysisAttempt
from app.services.rule_engine import RULE_ENGINE_VERSION, RuleEngineResult

ENGINE_VERSION = f"module01-hybrid-{RULE_ENGINE_VERSION}"

ALWAYS_LIMITATIONS = [
    "No automated detector can guarantee a message is 100% safe. Always verify urgent financial or account requests through official apps or phone numbers.",
    "Scammers frequently adapt phrasing, use new domains, or move conversations to voice/video calls outside the analyzed text.",
]


def _compute_evidence_strength(
    indicators: list[DetectedIndicator],
    rule_result: RuleEngineResult,
    risk_score: int,
) -> EvidenceStrengthType:
    high_count = sum(1 for ind in indicators if ind.severity == "high")
    total_signals = len(indicators) + len(rule_result.url_warnings) + len(rule_result.sender_warnings)
    if high_count >= 2 or (high_count >= 1 and risk_score >= 65):
        return "strong"
    if total_signals >= 2 or risk_score >= 35:
        return "moderate"
    if total_signals == 1 or risk_score > 0:
        return "weak"
    return "none"


def _classify_risk(risk_score: int, indicators: list[DetectedIndicator]) -> RiskCategoryType:
    high_count = sum(1 for ind in indicators if ind.severity == "high")
    codes = {ind.code for ind in indicators}
    if risk_score >= 60 or high_count >= 2 or ("OTP_CREDENTIAL_THEFT" in codes and risk_score >= 55):
        return "HIGH RISK"
    if risk_score >= 25 or len(indicators) >= 1:
        return "SUSPICIOUS INDICATORS FOUND"
    return "NO KNOWN RED FLAGS YET — STAY CAUTIOUS"


def _build_recommendations(
    risk_category: RiskCategoryType,
    indicators: list[DetectedIndicator],
    has_urls: bool,
    ai_attempt: AIAnalysisAttempt | None = None,
) -> RecommendationsBundle:
    codes = {ind.code for ind in indicators}
    recommended: list[str] = []
    avoid: list[str] = []

    if ai_attempt and ai_attempt.succeeded and ai_attempt.output is not None:
        for action in ai_attempt.output.recommended_actions:
            cleaned = action.strip()
            if cleaned and cleaned not in recommended:
                recommended.append(cleaned)
        for item in ai_attempt.output.actions_to_avoid:
            cleaned = item.strip()
            if cleaned and cleaned not in avoid:
                avoid.append(cleaned)

    if risk_category == "HIGH RISK":
        helpline_tip = "Block and report the sender; in India, report cyber fraud immediately at 1930 or cybercrime.gov.in."
        if helpline_tip not in recommended:
            recommended.append(helpline_tip)
        if not recommended or len(recommended) < 2:
            recommended.insert(
                0,
                "Verify directly using the official app, bank helpline on the back of your card, or official government portal.",
            )
        if not avoid:
            avoid.append("Do not share OTPs, UPI PINs, ATM PINs, CVVs, or passwords under any circumstance.")
            avoid.append("Do not transfer money, scan QR codes, or approve UPI collect requests.")
    elif risk_category == "SUSPICIOUS INDICATORS FOUND":
        if not recommended:
            recommended.append(
                "Independently verify the sender's claim via an official channel before replying or clicking."
            )
            recommended.append(
                "Inspect the sender's email domain, phone number, and any link URLs carefully."
            )
        if not avoid:
            avoid.append("Do not act hastily due to countdowns, threats, or reward claims.")
            avoid.append("Do not pay upfront registration, verification, or customs fees.")
    else:
        if not recommended:
            recommended.append(
                "Even without known red flags, confirm unexpected requests for money, logins, or personal details through a trusted channel."
            )
        if not avoid:
            avoid.append("Never share sensitive credentials or install unknown remote-access apps.")

    if has_urls or "SUSPICIOUS_URL" in codes:
        url_tip = "Do not click unverified, shortened, or lookalike links or enter login details there."
        if url_tip not in avoid:
            avoid.append(url_tip)
    if "JOB_SCAM" in codes:
        job_tip = "Verify job/internship openings on the company's official careers page."
        if job_tip not in recommended:
            recommended.append(job_tip)
    if "INVESTMENT_LOAN_SCAM" in codes:
        fin_tip = "Check whether the platform is registered with SEBI/RBI before investing or borrowing."
        if fin_tip not in recommended:
            recommended.append(fin_tip)

    return RecommendationsBundle(recommended_actions=recommended[:6], actions_to_avoid=avoid[:6])


def _build_explanation(
    risk_category: RiskCategoryType,
    rule_result: RuleEngineResult,
    indicators: list[DetectedIndicator],
    ai_attempt: AIAnalysisAttempt,
    requested_language: str = "en",
) -> str:
    if ai_attempt.succeeded and ai_attempt.output is not None:
        base = ai_attempt.output.summary_explanation.strip()
        if rule_result.indicators and not any(
            ind.title.lower() in base.lower() for ind in rule_result.indicators[:2]
        ):
            rule_titles = "; ".join(ind.title for ind in rule_result.indicators[:3])
            return f"{base} Rule engine signals also matched: {rule_titles}."
        return base

    if rule_result.is_educational_context and risk_category != "HIGH RISK":
        if requested_language == "ta":
            return (
                "இது மோசடி போல் தெரியவில்லை — இது மோசடி விழிப்புணர்வு அல்லது எச்சரிக்கை செய்தியாக இருக்கலாம். "
                "எனினும், இணைப்புகள் அல்லது தொடர்புகளை கவனமாகச் சரிபார்க்கவும்."
            )
        if requested_language == "hi":
            return (
                "यह स्कैम जैसा नहीं लगता — यह जागरूकता या चेतावनी संदेश हो सकता है। "
                "फिर भी किसी भी लिंक या संपर्क नंबर की सावधानी से जांच करें।"
            )
        return (
            "This message does not look like a scam—it appears to be scam awareness or educational guidance. "
            "Review any attached links or contacts carefully before trusting."
        )

    if not indicators and not rule_result.url_warnings and not rule_result.sender_warnings:
        if rule_result.has_legit_otp_disclaimer:
            if requested_language == "ta":
                return (
                    "இந்தச் செய்தி மோசடி போல் தெரியவில்லை — இது உண்மையான வங்கி/OTP எச்சரிக்கையாக இருக்கலாம் "
                    "(OTP பகிர வேண்டாம் எனத் தெளிவாகக் கூறுகிறது). எனினும் 100% பாதுகாப்பு உத்தரவாதம் இல்லை."
                )
            if requested_language == "hi":
                return (
                    "यह संदेश स्कैम जैसा नहीं लगता — यह एक वास्तविक बैंक चेतावनी हो सकती है "
                    "(यह स्पष्ट रूप से OTP साझा न करने की सलाह देता है)। फिर भी 100% गारंटी संभव नहीं है।"
                )
            return (
                "This message does not look like a scam and appears consistent with a real OTP notification "
                "(it explicitly advises not sharing the OTP and shows no phishing patterns). "
                "However, automated analysis cannot prove authenticity—always confirm why the OTP was triggered."
            )
        if requested_language == "ta":
            return (
                "இந்தச் செய்தி மோசடி போல் தெரியவில்லை — இது உண்மையான செய்தியாக இருக்கலாம். "
                "தெரிந்த மோசடி அறிகுறிகள் எதுவும் இல்லை, எனினும் எதிர்பாராத பணக் கோரிக்கைகளை சுயமாக உறுதிப்படுத்தவும்."
            )
        if requested_language == "hi":
            return (
                "यह संदेश स्कैम जैसा नहीं लगता — यह एक वास्तविक संदेश हो सकता है। "
                "कोई ज्ञात धोखाधड़ी संकेत नहीं मिला है, फिर भी अप्रत्याशित भुगतान या लिंक की जांच जरूर करें।"
            )
        return (
            "This message does not look like a scam and may be a real/legitimate message. "
            "No known fraud indicators were matched, though automated analysis cannot prove authenticity—stay cautious with unexpected links or payments."
        )

    parts = [f"{ind.title}: {ind.description}" for ind in indicators[:4]]
    if rule_result.sender_warnings:
        parts.append(rule_result.sender_warnings[0].reason)
    if rule_result.url_warnings:
        parts.append(rule_result.url_warnings[0].reason)
    return " ".join(parts)


def build_risk_assessment(
    message_category: str,
    requested_language: str,
    detected_language: str,
    sender_information: str | None,
    rule_result: RuleEngineResult,
    ai_attempt: AIAnalysisAttempt,
) -> MessageAnalysisResponse:
    """Fuse deterministic rule signals and optional AI semantic output into a universal risk report."""
    merged_indicators = list(rule_result.indicators)
    merged_phrases = list(rule_result.highlighted_phrases)
    seen_codes = {ind.code for ind in merged_indicators}
    seen_phrases = {p.lower() for p in merged_phrases}

    if ai_attempt.succeeded and ai_attempt.output is not None:
        ai_out = ai_attempt.output
        for ind in ai_out.detected_indicators:
            if ind.code not in seen_codes:
                merged_indicators.append(ind)
                seen_codes.add(ind.code)
        for phrase in ai_out.suspicious_phrases:
            cleaned = phrase.strip()
            if cleaned and cleaned.lower() not in seen_phrases:
                merged_phrases.append(cleaned)
                seen_phrases.add(cleaned.lower())

        # Weighted fusion: rules catch explicit patterns reliably; AI captures subtle social engineering
        fused_score = int(round(max(rule_result.rule_score, 0.45 * rule_result.rule_score + 0.55 * ai_out.semantic_risk_score)))
        if ai_out.is_educational_or_quoted and not any(i.code == "OTP_CREDENTIAL_THEFT" for i in rule_result.indicators):
            fused_score = min(fused_score, 35)
        risk_score = max(0, min(100, fused_score))
        analysis_method: AnalysisMethodType = "ai-assisted"
        confidence = round(min(0.98, max(0.35, (ai_out.confidence + min(0.95, 0.45 + 0.12 * len(merged_indicators))) / 2)), 2)
    else:
        risk_score = rule_result.rule_score
        analysis_method = "rule-based"
        if len(merged_indicators) >= 2:
            confidence = 0.88
        elif len(merged_indicators) == 1:
            confidence = 0.74
        else:
            confidence = 0.62

    risk_category = _classify_risk(risk_score, merged_indicators)
    evidence_strength = _compute_evidence_strength(merged_indicators, rule_result, risk_score)
    explanation = _build_explanation(
        risk_category, rule_result, merged_indicators, ai_attempt, requested_language=requested_language
    )
    recommendations = _build_recommendations(
        risk_category,
        merged_indicators,
        has_urls=bool(rule_result.url_warnings),
        ai_attempt=ai_attempt,
    )

    limitations = list(ALWAYS_LIMITATIONS)
    if analysis_method == "rule-based":
        limitations.append(
            f"Analyzed using the deterministic Python rule engine ({ai_attempt.status}); external AI semantic analysis was not active for this scan."
        )

    return MessageAnalysisResponse(
        scan_id=None,
        saved_to_history=False,
        message_category=message_category,
        requested_language=requested_language,
        detected_language=detected_language,
        sender_information=sender_information,
        risk_category=risk_category,
        risk_score=risk_score,
        confidence=confidence,
        evidence_strength=evidence_strength,
        detected_indicators=merged_indicators,
        highlighted_phrases=merged_phrases,
        explanation=explanation,
        sender_warnings=rule_result.sender_warnings,
        url_warnings=rule_result.url_warnings,
        recommendations=recommendations,
        limitations=limitations,
        analysis_method=analysis_method,
        detection_engine_version=ENGINE_VERSION,
        ai_provider_status=ai_attempt.status,
        analyzed_at=datetime.now(timezone.utc),
    )
