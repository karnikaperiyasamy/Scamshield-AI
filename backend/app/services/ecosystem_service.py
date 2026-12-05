"""Services for Family Guardian, Education, Cyber Health, Community Intel, Notifications & Admin."""

from datetime import datetime, timezone
import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import check_database_health
from app.models.ecosystem import (
    AdminAuditLog,
    CommunityReport,
    EducationProgress,
    Notification,
    SecurityHealthChecklist,
    TrustedContact,
)
from app.models.user import User
from app.schemas.auth import EmailDeliveryStatus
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
from app.services.email_service import email_service
from app.services.notification_dispatcher import create_notification_and_email
from app.utils.exceptions import NotFoundError, ValidationAppError

EDUCATION_MODULES = [
    {
        "slug": "upi-qr-safety",
        "title": "UPI & QR Code Scams",
        "title_ta": "UPI & QR குறியீடு மோசடிகள்",
        "title_hi": "UPI और QR कोड स्कैम",
        "summary": "Why entering a UPI PIN always sends money out—never receives refunds or prizes.",
        "summary_ta": "UPI PIN உள்ளிடுவது எப்போதும் பணம் அனுப்ப மட்டுமே—பணம் பெற அல்ல.",
        "summary_hi": "UPI PIN डालने से पैसा हमेशा खाते से कटता है—रिफंड या इनाम पाने के लिए नहीं।",
        "questions": [
            {
                "prompt": "If a buyer asks you to scan a QR code and enter your UPI PIN to receive Rs 2,000, what happens?",
                "prompt_ta": "ரூ.2,000 பெற QR குறியீட்டை ஸ்கேன் செய்து UPI PIN போடச் சொன்னால் என்ன நடக்கும்?",
                "prompt_hi": "यदि कोई खरीदार Rs 2,000 पाने के लिए QR स्कैन कर UPI PIN डालने को कहे तो क्या होगा?",
                "options": ["Money is credited to you", "Money is debited from your account", "Only KYC updates"],
                "options_ta": ["உங்களுக்கு பணம் வரும்", "உங்கள் கணக்கிலிருந்து பணம் கழிக்கப்படும்", "KYC மட்டுமே புதுப்பிக்கப்படும்"],
                "options_hi": ["आपके खाते में पैसा आएगा", "आपके खाते से पैसा कट जाएगा", "केवल KYC अपडेट होगा"],
                "correct_index": 1,
            },
            {
                "prompt": "What do you share to safely receive a UPI transfer?",
                "prompt_ta": "UPI மூலம் பாதுகாப்பாக பணம் பெற எதைப் பகிர வேண்டும்?",
                "prompt_hi": "UPI से सुरक्षित रूप से पैसे पाने के लिए क्या साझा किया जाता है?",
                "options": ["Your UPI PIN", "Your OTP", "Your UPI ID or receive-only QR without PIN"],
                "options_ta": ["உங்கள் UPI PIN", "உங்கள் OTP", "உங்கள் UPI ID (PIN இல்லாமல்)"],
                "options_hi": ["आपका UPI PIN", "आपका OTP", "आपका UPI ID (बिना PIN डाले)"],
                "correct_index": 2,
            },
            {
                "prompt": "What should you do if a stranger sends a UPI 'Collect Request' promising a refund?",
                "prompt_ta": "தெரியாதவர் ரீஃபண்ட் தருவதாக UPI Collect Request அனுப்பினால் என்ன செய்ய வேண்டும்?",
                "prompt_hi": "अजनबी व्यक्ति रिफंड के नाम पर UPI Collect Request भेजे तो क्या करें?",
                "options": ["Approve with PIN", "Decline the request immediately", "Share debit card CVV"],
                "options_ta": ["PIN போட்டு ஏற்கவும்", "உடனே மறுக்கவும் (Decline)", "கார்டு CVV பகிரவும்"],
                "options_hi": ["PIN डालकर स्वीकार करें", "तुरंत अनुरोध अस्वीकार (Decline) करें", "CVV साझा करें"],
                "correct_index": 1,
            },
        ],
    },
    {
        "slug": "digital-arrest-awareness",
        "title": "Digital Arrest & Authority Impersonation",
        "title_ta": "டிஜிட்டல் கைது & அதிகாரி ஆள்மாறாட்டம்",
        "title_hi": "डिजिटल अरेस्ट और अधिकारी प्रतिरूपण",
        "summary": "Recognizing fake CBI, police, and customs video-call coercion scripts.",
        "summary_ta": "போலி CBI, போலீஸ் மற்றும் சுங்கத்துறை வீடியோ அழைப்பு மிரட்டல்களை அடையாளம் காணுதல்.",
        "summary_hi": "नकली CBI, पुलिस या कस्टम वीडियो-कॉल धमकी वाले स्कैम को पहचानना।",
        "questions": [
            {
                "prompt": "Do Indian police or CBI conduct 'digital arrests' over WhatsApp/Skype video calls?",
                "prompt_ta": "இந்திய போலீஸ் அல்லது CBI வாட்ஸ்அப் வீடியோ காலில் 'டிஜிட்டல் கைது' செய்வார்களா?",
                "prompt_hi": "क्या भारतीय पुलिस या CBI व्हाट्सएप वीडियो कॉल पर 'डिजिटल अरेस्ट' करती है?",
                "options": ["Yes, for parcel cases", "No, digital arrest is a scam tactic"],
                "options_ta": ["ஆம், பார்சல் வழக்குகளுக்கு", "இல்லை, டிஜிட்டல் கைது என்பது மோசடி"],
                "options_hi": ["हाँ, पार्सल मामलों में", "नहीं, डिजिटल अरेस्ट एक धोखाधड़ी है"],
                "correct_index": 1,
            },
            {
                "prompt": "If someone on video claims you must transfer money to an 'RBI verification account' to clear charges, what is true?",
                "prompt_ta": "வழக்கை முடிக்க 'RBI சரிபார்ப்பு கணக்கிற்கு' பணம் அனுப்பச் சொன்னால் உண்மை என்ன?",
                "prompt_hi": "यदि कोई वीडियो कॉल पर 'RBI वेरिफिकेशन अकाउंट' में पैसा भेजने को कहे तो क्या सच है?",
                "options": ["RBI holds personal bail funds", "It is an impersonation scam—disconnect and report 1930"],
                "options_ta": ["RBI பிணைப் பணம் வாங்கும்", "இது ஆள்மாறாட்ட மோசடி—அழைப்பைத் துண்டித்து 1930-க்கு புகார் செய்யவும்"],
                "options_hi": ["RBI जमानत राशि रखता है", "यह धोखाधड़ी है—कॉल काटें और 1930 पर रिपोर्ट करें"],
                "correct_index": 1,
            },
        ],
    },
    {
        "slug": "otp-phishing-jobs",
        "title": "OTP, Phishing & Fake Job Fees",
        "title_ta": "OTP, போலி இணைப்புகள் & வேலை மோசடி",
        "title_hi": "OTP, फिशिंग और नकली नौकरी फीस",
        "summary": "Spotting lookalike bank domains, remote-access apps, and recruitment fee traps.",
        "summary_ta": "போலி வங்கி இணைப்புகள், ஸ்கிரீன் ஷேர் ஆப்கள் மற்றும் வேலை கட்டண மோசடிகளைத் தவிர்த்தல்.",
        "summary_hi": "नकली बैंक लिंक, स्क्रीन-शेयरिंग ऐप और नौकरी रजिस्ट्रेशन फीस के जाल को पहचानना।",
        "questions": [
            {
                "prompt": "A recruiter emails from @gmail.com asking for Rs 999 registration fee before an interview. What should you do?",
                "prompt_ta": "நேர்காணலுக்கு முன் @gmail.com மூலம் ரூ.999 பதிவு கட்டணம் கேட்டால் என்ன செய்வது?",
                "prompt_hi": "यदि कोई रिक्रूटर @gmail.com से इंटरव्यू से पहले Rs 999 फीस मांगे तो क्या करें?",
                "options": ["Pay immediately", "Decline and verify on the company's official careers page"],
                "options_ta": ["உடனே பணம் செலுத்தவும்", "மறுத்து நிறுவனத்தின் அதிகாரப்பூர்வ இணையதளத்தில் சரிபார்க்கவும்"],
                "options_hi": ["तुरंत भुगतान करें", "मना करें और कंपनी की आधिकारिक करियर वेबसाइट पर जांचें"],
                "correct_index": 1,
            },
            {
                "prompt": "Why do scammers ask victims to install AnyDesk or TeamViewer QuickSupport?",
                "prompt_ta": "மோசடியாளர்கள் ஏன் AnyDesk அல்லது QuickSupport நிறுவச் சொல்கிறார்கள்?",
                "prompt_hi": "स्कैमर AnyDesk या QuickSupport इंस्टॉल करने को क्यों कहते हैं?",
                "options": ["To speed up phone battery", "To view your screen, capture OTPs, and hijack banking apps"],
                "options_ta": ["பேட்டரி வேகத்தைக் கூட்ட", "திரையைப் பார்த்து OTP மற்றும் வங்கி விவரங்களைத் திருட"],
                "options_hi": ["फोन की बैटरी तेज करने के लिए", "स्क्रीन देखकर OTP और बैंकिंग ऐप पर नियंत्रण पाने के लिए"],
                "correct_index": 1,
            },
        ],
    },
    {
        "slug": "loan-investment-fraud",
        "title": "Fake Loan Apps & Guaranteed Returns",
        "title_ta": "போலி கடன் ஆப் & முதலீட்டு மோசடி",
        "title_hi": "नकली लोन ऐप और गारंटीड रिटर्न स्कैम",
        "summary": "Identifying illegal instant-loan APKs, upfront processing fee tricks, and Ponzi groups.",
        "summary_ta": "சட்டவிரோத கடன் ஆப்கள், முன்பண கட்டணங்கள் மற்றும் போலி முதலீட்டு குழுக்களை அடையாளம் காணுதல்.",
        "summary_hi": "अवैध इंस्टेंट लोन APK, एडवांस प्रोसेसिंग फीस और नकली ट्रेडिंग ग्रुप को पहचानना।",
        "questions": [
            {
                "prompt": "A Telegram group promises '200% guaranteed risk-free stock/crypto returns in 7 days'. How should you treat this?",
                "prompt_ta": "7 நாட்களில் 200% உறுதியான லாபம் தருவதாக கூறும் டெலிகிராம் குழுவை எப்படி பார்க்க வேண்டும்?",
                "prompt_hi": "टेलीग्राम ग्रुप 7 दिन में 200% गारंटीड मुनाफा वादा करे तो इसे कैसे मानें?",
                "options": ["Safe SEBI investment", "High-risk fraud indicator; check SEBI registration first"],
                "options_ta": ["பாதுகாப்பான முதலீடு", "அதிக ஆபத்துள்ள மோசடி அறிகுறி; SEBI பதிவைச் சரிபார்க்கவும்"],
                "options_hi": ["सुरक्षित निवेश", "उच्च जोखिम वाला स्कैम संकेत; पहले SEBI पंजीकरण जांचें"],
                "correct_index": 1,
            },
            {
                "prompt": "An unknown lender asks for an upfront 'loan release GST fee' before sending approved funds. What is the safer choice?",
                "prompt_ta": "கடன் தொகை அனுப்பும் முன் 'GST கட்டணம்' செலுத்தச் சொன்னால் பாதுகாப்பான முடிவு எது?",
                "prompt_hi": "लोन भेजने से पहले कोई 'अग्रिम GST/प्रोसेसिंग फीस' मांगे तो सुरक्षित कदम क्या है?",
                "options": ["Pay the fee to unlock loan", "Refuse upfront fees and verify RBI NBFC registration"],
                "options_ta": ["கட்டணம் செலுத்தவும்", "முன்பணம் செலுத்த மறுத்து RBI பதிவைச் சரிபார்க்கவும்"],
                "options_hi": ["फीस भरें", "अग्रिम फीस देने से मना करें और RBI NBFC सूची जांचें"],
                "correct_index": 1,
            },
        ],
    },
    {
        "slug": "identity-sim-hygiene",
        "title": "Aadhaar, PAN & SIM-Swap Protection",
        "title_ta": "ஆதார், பான் & சிம் கார்டு பாதுகாப்பு",
        "title_hi": "आधार, पैन और सिम-स्वैप सुरक्षा",
        "summary": "Safeguarding KYC identity documents, locking biometrics, and spotting SIM deactivation lures.",
        "summary_ta": "ஆதார்/பான் ஆவணங்களைப் பாதுகாத்தல் மற்றும் சிம் துண்டிப்பு மிரட்டல்களைத் தவிர்த்தல்.",
        "summary_hi": "KYC दस्तावेज़ों की सुरक्षा, बायोमेट्रिक लॉक और सिम बंद होने की धमकी से बचाव।",
        "questions": [
            {
                "prompt": "Which safer version of Aadhaar can you share when verification is genuinely required?",
                "prompt_ta": "உண்மையான சரிபார்ப்பிற்கு எந்த பாதுகாப்பான ஆதார் பதிப்பைப் பயன்படுத்தலாம்?",
                "prompt_hi": "जरूरी सत्यापन के समय आधार का कौन-सा सुरक्षित रूप साझा करना चाहिए?",
                "options": ["Full Aadhaar + ATM PIN", "UIDAI Masked Aadhaar / Virtual ID (VID)"],
                "options_ta": ["முழு ஆதார் + PIN", "UIDAI Masked Aadhaar / Virtual ID (VID)"],
                "options_hi": ["पूरा आधार + ATM PIN", "UIDAI Masked Aadhaar / Virtual ID (VID)"],
                "correct_index": 1,
            },
            {
                "prompt": "An SMS claims your mobile SIM will be blocked in 2 hours unless you dial an unknown forwarding code (*21*...). Why is that dangerous?",
                "prompt_ta": "2 மணி நேரத்தில் சிம் முடக்கப்படும் எனக் கூறி *21* குறியீட்டை டயல் செய்யச் சொன்னால் ஆபத்து என்ன?",
                "prompt_hi": "SMS में सिम बंद होने की बात कहकर *21* कोड डायल करने को क्यों कहा जाता है?",
                "options": ["Improves 5G signal", "Forwards your incoming calls/OTPs to the attacker"],
                "options_ta": ["5G வேகத்தைக் கூட்டும்", "உங்கள் அழைப்புகள் மற்றும் OTP-களை மோசடியாளருக்கு அனுப்பும்"],
                "options_hi": ["5G नेटवर्क सुधरता है", "यह आपकी कॉल और OTP को धोखेबाज के नंबर पर फॉरवर्ड कर देता है"],
                "correct_index": 1,
            },
        ],
    },
    {
        "slug": "payment-receipts-business",
        "title": "Payment Screenshots & Merchant Safety",
        "title_ta": "போலி ரசீது & வணிகர் பாதுகாப்பு",
        "title_hi": "नकली पेमेंट स्क्रीनशॉट और व्यापारी सुरक्षा",
        "summary": "Why a payment screenshot alone never proves money arrived in your bank account.",
        "summary_ta": "பணம் வந்ததற்கான ஸ்கிரீன்ஷாட் மட்டும் வங்கியில் பணம் சேர்ந்ததை உறுதிப்படுத்தாது.",
        "summary_hi": "केवल पेमेंट स्क्रीनशॉट दिखाना बैंक खाते में पैसा आने का सबूत क्यों नहीं है।",
        "questions": [
            {
                "prompt": "A customer shows a 'Payment Successful' screenshot at your shop or online. How do you confirm the money actually arrived?",
                "prompt_ta": "வாடிக்கையாளர் 'Payment Successful' ஸ்கிரீன்ஷாட் காட்டினால் பணம் வந்ததை எப்படி உறுதி செய்வது?",
                "prompt_hi": "ग्राहक 'Payment Successful' स्क्रीनशॉट दिखाए तो पैसा आने की पुष्टि कैसे करें?",
                "options": ["Trust the screenshot", "Verify inside your own bank / UPI app transaction ledger"],
                "options_ta": ["ஸ்கிரீன்ஷாட்டை நம்பவும்", "உங்கள் சொந்த வங்கி / UPI செயலியில் வரவு பட்டியலைச் சரிபார்க்கவும்"],
                "options_hi": ["स्क्रीनशॉट पर भरोसा करें", "अपने बैंक या UPI ऐप में वास्तविक लेनदेन इतिहास जांचें"],
                "correct_index": 1,
            },
            {
                "prompt": "Your vendor emails from a slightly altered domain requesting urgent bank-account changes for invoice settlement. What should you do?",
                "prompt_ta": "உங்கள் சப்ளையர் பெயரில் போலியான மின்னஞ்சலில் வங்கிக் கணக்கை மாற்றச் சொன்னால் என்ன செய்ய வேண்டும்?",
                "prompt_hi": "यदि वेंडर के नाम से मिलते-जुलते ईमेल से बैंक खाता बदलने का अनुरोध आए तो क्या करें?",
                "options": ["Transfer immediately", "Call the vendor on a previously verified trusted phone number first"],
                "options_ta": ["உடனே பணம் அனுப்பவும்", "ஏற்கனவே தெரிந்த நம்பகமான தொலைபேசி எண்ணில் அழைத்து உறுதிப்படுத்தவும்"],
                "options_hi": ["तुरंत भुगतान करें", "पहले से सत्यापित आधिकारिक फोन नंबर पर कॉल करके पुष्टि करें"],
                "correct_index": 1,
            },
        ],
    },
]

HEALTH_CHECKLIST_ITEMS = [
    ("verify_email", "Verify your SafeSphere AI account email", "உங்கள் SafeSphere AI மின்னஞ்சலை சரிபார்க்கவும்", "अपना SafeSphere AI ईमेल सत्यापित करें", 20),
    ("mfa_enabled", "Enable 2FA/MFA on your primary email and banking apps", "முதன்மை மின்னஞ்சல் & வங்கி செயலிகளில் 2FA இயக்கவும்", "अपने ईमेल और बैंकिंग ऐप्स पर 2FA/MFA चालू करें", 25),
    ("unique_passwords", "Use unique, strong passwords for banking and email accounts", "வங்கி மற்றும் மின்னஞ்சலுக்கு தனித்துவமான வலுவான கடவுச்சொல் பயன்படுத்தவும்", "बैंकिंग और ईमेल खातों के लिए अलग और मजबूत पासवर्ड रखें", 20),
    ("upi_pin_hygiene", "Never reuse your phone unlock PIN as your UPI PIN", "மொபைல் லாக் பின் எண்ணை UPI PIN ஆகப் பயன்படுத்தாதீர்கள்", "अपने फोन लॉक पिन को कभी UPI PIN के रूप में उपयोग न करें", 15),
    ("disable_unknown_sources", "Keep 'Install unknown apps' disabled on Android devices", "ஆண்ட்ராய்டில் 'தெரியாத செயலிகளை நிறுவு' விருப்பத்தை முடக்கி வைக்கவும்", "Android फोन में 'Install unknown apps' विकल्प बंद रखें", 20),
]


class EcosystemService:
    def __init__(self, db: Session) -> None:
        self.db = db

    # --- Family Guardian ---
    def invite_contact(self, payload: TrustedContactCreateRequest, user: User) -> TrustedContactResponse:
        row = TrustedContact(
            user_id=user.id,
            contact_name=payload.contact_name.strip(),
            contact_email=payload.contact_email.lower(),
            relationship_label=payload.relationship_label.strip(),
            status="PENDING",
            share_high_risk_alerts=payload.share_high_risk_alerts,
            share_incident_summary=payload.share_incident_summary,
        )
        self.db.add(row)
        self.db.add(
            Notification(
                user_id=user.id,
                title="Trusted contact invitation created",
                body=f"Invitation prepared for {row.contact_name} ({row.contact_email}). Consent confirmation is required before sharing alerts.",
                category="family",
            )
        )
        self.db.commit()
        self.db.refresh(row)
        delivery_schema: EmailDeliveryStatus | None = None
        try:
            delivery = email_service.send_family_invitation_email(
                recipient=row.contact_email,
                contact_name=row.contact_name,
                inviter_name=user.full_name,
                relationship_label=row.relationship_label,
            )
            delivery_schema = EmailDeliveryStatus(
                delivered=delivery.delivered,
                mode=delivery.mode,
                detail=delivery.detail,
            )
        except Exception:
            delivery_schema = EmailDeliveryStatus(
                delivered=False,
                mode="error",
                detail="Saved trusted contact, but email notification could not be dispatched right now.",
            )
        resp = TrustedContactResponse.model_validate(row)
        resp.email_delivery = delivery_schema
        return resp

    def list_contacts(self, user: User) -> list[TrustedContactResponse]:
        rows = self.db.execute(
            select(TrustedContact).where(TrustedContact.user_id == user.id).order_by(TrustedContact.created_at.desc())
        ).scalars().all()
        return [TrustedContactResponse.model_validate(r) for r in rows]

    def update_contact_consent(self, contact_id: uuid.UUID, status: str, user: User) -> TrustedContactResponse:
        if status not in {"ACCEPTED", "REVOKED"}:
            raise ValidationAppError("Status must be ACCEPTED or REVOKED.")
        row = self.db.execute(
            select(TrustedContact).where(TrustedContact.id == contact_id, TrustedContact.user_id == user.id)
        ).scalar_one_or_none()
        if row is None:
            raise NotFoundError("Trusted contact not found.")
        row.status = status
        self.db.add(row)
        self.db.commit()
        self.db.refresh(row)
        try:
            email_service.send_notification_email(
                recipient=row.contact_email,
                full_name=row.contact_name,
                title=f"Trusted Contact Status Updated ({status})",
                message=(
                    f"Your trusted contact connection with {user.full_name} on SafeSphere AI "
                    f"has been updated to {status}."
                ),
            )
        except Exception:
            pass
        return TrustedContactResponse.model_validate(row)

    def delete_contact(self, contact_id: uuid.UUID, user: User) -> None:
        row = self.db.execute(
            select(TrustedContact).where(TrustedContact.id == contact_id, TrustedContact.user_id == user.id)
        ).scalar_one_or_none()
        if row is None:
            raise NotFoundError("Trusted contact not found.")
        self.db.delete(row)
        self.db.commit()

    # --- Education & Health Center ---
    def get_education_modules(self, user: User | None, lang: str = "en") -> dict:
        lang_code = lang if lang in {"en", "ta", "hi"} else "en"
        completed_map: dict[str, int] = {}
        if user is not None:
            rows = self.db.execute(
                select(EducationProgress).where(EducationProgress.user_id == user.id)
            ).scalars().all()
            completed_map = {r.module_slug: r.quiz_score for r in rows}
        localized_modules = []
        for mod in EDUCATION_MODULES:
            title = mod.get(f"title_{lang_code}") if lang_code != "en" else mod["title"]
            summary = mod.get(f"summary_{lang_code}") if lang_code != "en" else mod["summary"]
            questions = []
            for q in mod["questions"]:
                questions.append(
                    {
                        "prompt": q.get(f"prompt_{lang_code}") if lang_code != "en" else q["prompt"],
                        "options": q.get(f"options_{lang_code}") if lang_code != "en" else q["options"],
                        "correct_index": q["correct_index"],
                    }
                )
            localized_modules.append(
                {
                    "slug": mod["slug"],
                    "title": title or mod["title"],
                    "summary": summary or mod["summary"],
                    "questions": questions,
                    "completed": mod["slug"] in completed_map,
                    "last_score": completed_map.get(mod["slug"]),
                }
            )
        return {"modules": localized_modules}

    def submit_quiz(self, payload: QuizSubmitRequest, user: User) -> dict:
        mod = next((m for m in EDUCATION_MODULES if m["slug"] == payload.module_slug), None)
        if mod is None:
            raise NotFoundError("Education module not found.")
        questions = mod["questions"]
        correct = sum(
            1
            for idx, q in enumerate(questions)
            if idx < len(payload.answers) and payload.answers[idx] == q["correct_index"]
        )
        score = int(round((correct / max(1, len(questions))) * 100))
        existing = self.db.execute(
            select(EducationProgress).where(
                EducationProgress.user_id == user.id,
                EducationProgress.module_slug == payload.module_slug,
            )
        ).scalar_one_or_none()
        if existing:
            existing.quiz_score = max(existing.quiz_score, score)
            existing.completed = True
            existing.completed_at = datetime.now(timezone.utc)
            self.db.add(existing)
        else:
            self.db.add(
                EducationProgress(
                    user_id=user.id,
                    module_slug=payload.module_slug,
                    completed=True,
                    quiz_score=score,
                )
            )
        self.db.commit()
        return {"module_slug": payload.module_slug, "score": score, "correct": correct, "total": len(questions)}

    def get_health_center(self, user: User, lang: str = "en") -> dict:
        lang_code = lang if lang in {"en", "ta", "hi"} else "en"
        rows = self.db.execute(
            select(SecurityHealthChecklist).where(SecurityHealthChecklist.user_id == user.id)
        ).scalars().all()
        done_keys = {r.item_key for r in rows if r.is_completed}
        if user.is_email_verified:
            done_keys.add("verify_email")

        items = []
        earned = 0
        total_weight = sum(item[4] for item in HEALTH_CHECKLIST_ITEMS)
        for key, label_en, label_ta, label_hi, weight in HEALTH_CHECKLIST_ITEMS:
            checked = key in done_keys
            if checked:
                earned += weight
            label = label_ta if lang_code == "ta" else label_hi if lang_code == "hi" else label_en
            items.append({"key": key, "label": label, "weight": weight, "completed": checked})

        exp_map = {
            "en": "Calculated transparently from your completed checklist items and email verification status. Not a formal security audit.",
            "ta": "நீங்கள் முடித்த பாதுகாப்பு படிகள் மற்றும் மின்னஞ்சல் சரிபார்ப்பின் அடிப்படையில் கணக்கிடப்பட்டது.",
            "hi": "आपकी पूर्ण की गई सुरक्षा जांच सूची और ईमेल सत्यापन के आधार पर पारदर्शी रूप से गणना की गई।",
        }
        return {
            "score": int(round((earned / total_weight) * 100)),
            "explanation": exp_map[lang_code],
            "items": items,
        }

    def toggle_health_item(self, item_key: str, user: User, lang: str = "en") -> dict:
        valid_keys = {item[0] for item in HEALTH_CHECKLIST_ITEMS}
        if item_key not in valid_keys:
            raise NotFoundError("Checklist item not found.")
        row = self.db.execute(
            select(SecurityHealthChecklist).where(
                SecurityHealthChecklist.user_id == user.id,
                SecurityHealthChecklist.item_key == item_key,
            )
        ).scalar_one_or_none()
        if row is None:
            row = SecurityHealthChecklist(user_id=user.id, item_key=item_key, is_completed=True)
        else:
            row.is_completed = not row.is_completed
            row.updated_at = datetime.now(timezone.utc)
        self.db.add(row)
        self.db.commit()
        return self.get_health_center(user, lang=lang)

    # --- Community Threat Intelligence ---
    def submit_community_report(self, payload: CommunityReportCreateRequest, user: User) -> CommunityReportResponse:
        row = CommunityReport(
            reporter_user_id=user.id,
            scam_category=payload.scam_category.strip(),
            region=payload.region.strip(),
            pattern_summary=payload.pattern_summary.strip(),
            indicator_value=payload.indicator_value.strip() if payload.indicator_value else None,
            status="PENDING_REVIEW",
            confidence=0.5,
        )
        self.db.add(row)
        self.db.commit()
        self.db.refresh(row)
        create_notification_and_email(
            db=self.db,
            user=user,
            title="Community Threat Report Submitted",
            body=(
                f"Your community threat report ({row.scam_category} — {row.region}) "
                "was received and queued for analyst moderation review."
            ),
            category="community",
            send_email=True,
        )
        return CommunityReportResponse.model_validate(row)

    def list_validated_community_reports(self, region: str | None = None) -> list[CommunityReportResponse]:
        filters = [CommunityReport.status == "VALIDATED"]
        if region:
            filters.append(CommunityReport.region == region)
        rows = self.db.execute(
            select(CommunityReport).where(*filters).order_by(CommunityReport.created_at.desc()).limit(50)
        ).scalars().all()
        return [CommunityReportResponse.model_validate(r) for r in rows]

    # --- Notifications ---
    def list_notifications(self, user: User) -> list[NotificationResponse]:
        rows = self.db.execute(
            select(Notification).where(Notification.user_id == user.id).order_by(Notification.created_at.desc())
        ).scalars().all()
        return [NotificationResponse.model_validate(r) for r in rows]

    def mark_notification_read(self, notification_id: uuid.UUID, user: User) -> NotificationResponse:
        row = self.db.execute(
            select(Notification).where(Notification.id == notification_id, Notification.user_id == user.id)
        ).scalar_one_or_none()
        if row is None:
            raise NotFoundError("Notification not found.")
        row.is_read = True
        self.db.add(row)
        self.db.commit()
        self.db.refresh(row)
        return NotificationResponse.model_validate(row)

    # --- Admin ---
    def get_admin_overview(self) -> dict:
        settings = get_settings()
        total_users = int(self.db.execute(select(func.count()).select_from(User)).scalar() or 0)
        pending_reports = int(
            self.db.execute(
                select(func.count()).select_from(CommunityReport).where(CommunityReport.status == "PENDING_REVIEW")
            ).scalar()
            or 0
        )
        return {
            "database_ok": check_database_health(self.db),
            "ai_provider": settings.AI_PROVIDER,
            "email_mode": settings.EMAIL_MODE,
            "total_users": total_users,
            "pending_community_reports": pending_reports,
        }

    def admin_list_users(self, limit: int = 50, offset: int = 0) -> list[UserProfileResponse]:
        rows = self.db.execute(
            select(User).order_by(User.created_at.desc()).limit(limit).offset(offset)
        ).scalars().all()
        return [UserProfileResponse.model_validate(r) for r in rows]

    def admin_list_pending_reports(self) -> list[CommunityReportResponse]:
        rows = self.db.execute(
            select(CommunityReport).order_by(CommunityReport.created_at.desc()).limit(100)
        ).scalars().all()
        return [CommunityReportResponse.model_validate(r) for r in rows]

    def admin_moderate_report(
        self, report_id: uuid.UUID, payload: CommunityReportModerateRequest, admin_user: User
    ) -> CommunityReportResponse:
        row = self.db.get(CommunityReport, report_id)
        if row is None:
            raise NotFoundError("Community report not found.")
        row.status = payload.status
        row.review_note = payload.review_note
        row.confidence = payload.confidence
        row.reviewed_by_admin_id = admin_user.id
        self.db.add(row)
        self.db.add(
            AdminAuditLog(
                admin_user_id=admin_user.id,
                action=f"MODERATE_REPORT_{payload.status}",
                target_type="community_report",
                target_id=str(report_id),
                detail=payload.review_note or f"Set status to {payload.status}",
            )
        )
        self.db.commit()
        self.db.refresh(row)
        reporter = self.db.get(User, row.reporter_user_id)
        if reporter is not None:
            create_notification_and_email(
                db=self.db,
                user=reporter,
                title=f"Community Report {payload.status.title()}",
                body=(
                    f"Your community threat report ({row.scam_category} — {row.region}) "
                    f"was reviewed and marked {payload.status}."
                ),
                category="community",
                send_email=True,
            )
        return CommunityReportResponse.model_validate(row)

    def admin_list_audit_logs(self) -> list[AdminAuditLogResponse]:
        rows = self.db.execute(
            select(AdminAuditLog).order_by(AdminAuditLog.created_at.desc()).limit(100)
        ).scalars().all()
        return [AdminAuditLogResponse.model_validate(r) for r in rows]
