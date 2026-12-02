"""SSRF-safe URL & Website Threat Intelligence service (Module 04)."""

from datetime import datetime, timezone
import ipaddress
import re
import socket
from urllib.parse import urlparse
import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.rate_limiter import rate_limiter
from app.models.url_scan import URLScan
from app.models.user import User
from app.schemas.safety import (
    URLAnalysisResponse,
    URLAnalyzeRequest,
    URLHistoryItem,
    URLIndicator,
)
from app.services.notification_dispatcher import notify_high_risk_event
from app.services.rule_engine import BRAND_KEYWORDS, OFFICIAL_BRAND_DOMAINS, SHORTENER_DOMAINS, SUSPICIOUS_TLDS
from app.utils.exceptions import NotFoundError, RateLimitError

CLOUD_METADATA_HOSTS = {
    "169.254.169.254",
    "metadata.google.internal",
    "metadata.goog",
    "100.100.100.200",
}

DANGEROUS_EXTENSIONS = (".apk", ".exe", ".bat", ".cmd", ".msi", ".scr", ".ps1", ".vbs")
PHISHING_PATH_TOKENS = ("kyc", "verify", "login", "signin", "update", "refund", "claim", "otp", "pan", "aadhaar", "unblock")


def _is_restricted_ip(ip_str: str) -> str | None:
    try:
        ip_obj = ipaddress.ip_address(ip_str)
    except ValueError:
        return None
    if ip_obj.is_loopback:
        return f"Loopback address ({ip_str}) is blocked by SSRF policy."
    if ip_obj.is_private:
        return f"Private network IP ({ip_str}) is blocked by SSRF policy."
    if ip_obj.is_link_local:
        return f"Link-local/cloud metadata IP ({ip_str}) is blocked by SSRF policy."
    if ip_obj.is_multicast or ip_obj.is_reserved or ip_obj.is_unspecified:
        return f"Reserved or non-routable IP ({ip_str}) is blocked by SSRF policy."
    # CGNAT 100.64.0.0/10
    if isinstance(ip_obj, ipaddress.IPv4Address) and ip_obj in ipaddress.ip_network("100.64.0.0/10"):
        return f"Carrier-grade NAT IP ({ip_str}) is blocked by SSRF policy."
    return None


def check_ssrf_safety(parsed_url, check_dns: bool = False) -> tuple[bool, str | None]:
    """
    Validate scheme, hostname, and (when live fetching is enabled) resolved DNS records
    against SSRF restrictions.
    """
    scheme = (parsed_url.scheme or "").lower()
    if scheme not in {"http", "https"}:
        return True, f"Unsupported or unsafe scheme '{scheme}'. Only http and https are permitted."

    host = (parsed_url.hostname or "").lower().strip(".")
    if not host:
        return True, "URL does not contain a valid hostname."

    if host in {"localhost", "localhost.localdomain"} or host.endswith(".local") or host.endswith(".internal"):
        return True, f"Internal/local hostname '{host}' is blocked by SSRF protection."

    if host in CLOUD_METADATA_HOSTS:
        return True, f"Cloud metadata host '{host}' is blocked by SSRF protection."

    ip_reason = _is_restricted_ip(host)
    if ip_reason:
        return True, ip_reason

    if check_dns:
        try:
            infos = socket.getaddrinfo(host, None, proto=socket.IPPROTO_TCP)
            for info in infos:
                resolved_ip = info[4][0]
                reason = _is_restricted_ip(resolved_ip)
                if reason:
                    return True, f"Hostname '{host}' resolved to restricted IP: {reason}"
        except socket.gaierror:
            pass

    return False, None


class URLAnalysisService:
    """Performs SSRF-safe static & structural phishing analysis of submitted URLs."""

    def __init__(self, db: Session | None = None) -> None:
        self.db = db
        self.settings = get_settings()

    def analyze_guest(self, payload: URLAnalyzeRequest, client_ip: str) -> URLAnalysisResponse:
        allowed, retry_after = rate_limiter.check_and_consume(
            f"guest_url:{client_ip}",
            self.settings.GUEST_RATE_LIMIT_PER_MINUTE,
            60,
        )
        if not allowed:
            raise RateLimitError(
                "Guest URL analysis rate limit reached. Please wait or sign in.",
                retry_after=retry_after,
            )
        return self._analyze(payload)

    def analyze_for_user(self, payload: URLAnalyzeRequest, user: User) -> URLAnalysisResponse:
        result = self._analyze(payload)
        if payload.save_to_history and self.db is not None:
            record = URLScan(
                user_id=user.id,
                submitted_url=result.submitted_url,
                normalized_url=result.normalized_url,
                scheme=result.scheme,
                hostname=result.hostname,
                is_https=result.is_https,
                is_shortener=result.is_shortener,
                is_ip_host=result.is_ip_host,
                has_homograph_risk=result.has_homograph_risk,
                ssrf_blocked=result.ssrf_blocked,
                risk_category=result.risk_category,
                risk_score=result.risk_score,
                confidence=result.confidence,
                evidence_strength=result.evidence_strength,
                detected_indicators=[ind.model_dump() for ind in result.detected_indicators],
                explanation=result.explanation,
                recommendations={
                    "recommended_actions": result.recommended_actions,
                    "actions_to_avoid": result.actions_to_avoid,
                },
                limitations=result.limitations,
                analysis_method=result.analysis_method,
            )
            self.db.add(record)
            self.db.commit()
            self.db.refresh(record)
            result.scan_id = record.id
            result.saved_to_history = True
            result.analyzed_at = record.created_at
            notify_high_risk_event(
                db=self.db,
                user=user,
                tool_name=f"URL Safety Checker ({result.hostname})",
                risk_category=result.risk_category,
                summary=result.explanation,
                recommended_actions=result.recommended_actions,
            )
        return result

    def list_history(self, user: User, limit: int = 20, offset: int = 0) -> list[URLHistoryItem]:
        assert self.db is not None
        stmt = (
            select(URLScan)
            .where(URLScan.user_id == user.id)
            .order_by(URLScan.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        rows = self.db.execute(stmt).scalars().all()
        return [URLHistoryItem.model_validate(r) for r in rows]

    def delete_scan(self, scan_id: uuid.UUID, user: User) -> None:
        assert self.db is not None
        stmt = select(URLScan).where(URLScan.id == scan_id, URLScan.user_id == user.id)
        row = self.db.execute(stmt).scalar_one_or_none()
        if row is None:
            raise NotFoundError("URL scan record not found.")
        self.db.delete(row)
        self.db.commit()

    def _analyze(self, payload: URLAnalyzeRequest) -> URLAnalysisResponse:
        raw = payload.url.strip()
        has_explicit_scheme = bool(re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:", raw))
        normalized = raw if has_explicit_scheme else f"https://{raw}"
        parsed = urlparse(normalized)
        scheme = (parsed.scheme or "").lower()
        host = (parsed.hostname or "").lower()
        path_and_query = f"{parsed.path or ''}?{parsed.query or ''}".lower()
        has_homograph_risk = ("xn--" in host) or any(ord(ch) > 127 for ch in host)
        is_shortener = host in SHORTENER_DOMAINS

        ssrf_blocked, ssrf_reason = check_ssrf_safety(parsed, check_dns=False)
        indicators: list[URLIndicator] = []
        score = 0

        if ssrf_blocked:
            indicators.append(
                URLIndicator(
                    code="SSRF_RESTRICTED_TARGET",
                    title="Restricted or unsafe network target blocked",
                    severity="high",
                    detail=ssrf_reason or "URL points to a restricted local/private address.",
                )
            )
            return URLAnalysisResponse(
                submitted_url=raw,
                normalized_url=normalized,
                scheme=scheme or "unknown",
                hostname=host or "invalid",
                is_https=scheme == "https",
                is_shortener=is_shortener,
                is_ip_host=False,
                has_homograph_risk=has_homograph_risk,
                ssrf_blocked=True,
                ssrf_reason=ssrf_reason,
                risk_category="HIGH RISK",
                risk_score=95,
                confidence=0.95,
                evidence_strength="strong",
                detected_indicators=indicators,
                explanation=f"URL rejected by SSRF safety controls: {ssrf_reason}",
                recommended_actions=[
                    "Do not open links targeting internal, localhost, or non-standard URI schemes."
                ],
                actions_to_avoid=[
                    "Never follow links claiming to fix accounts via internal IP addresses or javascript:/file: URIs."
                ],
                limitations=[
                    "Live remote fetching was blocked by SSRF protections to safeguard infrastructure and users."
                ],
                analysis_method="static-safe",
                analyzed_at=datetime.now(timezone.utc),
            )

        is_https = scheme == "https"
        if not is_https:
            indicators.append(
                URLIndicator(
                    code="INSECURE_HTTP",
                    title="Unencrypted HTTP connection",
                    severity="medium",
                    detail="Uses plain HTTP instead of HTTPS; traffic can be intercepted or modified.",
                )
            )
            score += 18

        is_ip_host = False
        try:
            ipaddress.ip_address(host)
            is_ip_host = True
            indicators.append(
                URLIndicator(
                    code="RAW_IP_HOST",
                    title="Raw public IP address used instead of domain name",
                    severity="high",
                    detail="Legitimate banks and services rarely ask users to log in via raw IP URLs.",
                )
            )
            score += 38
        except ValueError:
            pass

        if is_shortener:
            indicators.append(
                URLIndicator(
                    code="URL_SHORTENER",
                    title="Shortened URL hides true destination",
                    severity="medium",
                    detail=f"Uses URL shortener '{host}', obscuring the final domain.",
                )
            )
            score += 28

        if has_homograph_risk:
            indicators.append(
                URLIndicator(
                    code="IDN_HOMOGRAPH_RISK",
                    title="Internationalized / Punycode lookalike domain risk",
                    severity="high",
                    detail="Contains non-ASCII or punycode ('xn--') labels often used to mimic trusted brands.",
                )
            )
            score += 36

        if "@" in (parsed.netloc or ""):
            indicators.append(
                URLIndicator(
                    code="USERINFO_OBFUSCATION",
                    title="'@' symbol in URL authority obscures destination",
                    severity="high",
                    detail="Attackers insert '@brand.com' before the real host to mislead users.",
                )
            )
            score += 35

        if any(host.endswith(tld) for tld in SUSPICIOUS_TLDS):
            indicators.append(
                URLIndicator(
                    code="HIGH_RISK_TLD",
                    title="High-abuse top-level domain",
                    severity="high",
                    detail=f"Domain '{host}' uses a TLD frequently associated with disposable phishing sites.",
                )
            )
            score += 30

        labels = [lbl for lbl in host.split(".") if lbl]
        if len(labels) >= 4:
            indicators.append(
                URLIndicator(
                    code="EXCESSIVE_SUBDOMAINS",
                    title="Deep subdomain nesting",
                    severity="medium",
                    detail=f"Hostname has {len(labels)} labels, a common technique to push the real domain out of view.",
                )
            )
            score += 18

        for brand in BRAND_KEYWORDS:
            if brand in host and host not in OFFICIAL_BRAND_DOMAINS and not any(
                host.endswith(f".{official}") for official in OFFICIAL_BRAND_DOMAINS
            ):
                indicators.append(
                    URLIndicator(
                        code="BRAND_IMPERSONATION",
                        title=f"Possible {brand.upper()} brand impersonation",
                        severity="high",
                        detail=f"Hostname '{host}' contains '{brand}' but is not an official {brand.upper()} domain.",
                    )
                )
                score += 40
                break

        if any(parsed.path.lower().endswith(ext) for ext in DANGEROUS_EXTENSIONS):
            indicators.append(
                URLIndicator(
                    code="EXECUTABLE_DOWNLOAD",
                    title="Direct executable or APK download link",
                    severity="high",
                    detail="Links directly to an installable/executable package (e.g., .apk or .exe).",
                )
            )
            score += 40

        if any(tok in path_and_query for tok in PHISHING_PATH_TOKENS) and host not in OFFICIAL_BRAND_DOMAINS:
            indicators.append(
                URLIndicator(
                    code="CREDENTIAL_PHISHING_PATH",
                    title="Credential/KYC/refund lure terms in URL path",
                    severity="medium",
                    detail="Path or query contains verification/login/refund keywords on a non-official domain.",
                )
            )
            score += 18

        if payload.context_note and re.search(r"\b(otp|kyc|block|prize|refund|urgent)\b", payload.context_note.lower()):
            score += 12

        score = max(0, min(100, score))
        high_count = sum(1 for ind in indicators if ind.severity == "high")

        if score >= 60 or high_count >= 2:
            risk_category = "HIGH RISK"
            evidence_strength = "strong"
            confidence = 0.89
        elif score >= 25 or indicators:
            risk_category = "SUSPICIOUS INDICATORS FOUND"
            evidence_strength = "moderate" if len(indicators) >= 2 else "weak"
            confidence = 0.74
        else:
            risk_category = "NO KNOWN RED FLAGS YET — STAY CAUTIOUS"
            evidence_strength = "none"
            confidence = 0.60

        explanation = (
            " ".join(f"{i.title}: {i.detail}" for i in indicators[:4])
            if indicators
            else f"Static inspection of '{host}' found no obvious structural phishing indicators. Still verify unexpected links before entering credentials."
        )

        recommended_actions = [
            "Navigate directly to official websites by typing the known address or using the official mobile app.",
            "Check the registered domain carefully (rightmost two labels before '/').",
        ]
        actions_to_avoid = [
            "Do not enter passwords, OTPs, card numbers, or UPI PINs on unverified links.",
            "Do not download or install APK files from SMS or messaging links.",
        ]
        limitations = [
            "Static structural analysis inspects URL syntax, domain patterns, and SSRF safety without executing remote web pages or bypassing third-party paywalls.",
            "No automated check can guarantee a URL is 100% safe, especially for newly registered domains.",
        ]

        return URLAnalysisResponse(
            submitted_url=raw,
            normalized_url=normalized,
            scheme=scheme,
            hostname=host,
            is_https=is_https,
            is_shortener=is_shortener,
            is_ip_host=is_ip_host,
            has_homograph_risk=has_homograph_risk,
            ssrf_blocked=False,
            ssrf_reason=None,
            risk_category=risk_category,
            risk_score=score,
            confidence=confidence,
            evidence_strength=evidence_strength,
            detected_indicators=indicators,
            explanation=explanation,
            recommended_actions=recommended_actions,
            actions_to_avoid=actions_to_avoid,
            limitations=limitations,
            analysis_method="static-safe",
            analyzed_at=datetime.now(timezone.utc),
        )
