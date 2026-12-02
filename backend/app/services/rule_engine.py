"""Context-aware Python rule-based scam detection engine for Module 01."""

from dataclasses import dataclass, field
import re
from urllib.parse import urlparse

from app.schemas.message import DetectedIndicator, SenderWarning, UrlWarning

RULE_ENGINE_VERSION = "1.0.0"

URL_RE = re.compile(r"(https?://[^\s<>\"']+|www\.[^\s<>\"']+)", re.IGNORECASE)
IP_URL_RE = re.compile(r"^https?://\d{1,3}(?:\.\d{1,3}){3}(?::\d+)?(?:/|$)", re.IGNORECASE)
UPI_ID_RE = re.compile(r"\b[a-zA-Z0-9._-]{2,}@(okaxis|oksbi|okicici|okhdfcbank|ybl|ibl|axl|paytm|upi|apl|fbl)\b", re.IGNORECASE)
PHONE_RE = re.compile(r"(?:\+?91[\s-]?)?[6-9]\d{9}\b")
EMAIL_ADDR_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@([A-Za-z0-9.-]+\.[A-Za-z]{2,})\b")

SHORTENER_DOMAINS = {
    "bit.ly", "tinyurl.com", "t.co", "rb.gy", "is.gd", "cutt.ly",
    "shorturl.at", "ow.ly", "tiny.cc", "goo.gl", "rebrand.ly", "clk.im",
}

SUSPICIOUS_TLDS = {
    ".xyz", ".top", ".click", ".loan", ".buzz", ".tk", ".ml", ".ga", ".cf",
    ".gq", ".work", ".vip", ".icu", ".shop", ".online",
}

BRAND_KEYWORDS = (
    "sbi", "hdfc", "icici", "axis", "kotak", "pnb", "bob", "rbi",
    "paytm", "phonepe", "gpay", "bhim", "upi",
    "amazon", "flipkart", "fedex", "dhl", "bluedart", "indiapost",
    "epfo", "incometax", "aadhaar", "pan", "trai", "customs",
)

OFFICIAL_BRAND_DOMAINS = {
    "sbi.co.in", "onlinesbi.sbi", "hdfcbank.com", "icicibank.com", "axisbank.com",
    "kotak.com", "rbi.org.in", "paytm.com", "phonepe.com", "amazon.in", "amazon.com",
    "flipkart.com", "fedex.com", "dhl.com", "bluedart.com", "indiapost.gov.in",
    "incometax.gov.in", "uidai.gov.in", "trai.gov.in",
}

EDUCATIONAL_CONTEXT_PATTERNS = [
    re.compile(r"\b(beware of|scam alert|fraud alert|cyber\s*crime awareness|do not fall for|never share your otp|example of a (?:scam|phishing)|awareness message|how scammers|stay safe from)\b", re.IGNORECASE),
    re.compile(r"(மோசடி\s*எச்சரிக்கை|கவனமாக\s*இருங்கள்|விழிப்புணர்வு)", re.IGNORECASE),
    re.compile(r"(सावधान\s*रहें|धोखाधड़ी\s*से\s*बचें|जागरूकता|साइबर\s*क्राइम\s*हेल्पलाइन)", re.IGNORECASE),
]

LEGIT_NO_SHARE_OTP_RE = re.compile(
    r"\b(do not share|never share|don't share|mat bhejein|kisi ke saath share na karein|யாருடனும் பகிர வேண்டாம்)\b",
    re.IGNORECASE,
)


@dataclass
class RuleEngineResult:
    indicators: list[DetectedIndicator] = field(default_factory=list)
    highlighted_phrases: list[str] = field(default_factory=list)
    url_warnings: list[UrlWarning] = field(default_factory=list)
    sender_warnings: list[SenderWarning] = field(default_factory=list)
    rule_score: int = 0
    is_educational_context: bool = False
    has_legit_otp_disclaimer: bool = False


def _add_unique_phrase(target: list[str], phrase: str) -> None:
    cleaned = phrase.strip()
    if cleaned and cleaned.lower() not in {p.lower() for p in target}:
        target.append(cleaned)


def _match_patterns(text: str, patterns: list[re.Pattern]) -> list[str]:
    hits: list[str] = []
    for pat in patterns:
        for m in pat.finditer(text):
            _add_unique_phrase(hits, m.group(0))
    return hits


def analyze_with_rules(
    message: str,
    category: str,
    sender_information: str | None = None,
) -> RuleEngineResult:
    """Evaluate contextual scam patterns across English, Tamil, Hindi, and transliterated variants."""
    result = RuleEngineResult()
    text = message.strip()
    lowered = text.lower()

    result.is_educational_context = any(p.search(text) for p in EDUCATIONAL_CONTEXT_PATTERNS)
    result.has_legit_otp_disclaimer = bool(LEGIT_NO_SHARE_OTP_RE.search(text))

    # 1. OTP & Credential Theft (requires request/action intent, not "do not share OTP")
    otp_request_patterns = [
        re.compile(r"\b(?:share|send|enter|provide|tell|reply|submit|confirm|verify|update|give)\b.{0,35}\b(?:otp|upi\s*pin|atm\s*pin|mpin|pin|cvv|password|passcode|netbanking)\b", re.IGNORECASE),
        re.compile(r"\b(?:otp|upi\s*pin|atm\s*pin|mpin|cvv|password)\b.{0,30}\b(?:share|send|bhejo|bhejein|batao|bataiye|dijiye|anuppunga|kudunga|kodunga|sollunga|verify|required)\b", re.IGNORECASE),
        re.compile(r"(?:ओटीपी|पिन|पासवर्ड).{0,25}(?:बताएं|भेजें|शेयर करें|डालें)", re.IGNORECASE),
        re.compile(r"(?:ஓடிபி|OTP|பின்|PIN|கடவுச்சொல்).{0,25}(?:அனுப்பு|பகிர்|சொல்லு|கொடு)", re.IGNORECASE),
    ]
    otp_hits = _match_patterns(text, otp_request_patterns)
    # Suppress false positive when message explicitly tells the user NOT to share OTP and has no ask
    if otp_hits and result.has_legit_otp_disclaimer:
        # Only keep if there is also an explicit "click/call/send to" demand
        if not re.search(r"\b(reply with|send otp|enter your pin at|call this number)\b", lowered):
            otp_hits = []

    if otp_hits:
        result.indicators.append(
            DetectedIndicator(
                code="OTP_CREDENTIAL_THEFT",
                category="OTP & Credential Theft",
                title="Requests sensitive OTP, PIN, CVV, or password",
                severity="high",
                description=(
                    "Legitimate banks, UPI apps, and support teams never ask you to share "
                    "an OTP, UPI PIN, ATM PIN, CVV, or password via messages or calls."
                ),
                matched_evidence=otp_hits[:5],
            )
        )
        for h in otp_hits[:5]:
            _add_unique_phrase(result.highlighted_phrases, h)
        result.rule_score += 58

    # 2. Urgency, Threats & Intimidation (including Digital Arrest & KYC blocks)
    urgency_patterns = [
        re.compile(r"\b(?:account|kyc|sim|card|upi|pan|aadhaar)\b.{0,30}\b(?:blocked|suspended|deactivated|frozen|expired|closed|disconnected|terminated)\b", re.IGNORECASE),
        re.compile(r"\b(?:digital arrest|cyber\s*crime|cbi|ncb|ed\s+notice|police\s+case|arrest\s+warrant|legal\s+action|court\s+summons|customs\s+seized|parcel\s+seized|drugs\s+found)\b", re.IGNORECASE),
        re.compile(r"\b(?:within\s+\d+\s+(?:hours?|minutes?|hrs?)|immediately|urgent(?:ly)?|act\s+now|last\s+warning|final\s+notice|today\s+only)\b", re.IGNORECASE),
        re.compile(r"\b(?:khata\s+band|aapka\s+account\s+band|giraftar|kanooni\s+karwai|turant|abhi)\b", re.IGNORECASE),
        re.compile(r"(?:खाता\s*बंद|गिरफ्तार|कानूनी\s*कार्रवाई|केवाईसी\s*समाप्त|तुरंत)", re.IGNORECASE),
        re.compile(r"(?:கணக்கு\s*முடக்க|கைது|சட்ட\s*நடவடிக்கை|உடனடியாக|தடை\s*செய்யப்படும்)", re.IGNORECASE),
        re.compile(r"\b(?:ungal\s+account|kandippa|udane|thadai|mudakkappadum)\b", re.IGNORECASE),
    ]
    urgency_hits = _match_patterns(text, urgency_patterns)
    if urgency_hits:
        has_high_threat = any(
            re.search(r"arrest|warrant|cbi|police|seized|blocked|suspended|deactivated|band|giraftar|முடக்க|கைது", h, re.IGNORECASE)
            for h in urgency_hits
        )
        result.indicators.append(
            DetectedIndicator(
                code="URGENCY_INTIMIDATION",
                category="Urgency & Intimidation",
                title="High-pressure urgency or legal/account threat",
                severity="high" if has_high_threat else "medium",
                description=(
                    "Uses artificial deadlines, account-blocking threats, or fake law-enforcement "
                    "intimidation ('digital arrest' or parcel seizure) to force hasty action."
                ),
                matched_evidence=urgency_hits[:5],
            )
        )
        for h in urgency_hits[:5]:
            _add_unique_phrase(result.highlighted_phrases, h)
        result.rule_score += 28 if has_high_threat else 16

    # 3. Payment, Refund & Fee Scams
    payment_patterns = [
        re.compile(r"\b(?:enter\s+(?:your\s+)?(?:upi\s*)?pin\s+to\s+receive|scan\s+qr\s+to\s+(?:receive|get|claim)|accept\s+(?:collect|payment)\s+request\s+to\s+receive)\b", re.IGNORECASE),
        re.compile(r"\b(?:pay|transfer|send|deposit)\b.{0,30}\b(?:processing\s+fee|registration\s+fee|verification\s+fee|security\s+deposit|customs\s+fee|clearance\s+charge|refundable\s+deposit|gst\s+charge)\b", re.IGNORECASE),
        re.compile(r"\b(?:won|winner|lottery|prize|jackpot|lucky\s+draw|cashback|refund\s+pending|unclaimed\s+reward)\b.{0,40}\b(?:claim|pay|rs\.?|inr|₹|lakhs?|crores?|click|link)\b", re.IGNORECASE),
        re.compile(r"(?:रिफंड|प्रोसेसिंग\s*फीस|लॉटरी|इनाम|पैसे\s*भेजें|रुपये\s*जमा)", re.IGNORECASE),
        re.compile(r"(?:பணம்\s*அனுப்ப|பரிசு|லாட்டரி|கட்டணம்\s*செலுத்த|ரீஃபண்ட்)", re.IGNORECASE),
    ]
    payment_hits = _match_patterns(text, payment_patterns)
    upi_matches = [m.group(0) for m in UPI_ID_RE.finditer(text)]
    if upi_matches and re.search(r"\b(bank|support|refund|prize|kyc|fee|courier|customs|hr|job|verify)\b", lowered):
        payment_hits.extend(upi_matches)

    if payment_hits:
        result.indicators.append(
            DetectedIndicator(
                code="PAYMENT_SCAM",
                category="Payment & Refund Scam",
                title="Suspicious payment, fee, or UPI collection pattern",
                severity="high",
                description=(
                    "Receiving money never requires entering a UPI PIN, scanning a QR code, or paying "
                    "upfront processing/verification/customs fees."
                ),
                matched_evidence=payment_hits[:5],
            )
        )
        for h in payment_hits[:5]:
            _add_unique_phrase(result.highlighted_phrases, h)
        result.rule_score += 32

    # 4. Impersonation
    impersonation_patterns = [
        re.compile(r"\b(?:dear\s+customer|official\s+notice\s+from|calling\s+from|this\s+is\s+(?:inspector|officer|manager)|rbi\s+department|cyber\s+cell|customs\s+officer|hr\s+manager\s+from|support\s+team)\b", re.IGNORECASE),
        re.compile(r"\b(?:sbi|hdfc|icici|axis|rbi|fedex|dhl|bluedart|india\s*post|trai|income\s+tax|cbi|police)\b.{0,35}\b(?:team|officer|support|department|verification|desk|helpline)\b", re.IGNORECASE),
    ]
    impersonation_hits = _match_patterns(text, impersonation_patterns)
    if impersonation_hits:
        result.indicators.append(
            DetectedIndicator(
                code="IMPERSONATION",
                category="Authority / Brand Impersonation",
                title="Claims to represent a bank, courier, or government authority",
                severity="medium",
                description=(
                    "Messages invoking trusted banks, couriers, recruiters, or government agencies "
                    "must be verified directly via official websites or apps."
                ),
                matched_evidence=impersonation_hits[:4],
            )
        )
        for h in impersonation_hits[:4]:
            _add_unique_phrase(result.highlighted_phrases, h)
        result.rule_score += 14

    # 5. Job & Internship Scams
    job_patterns = [
        re.compile(r"\b(?:guaranteed\s+(?:job|placement|income)|earn\s+(?:rs\.?|₹|inr)?\s*\d[\d,]*\s*(?:per\s+day|daily|weekly)|work\s+from\s+home\s+(?:job|offer)|part[\s-]*time\s+(?:youtube|telegram|review|rating)\s+task|like\s+videos?\s+(?:and|&)\s+earn)\b", re.IGNORECASE),
        re.compile(r"\b(?:interview\s+fee|training\s+fee|offer\s+letter\s+fee|internship\s+registration\s+fee|laptop\s+deposit)\b", re.IGNORECASE),
        re.compile(r"(?:घर\s*बैठे\s*कमाएं|पक्की\s*नौकरी|रजिस्ट्रेशन\s*फीस)", re.IGNORECASE),
        re.compile(r"(?:வீட்டிலிருந்தே\s*சம்பாதிக்க|உறுதியான\s*வேலை|பதிவு\s*கட்டணம்)", re.IGNORECASE),
    ]
    job_hits = _match_patterns(text, job_patterns)
    if job_hits:
        result.indicators.append(
            DetectedIndicator(
                code="JOB_SCAM",
                category="Job & Internship Scam",
                title="Suspicious job/internship fee or unrealistic earnings promise",
                severity="high",
                description=(
                    "Genuine employers and internships do not charge registration, interview, "
                    "or training fees or promise high daily payouts for liking/reviewing tasks."
                ),
                matched_evidence=job_hits[:5],
            )
        )
        for h in job_hits[:5]:
            _add_unique_phrase(result.highlighted_phrases, h)
        result.rule_score += 34 + (16 if len(job_hits) >= 2 else 0)

    # 6. Investment & Loan Scams
    investment_patterns = [
        re.compile(r"\b(?:guaranteed\s+(?:returns?|profit)|risk[\s-]*free\s+(?:investment|trading|profit)|double\s+(?:your\s+)?money|100%\s+(?:profit|guaranteed)|crypto\s+vip\s+signal|instant\s+loan\s+without\s+(?:kyc|cibil|documents))\b", re.IGNORECASE),
        re.compile(r"\b(?:invest\s+(?:rs\.?|₹)?\s*\d[\d,]*\s*(?:and\s+)?get\s+(?:rs\.?|₹)?\s*\d[\d,]*|daily\s+profit\s+\d+%|assured\s+return)\b", re.IGNORECASE),
        re.compile(r"(?:पैसे\s*दोगुना|गारंटीड\s*रिटर्न|बिना\s*दस्तावेज\s*लोन)", re.IGNORECASE),
        re.compile(r"(?:இரட்டிப்பு\s*லாபம்|உத்தரவாத\s*வருமானம்|ஆதாரம்\s*இல்லாமல்\s*கடன்)", re.IGNORECASE),
    ]
    invest_hits = _match_patterns(text, investment_patterns)
    if invest_hits:
        result.indicators.append(
            DetectedIndicator(
                code="INVESTMENT_LOAN_SCAM",
                category="Investment / Loan Scam",
                title="Promises guaranteed, risk-free, or doubled returns / no-check loans",
                severity="high",
                description=(
                    "No legitimate financial product offers guaranteed risk-free high returns or "
                    "doubled money. Instant no-document loans often harvest fees or contacts."
                ),
                matched_evidence=invest_hits[:5],
            )
        )
        for h in invest_hits[:5]:
            _add_unique_phrase(result.highlighted_phrases, h)
        result.rule_score += 34 + (26 if len(invest_hits) >= 2 else 0)

    # 7. Phishing URLs & Domain Analysis
    found_urls = URL_RE.findall(text)
    for raw_url in found_urls[:10]:
        normalized_url = raw_url if raw_url.lower().startswith("http") else f"http://{raw_url}"
        parsed = urlparse(normalized_url)
        host = (parsed.hostname or "").lower()
        reasons: list[str] = []
        severity = "medium"

        if IP_URL_RE.match(normalized_url):
            reasons.append("Uses a raw IP address instead of a verified organization domain.")
            severity = "high"
        if host in SHORTENER_DOMAINS:
            reasons.append("Uses a URL shortener that hides the true destination website.")
            severity = "high" if any(b in lowered for b in BRAND_KEYWORDS) else "medium"
        if any(host.endswith(tld) for tld in SUSPICIOUS_TLDS):
            reasons.append("Uses a high-risk top-level domain frequently abused in phishing.")
            severity = "high"
        if "@" in raw_url:
            reasons.append("Contains '@' in the URL, which can obscure the real destination host.")
            severity = "high"

        for brand in BRAND_KEYWORDS:
            if brand in host and host not in OFFICIAL_BRAND_DOMAINS and not any(
                host.endswith(f".{official}") for official in OFFICIAL_BRAND_DOMAINS
            ):
                reasons.append(
                    f"Domain '{host}' references '{brand}' but is not an official {brand.upper()} domain."
                )
                severity = "high"
                break

        if not reasons and any(
            w in lowered for w in ("kyc", "verify", "login", "refund", "claim", "otp", "update")
        ) and host not in OFFICIAL_BRAND_DOMAINS:
            reasons.append(
                f"External link '{host}' appears alongside urgent verification, claim, or login language."
            )

        if reasons:
            result.url_warnings.append(
                UrlWarning(url=raw_url, reason=" ".join(reasons), severity=severity)
            )
            _add_unique_phrase(result.highlighted_phrases, raw_url)
            result.rule_score += 24 if severity == "high" else 14

    if result.url_warnings:
        result.indicators.append(
            DetectedIndicator(
                code="SUSPICIOUS_URL",
                category="Phishing / Suspicious Link",
                title="Contains suspicious, shortened, or lookalike URL(s)",
                severity="high" if any(u.severity == "high" for u in result.url_warnings) else "medium",
                description=(
                    "Inspect link domains carefully. Attackers use URL shorteners, lookalike brand "
                    "domains, and non-official TLDs to steal credentials or install malware."
                ),
                matched_evidence=[u.url for u in result.url_warnings[:4]],
            )
        )

    # 8. Sender Anomalies
    if sender_information:
        sender_lower = sender_information.lower()
        email_match = EMAIL_ADDR_RE.search(sender_information)
        if email_match:
            domain = email_match.group(1).lower()
            free_providers = {"gmail.com", "yahoo.com", "hotmail.com", "outlook.com", "rediffmail.com"}
            if domain in free_providers and (
                category in {"Bank Alert", "Delivery Notification", "Job Offer"}
                or any(b in lowered for b in BRAND_KEYWORDS)
            ):
                result.sender_warnings.append(
                    SenderWarning(
                        sender=sender_information,
                        reason=f"Claims institutional/official communication using a free '{domain}' email address.",
                        severity="high",
                    )
                )
                result.rule_score += 18
        elif PHONE_RE.fullmatch(sender_information.replace(" ", "")) and category == "Bank Alert":
            result.sender_warnings.append(
                SenderWarning(
                    sender=sender_information,
                    reason="Personal 10-digit mobile number used for an alleged bank alert instead of an official sender ID.",
                    severity="high",
                )
            )
            result.rule_score += 18

    # 9. Context calibration: avoid classifying educational/quoted awareness discussions as active scams
    if result.is_educational_context and not otp_hits and not payment_hits and not result.url_warnings:
        result.rule_score = min(result.rule_score, 22)
    elif result.is_educational_context:
        result.rule_score = max(10, int(result.rule_score * 0.45))

    result.rule_score = max(0, min(100, result.rule_score))
    return result
