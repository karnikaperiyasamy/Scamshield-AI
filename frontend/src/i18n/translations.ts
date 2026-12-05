export type UiLanguage = 'en' | 'ta' | 'hi';

export interface FeatureCopy {
  title: string;
  desc: string;
}

export interface TranslationBundle {
  brandName: string;
  tagline: string;
  nav: {
    home: string;
    messageSafety: string;
    beforeYouAct: string;
    linkSafety: string;
    moreTools: string;
    assistant: string;
    emergency: string;
    safetyCenter: string;
    dashboard: string;
    scamJourney: string;
    history: string;
    settings: string;
    login: string;
    createAccount: string;
    logout: string;
    guestMode: string;
  };
  offlineBanner: string;
  hero: {
    badge: string;
    headline: string;
    description: string;
    primaryCta: string;
    secondaryCta: string;
    tertiaryCta: string;
    workflowHeading: string;
    wf1Title: string;
    wf1Desc: string;
    wf2Title: string;
    wf2Desc: string;
    wf3Title: string;
    wf3Desc: string;
  };
  landing: {
    suiteEyebrow: string;
    suiteTitle: string;
    openTool: string;
    features: FeatureCopy[];
    howTitle: string;
    howSteps: FeatureCopy[];
    trustCards: FeatureCopy[];
  };
  scanner: {
    title: string;
    subtitle: string;
    categoryLabel: string;
    languageLabel: string;
    senderLabel: string;
    messageLabel: string;
    pasteBtn: string;
    analyzeBtn: string;
    analyzingBtn: string;
    clearBtn: string;
    offlineBadge: string;
    saveToHistoryLabel: string;
    savedSuccess: string;
    guestBadge: string;
    signedInBadge: string;
    privacyNote: string;
    checksHeading: string;
    checksBullets: string[];
  };
  report: {
    headingLabel: string;
    aiMethod: string;
    ruleMethod: string;
    languageLabel: string;
    riskScore: string;
    confidence: string;
    confidenceSub: string;
    evidenceStrength: string;
    indicatorsSuffix: string;
    explanationTitle: string;
    notScamCallout: string;
    submittedTitle: string;
    highlightedCount: string;
    indicatorsTitle: string;
    recommendedTitle: string;
    avoidTitle: string;
    limitationsTitle: string;
    copyBtn: string;
    copiedBtn: string;
    saveBtn: string;
    savedBtn: string;
    analyzeAnotherBtn: string;
    deleteBtn: string;
  };
  bya: {
    title: string;
    subtitle: string;
    askLabel: string;
    channelLabel: string;
    situationLabel: string;
    amountLabel: string;
    submitBtn: string;
    submittingBtn: string;
    adviceTitle: string;
    notToDoTitle: string;
    verifyTitle: string;
    scenarios: { value: string; label: string }[];
  };
  links: {
    title: string;
    subtitle: string;
    urlLabel: string;
    contextLabel: string;
    submitBtn: string;
    submittingBtn: string;
    recommendedTitle: string;
    avoidTitle: string;
  };
  analyzers: {
    title: string;
    subtitle: string;
    tabs: { id: 'qr' | 'screenshot' | 'job' | 'loan' | 'apk' | 'audio'; label: string }[];
    runBtn: string;
    runningBtn: string;
  };
  assistant: {
    title: string;
    subtitle: string;
    commonHeading: string;
    askLabel: string;
    placeholder: string;
    askBtn: string;
    askingBtn: string;
    emptyState: string;
    starterPrompts: string[];
    risksTitle: string;
    actionsTitle: string;
  };
  emergency: {
    title: string;
    subtitle: string;
    helplineTitle: string;
    helplineAction: string;
    selectScenario: string;
    openCaseTitle: string;
    createCaseBtn: string;
    downloadPdfBtn: string;
    scenarios: { value: string; label: string }[];
  };
  safetyCenter: {
    title: string;
    subtitle: string;
    lessonsTitle: string;
    takeQuizBtn: string;
    closeQuizBtn: string;
    submitQuizBtn: string;
    selectAllError: string;
    bestScore: string;
    healthTitle: string;
    familyTitle: string;
    familySubtitle: string;
    namePlaceholder: string;
    emailPlaceholder: string;
    relPlaceholder: string;
    inviteBtn: string;
    invitingBtn: string;
    acceptBtn: string;
    revokeBtn: string;
    removeBtn: string;
    communityTitle: string;
    communityEmpty: string;
    submitReportTitle: string;
    submitReportBtn: string;
  };
  dashboard: {
    welcomePrefix: string;
    subtitle: string;
    newScanBtn: string;
    emergencyBtn: string;
    savedScans: string;
    highRisk: string;
    incidents: string;
    recoveryCases: string;
    hygiene: string;
    quickToolsTitle: string;
    recentScansTitle: string;
    viewAll: string;
    noScansTitle: string;
    noScansDesc: string;
    firstScanLink: string;
    viewReport: string;
    notificationsTitle: string;
    unreadSuffix: string;
    noNotifications: string;
    markRead: string;
    personalGuidanceTitle: string;
  };
  auth: {
    loginTitle: string;
    registerTitle: string;
    signInBtn: string;
    createAccBtn: string;
    historyTitle: string;
    journeyTitle: string;
    profileTitle: string;
    settingsTitle: string;
  };
  risk: {
    high: string;
    suspicious: string;
    cautious: string;
  };
  footer: {
    aboutTitle: string;
    aboutDesc: string;
    toolsTitle: string;
    resourcesTitle: string;
    disclaimer: string;
  };
}

export const TRANSLATIONS: Record<UiLanguage, TranslationBundle> = {
  en: {
    brandName: 'SafeSphere AI',
    tagline: 'Think Smart. Stay Safe.',
    nav: {
      home: 'Home',
      messageSafety: 'Message Safety',
      beforeYouAct: 'Before You Act',
      linkSafety: 'Link Safety',
      moreTools: 'More Tools',
      assistant: 'AI Assistant',
      emergency: 'Emergency',
      safetyCenter: 'Safety Center',
      dashboard: 'Dashboard',
      scamJourney: 'Scam Journey',
      history: 'History',
      settings: 'Settings',
      login: 'Login',
      createAccount: 'Create Account',
      logout: 'Logout',
      guestMode: 'Guest Mode',
    },
    offlineBanner:
      'You are currently offline. Online AI analysis is unavailable—Message Safety uses local pattern checks only and displays cached emergency guidance.',
    hero: {
      badge: 'Digital Protection & Fraud-Prevention Ecosystem',
      headline: 'Think Smart. Stay Safe.',
      description:
        'SafeSphere AI is an intelligent digital safety and fraud-prevention platform that helps individuals, families, students, senior citizens and businesses identify digital threats, prevent scams, protect sensitive information and respond to cyber fraud.',
      primaryCta: 'Start Protecting Yourself',
      secondaryCta: 'Explore Protection',
      tertiaryCta: 'Before-You-Act Check',
      workflowHeading: 'Core Protection Workflows',
      wf1Title: 'Before-You-Act Safety Advisor',
      wf1Desc: 'Pause before scanning a QR to receive money, sharing your screen, or paying a fee.',
      wf2Title: 'AI Cybersecurity Assistant',
      wf2Desc: 'Ask plain questions about calls, threats, jobs, or recovery steps anytime.',
      wf3Title: 'Emergency Response (India 1930)',
      wf3Desc: 'Immediate containment steps, reporting guidance, and downloadable evidence reports.',
    },
    landing: {
      suiteEyebrow: 'Complete Digital Safety Suite',
      suiteTitle: 'Protection built around real everyday threats',
      openTool: 'Open tool →',
      features: [
        { title: 'AI Message Protection', desc: 'Context-aware checks across SMS, WhatsApp texts, emails, bank notices, and chats.' },
        { title: 'Link & Website Safety', desc: 'Detects lookalike banking domains, shortened links, and phishing patterns safely.' },
        { title: 'QR Code Protection', desc: 'Reveals hidden UPI payment destinations and links before you scan or enter a PIN.' },
        { title: 'UPI & Payment Safety', desc: 'Flags refund traps, collect-request tricks, and fake customer-support payment asks.' },
        { title: 'Fake Payment Detection', desc: 'Inspects uploaded payment screenshots for editing signs and inconsistencies.' },
        { title: 'Fake Job Detection', desc: 'Identifies upfront registration fees, task-payout scams, and unverified recruiter emails.' },
        { title: 'Malicious App Awareness', desc: 'Reviews suspicious Android APK files and high-risk permissions in plain language.' },
        { title: 'AI Voice Scam Awareness', desc: 'Evaluates call transcripts, digital arrest threats, and impersonation tactics.' },
        { title: 'Family Protection', desc: 'Consent-based trusted contacts receive high-risk warnings without reading private chats.' },
        { title: 'Emergency Cyber Help', desc: 'Immediate recovery checklists, evidence PDF reports, and India 1930 reporting links.' },
      ],
      howTitle: 'How SafeSphere AI Protects You',
      howSteps: [
        { title: '1. Identify Signals', desc: 'Spot suspicious urgency, impersonation, hidden fees, and unsafe links early.' },
        { title: '2. Understand Why', desc: 'Read plain-language explanations highlighting exact risky phrases and tactics.' },
        { title: '3. Act Safely', desc: 'Follow clear verification steps before sending money, OTPs, or documents.' },
        { title: '4. Connect Clues', desc: 'Link related messages, links, and numbers into one organized timeline.' },
        { title: '5. Recover Fast', desc: 'Access structured response checklists and India cyber helpline 1930 guidance.' },
      ],
      trustCards: [
        { title: 'Privacy-Conscious Analysis', desc: 'Guest checks are never permanently stored on our servers. You decide what stays in your account.' },
        { title: 'Contextual, Risk-Based Guidance', desc: 'Explains why something is risky—or appears genuine—without unnecessary fear.' },
        { title: 'English, Tamil & Hindi Ready', desc: 'Switch interface language end-to-end and analyze regional Indian scam patterns.' },
        { title: 'Honest Safety Boundaries', desc: 'Never claims 100% safety guarantees. Always guides independent verification.' },
      ],
    },
    scanner: {
      title: 'Message & Communication Safety',
      subtitle: 'Analyze suspicious SMS, WhatsApp messages, emails, bank alerts, delivery links, job offers, and payment requests.',
      categoryLabel: 'Message Category',
      languageLabel: 'Language',
      senderLabel: 'Sender Info (Optional)',
      messageLabel: 'Suspicious Message Content',
      pasteBtn: 'Paste Message',
      analyzeBtn: 'Analyze Message',
      analyzingBtn: 'Analyzing Message…',
      clearBtn: 'Clear',
      offlineBadge: 'Offline Local Check — Online AI Unavailable',
      saveToHistoryLabel: 'Save this analysis to my account scan history',
      savedSuccess: 'Analysis saved to your secure account scan history.',
      guestBadge: 'Guest Mode — Scans are NOT stored on our servers',
      signedInBadge: 'Signed in — Cloud History Available',
      privacyNote: 'Privacy: Submitted messages are treated strictly as untrusted data. Guest scans are never stored permanently.',
      checksHeading: 'What This Scanner Checks',
      checksBullets: [
        'Contextual intent, impersonation & manipulation tactics across Indian languages',
        'Suspicious OTP, UPI PIN, screen-share & remote-access asks',
        'Shortened or lookalike phishing URLs & payment demands',
        'Routine legitimate alerts are distinguished from active scams',
      ],
    },
    report: {
      headingLabel: 'Message Safety Assessment',
      aiMethod: 'Contextual AI Safety Analysis',
      ruleMethod: 'Pattern Safety Check',
      languageLabel: 'Language',
      riskScore: 'Risk Score',
      confidence: 'Assessment Confidence',
      confidenceSub: 'Separate from severity',
      evidenceStrength: 'Evidence Strength',
      indicatorsSuffix: 'signal(s) matched',
      explanationTitle: 'Plain-Language Explanation',
      notScamCallout: 'Does not look like a scam — this may be a real/legitimate message. Still verify unexpected money or OTP requests independently (no tool can guarantee 100% safety).',
      submittedTitle: 'Submitted Message & Highlighted Phrases',
      highlightedCount: 'highlighted',
      indicatorsTitle: 'Detected Signals',
      recommendedTitle: 'Recommended Safety Actions',
      avoidTitle: 'What You Should Avoid',
      limitationsTitle: 'Analysis Limitations',
      copyBtn: 'Copy Report',
      copiedBtn: 'Report Copied',
      saveBtn: 'Save Analysis',
      savedBtn: 'Saved',
      analyzeAnotherBtn: 'Analyze Another Message',
      deleteBtn: 'Delete Analysis',
    },
    bya: {
      title: 'Before-You-Act Safety Check',
      subtitle: 'Pause before paying, scanning a QR code, sharing your screen, or replying to urgent threats.',
      askLabel: 'What are you being asked to do?',
      channelLabel: 'Channel (Optional)',
      situationLabel: 'Describe the situation',
      amountLabel: 'Amount Involved (Optional)',
      submitBtn: 'Evaluate Before Acting',
      submittingBtn: 'Evaluating Safety…',
      adviceTitle: 'Immediate Safety Advice',
      notToDoTitle: 'What NOT to Do',
      verifyTitle: 'Safer Verification Steps',
      scenarios: [
        { value: 'payment_request', label: 'Someone is asking me to pay / verify via transfer' },
        { value: 'otp_or_pin', label: 'Someone asked for my OTP, UPI PIN, or CVV' },
        { value: 'digital_arrest', label: 'Caller claims Police / CBI / Customs / Digital Arrest' },
        { value: 'screen_share_or_app', label: 'Asked to screen-share or install an app (AnyDesk / APK)' },
        { value: 'qr_code', label: 'Asked to scan a QR code to receive money' },
        { value: 'job_offer', label: 'Job or internship asking for fees or task deposits' },
        { value: 'investment_or_loan', label: 'High-return investment or instant no-KYC loan' },
        { value: 'link_or_kyc', label: 'Urgent link to update KYC / PAN / bank account' },
        { value: 'identity_document', label: 'Asked to share Aadhaar, PAN, or KYC selfie' },
        { value: 'other', label: 'Other situation (Auto-detect)' },
      ],
    },
    links: {
      title: 'Safe Link & Website Checker',
      subtitle: 'Inspect suspicious links for lookalike brand domains, URL shorteners, homographs, APK downloads, and unsafe schemes without opening the site.',
      urlLabel: 'Suspicious URL',
      contextLabel: 'Context Note (Optional)',
      submitBtn: 'Inspect URL Safely',
      submittingBtn: 'Inspecting URL…',
      recommendedTitle: 'Recommended Actions',
      avoidTitle: 'What to Avoid',
    },
    analyzers: {
      title: 'Specialized Fraud Safety Analyzers',
      subtitle: 'Inspect QR payment requests, payment screenshots, job offers, loan apps, Android APKs, and digital arrest call scripts safely.',
      tabs: [
        { id: 'qr', label: 'QR & UPI' },
        { id: 'screenshot', label: 'Payment Screenshot' },
        { id: 'job', label: 'Job Scam' },
        { id: 'loan', label: 'Loan Scam' },
        { id: 'apk', label: 'APK Analyzer' },
        { id: 'audio', label: 'Call & Digital Arrest' },
      ],
      runBtn: 'Analyze Safely',
      runningBtn: 'Analyzing…',
    },
    assistant: {
      title: 'AI Cybersecurity Assistant',
      subtitle: 'Ask questions about suspicious calls, messages, UPI/QR payment requests, phishing links, or urgent fraud recovery steps.',
      commonHeading: 'Common Safety Questions',
      askLabel: 'Ask a Question',
      placeholder: 'Ask anything, e.g.: Someone called claiming my FedEx parcel has illegal items and demanded a video call...',
      askBtn: 'Ask Safety Assistant',
      askingBtn: 'Thinking…',
      emptyState: 'Describe any suspicious call, message, payment ask, or safety question to receive clear, tailored guidance.',
      starterPrompts: [
        'Someone says I am under digital arrest on WhatsApp video for a parcel. What should I do?',
        'A buyer sent a QR code and asked for my UPI PIN to credit Rs 2,500. Is that safe?',
        'I already shared an OTP by mistake. What immediate steps should I take in India?',
        'How do I verify whether an online job offer asking for a registration fee is fake?',
      ],
      risksTitle: 'Key Risks & Points',
      actionsTitle: 'Suggested Next Steps',
    },
    emergency: {
      title: 'Scam Emergency Response Center',
      subtitle: 'Immediate step-by-step containment, official India reporting channels, recovery checklists, and downloadable evidence summaries.',
      helplineTitle: 'India Financial Cyber Fraud Helpline',
      helplineAction: 'Call 1930 · cybercrime.gov.in',
      selectScenario: 'Select What Happened:',
      openCaseTitle: 'Open Recovery Case',
      createCaseBtn: 'Create Case & Checklist',
      downloadPdfBtn: 'Download Evidence PDF',
      scenarios: [
        { value: 'money_transferred', label: 'Money Transferred / UPI Paid' },
        { value: 'otp_shared', label: 'OTP or Banking Password Shared' },
        { value: 'remote_access_installed', label: 'Remote Access App Installed (AnyDesk/TeamViewer)' },
        { value: 'identity_document_shared', label: 'Aadhaar / PAN / Identity Document Shared' },
        { value: 'suspicious_bank_call', label: 'Suspicious Bank or Digital Arrest Call' },
      ],
    },
    safetyCenter: {
      title: 'Safety Center, Quizzes & Family Protection',
      subtitle: 'Interactive scam awareness quizzes, personal cybersecurity checklist, consent-based family guardian contacts, and moderated community trends.',
      lessonsTitle: 'Interactive Scam Awareness Quizzes',
      takeQuizBtn: 'Take Interactive Quiz',
      closeQuizBtn: 'Close Quiz',
      submitQuizBtn: 'Submit Answers',
      selectAllError: 'Please choose an option for every question before submitting.',
      bestScore: 'Best Quiz Score',
      healthTitle: 'Personal Cybersecurity Health',
      familyTitle: 'Family Guardian & Trusted Contacts',
      familySubtitle: 'Consent-based alerts only. SafeSphere AI never exposes raw private messages.',
      namePlaceholder: 'Trusted person name',
      emailPlaceholder: 'Trusted person email',
      relPlaceholder: 'Relationship (e.g. Parent)',
      inviteBtn: 'Send Trusted Contact Invite',
      invitingBtn: 'Sending Invitation…',
      acceptBtn: 'Mark Accepted',
      revokeBtn: 'Revoke',
      removeBtn: 'Remove',
      communityTitle: 'Validated Community Scam Trends',
      communityEmpty: 'No moderator-validated community reports published yet. Unverified submissions remain hidden until reviewed.',
      submitReportTitle: 'Submit Anonymous Pattern Report',
      submitReportBtn: 'Submit for Review',
    },
    dashboard: {
      welcomePrefix: 'Welcome,',
      subtitle: 'Your personal security summary, saved checks, alerts, and protection tools.',
      newScanBtn: 'New Message Scan',
      emergencyBtn: 'Emergency Help',
      savedScans: 'Saved Scans',
      highRisk: 'High Risk Alerts',
      incidents: 'Incident Cases',
      recoveryCases: 'Recovery Cases',
      hygiene: 'Cyber Hygiene',
      quickToolsTitle: 'Quick Safety Checks',
      recentScansTitle: 'Recent Saved Scans',
      viewAll: 'View All →',
      noScansTitle: 'No saved scans yet.',
      noScansDesc: 'Check a suspicious message or URL to build your personal safety history.',
      firstScanLink: 'Analyze your first message →',
      viewReport: 'View Report',
      notificationsTitle: 'Notifications',
      unreadSuffix: 'unread',
      noNotifications: 'No notifications yet. High-risk scan alerts, trusted contact invites, and emergency case updates appear here and via email.',
      markRead: 'Mark read',
      personalGuidanceTitle: 'Personal Safety Guidance',
    },
    auth: {
      loginTitle: 'Sign in to SafeSphere AI',
      registerTitle: 'Create Your SafeSphere AI Account',
      signInBtn: 'Sign In',
      createAccBtn: 'Create Account',
      historyTitle: 'Saved Scan History',
      journeyTitle: 'Scam Journey & Evidence Graph',
      profileTitle: 'Your Profile',
      settingsTitle: 'Account Settings',
    },
    risk: {
      high: 'HIGH RISK',
      suspicious: 'SUSPICIOUS INDICATORS FOUND',
      cautious: 'NO KNOWN RED FLAGS YET — STAY CAUTIOUS',
    },
    footer: {
      aboutTitle: 'About SafeSphere AI',
      aboutDesc: 'SafeSphere AI is an intelligent digital safety and fraud-prevention platform that helps individuals, families, students, senior citizens and businesses identify digital threats, prevent scams, protect sensitive information and respond to cyber fraud.',
      toolsTitle: 'Protection Tools',
      resourcesTitle: 'Resources & Legal',
      disclaimer: 'Disclaimer: Automated checks identify known scam signals and contextual risks, never 100% safety. Report active financial fraud via 1930 or cybercrime.gov.in.',
    },
  },
  ta: {
    brandName: 'SafeSphere AI',
    tagline: 'புத்திசாலித்தனமாக சிந்தியுங்கள். பாதுகாப்பாக இருங்கள்.',
    nav: {
      home: 'முகப்பு',
      messageSafety: 'செய்தி பாதுகாப்பு',
      beforeYouAct: 'செயல்படும் முன்',
      linkSafety: 'இணைப்பு சோதனை',
      moreTools: 'கூடுதல் கருவிகள்',
      assistant: 'AI உதவியாளர்',
      emergency: 'அவசர உதவி',
      safetyCenter: 'பாதுகாப்பு மையம்',
      dashboard: 'டாஷ்போர்டு',
      scamJourney: 'மோசடி தடம்',
      history: 'வரலாறு',
      settings: 'அமைப்புகள்',
      login: 'உள்நுழைக',
      createAccount: 'கணக்கு தொடங்கு',
      logout: 'வெளியேறு',
      guestMode: 'விருந்தினர் முறை',
    },
    offlineBanner:
      'நீங்கள் தற்போது இணைய இணைப்பில் இல்லை. ஆன்லைன் AI ஆய்வு கிடைக்கவில்லை—செய்தி சோதனை உள்ளூர் விதிகளை மட்டுமே பயன்படுத்துகிறது.',
    hero: {
      badge: 'இந்தியாவுக்கான டிஜிட்டல் மோசடி தடுப்பு மற்றும் பாதுகாப்பு தளம்',
      headline: 'நம்பும் முன் சிந்தியுங்கள். மோசடிகளில் இருந்து தப்பிக்கவும்.',
      description:
        'சந்தேகத்திற்கிடமான செய்திகள், இணைப்புகள், பணம் செலுத்தும் கோரிக்கைகள், QR குறியீடுகள் மற்றும் டிஜிட்டல் அச்சுறுத்தல்களை ஆபத்திற்கு முன்பே கண்டறிய உதவும் பாதுகாப்பு துணைவன்.',
      primaryCta: 'பாதுகாப்பைத் தொடங்குங்கள்',
      secondaryCta: 'பாதுகாப்பு கருவிகள்',
      tertiaryCta: 'செயல்படும் முன் சோதனை',
      workflowHeading: 'முக்கிய பாதுகாப்பு வழிகள்',
      wf1Title: 'செயல்படும் முன் பாதுகாப்பு ஆலோசகர்',
      wf1Desc: 'பணம் பெற QR ஸ்கேன் செய்வதற்கு முன் அல்லது திரையைப் பகிரும் முன் சரிபார்க்கவும்.',
      wf2Title: 'AI சைபர் பாதுகாப்பு உதவியாளர்',
      wf2Desc: 'சந்தேக அழைப்புகள், வேலைகள் அல்லது மீட்பு படிகள் குறித்து எளிமையாகக் கேளுங்கள்.',
      wf3Title: 'அவசர உதவி மையம் (இந்தியா 1930)',
      wf3Desc: 'உடனடி பாதுகாப்பு நடவடிக்கைகள், புகார் வழிகள் மற்றும் PDF ஆதார அறிக்கை.',
    },
    landing: {
      suiteEyebrow: 'முழுமையான டிஜிட்டல் பாதுகாப்பு',
      suiteTitle: 'அன்றாட மோசடிகளிலிருந்து பாதுகாக்க வடிவமைக்கப்பட்ட கருவிகள்',
      openTool: 'திறக்கவும் →',
      features: [
        { title: 'AI செய்தி பாதுகாப்பு', desc: 'SMS, WhatsApp, மின்னஞ்சல் மற்றும் வங்கி அறிவிப்புகளை உடனடியாக ஆய்வு செய்யும்.' },
        { title: 'இணைப்பு & இணையதள சோதனை', desc: 'போலி வங்கி இணையதளங்கள் மற்றும் சுருக்கப்பட்ட இணைப்புகளைக் கண்டறியும்.' },
        { title: 'QR குறியீடு பாதுகாப்பு', desc: 'PIN போடும் முன் QR-ல் உள்ள UPI முகவரி மற்றும் இணைப்பைக் காண்பிக்கும்.' },
        { title: 'UPI & கட்டண பாதுகாப்பு', desc: 'போலி ரீஃபண்ட் மற்றும் கட்டாய பணக் கோரிக்கைகளை எச்சரிக்கும்.' },
        { title: 'போலி ரசீது சோதனை', desc: 'கட்டண ஸ்கிரீன்ஷாட்களில் உள்ள முரண்பாடுகளை ஆய்வு செய்யும்.' },
        { title: 'போலி வேலை வாய்ப்பு சோதனை', desc: 'முன்பணக் கட்டணம் கேட்கும் போலி வேலைகளைக் கண்டறியும்.' },
        { title: 'ஆபத்தான செயலி விழிப்புணர்வு', desc: 'சந்தேக APK கோப்புகள் மற்றும் அனுமதிகளை எளிய தமிழில் விளக்கும்.' },
        { title: 'AI குரல் / அழைப்பு எச்சரிக்கை', desc: 'டிஜிட்டல் கைது மிரட்டல்கள் மற்றும் ஆள்மாறாட்ட அழைப்புகளை ஆய்வு செய்யும்.' },
        { title: 'குடும்ப பாதுகாப்பு', desc: 'அனுமதியுடன் நம்பகமான குடும்பத்தினருக்கு அதிக ஆபத்து எச்சரிக்கை அனுப்பும்.' },
        { title: 'அவசர சைபர் உதவி', desc: '1930 புகார் வழிகாட்டுதல் மற்றும் ஆதார PDF அறிக்கை தயாரிக்கும்.' },
      ],
      howTitle: 'SafeSphere AI உங்களுக்கு உதவும் விதம்',
      howSteps: [
        { title: '1. அறிகுறிகளை அடையாளம் காணுங்கள்', desc: 'அவசரம், மிரட்டல், மறைமுக கட்டணம் மற்றும் போலி இணைப்புகளை அறியுங்கள்.' },
        { title: '2. காரணத்தைப் புரிந்து கொள்ளுங்கள்', desc: 'எளிய மொழியில் அபாய வரிகளைத் தனித்துப் பாருங்கள்.' },
        { title: '3. பாதுகாப்பாக செயல்படுங்கள்', desc: 'பணம் அல்லது OTP அனுப்பும் முன் சரிபார்ப்பு படிகளைப் பின்பற்றுங்கள்.' },
        { title: '4. தடயங்களை இணைக்கவும்', desc: 'தொடர்புடைய செய்திகள், எண்கள் மற்றும் இணைப்புகளை ஒரே இடத்தில் தொகுக்கவும்.' },
        { title: '5. விரைவாக மீளவும்', desc: 'மோசடி நடந்தால் 1930 / cybercrime.gov.in மூலம் உடனடியாகப் புகார் செய்யுங்கள்.' },
      ],
      trustCards: [
        { title: 'தனியுரிமை பாதுகாப்பு', desc: 'விருந்தினர் சோதனைகள் சேவையகத்தில் நிரந்தரமாக சேமிக்கப்படுவதில்லை.' },
        { title: 'சூழல் சார்ந்த வழிகாட்டுதல்', desc: 'உண்மையான செய்திகளை தவறாகத் தடுக்காமல் தெளிவான விளக்கம் தரும்.' },
        { title: 'தமிழ், ஹிந்தி & ஆங்கிலம்', desc: 'முழு இணையதளத்தையும் உங்கள் மொழியில் எளிதாகப் பயன்படுத்தலாம்.' },
        { title: 'நேர்மையான வரம்புகள்', desc: '100% பாதுகாப்பு உத்தரவாதம் தருவதில்லை; எப்போதும் சுய சரிபார்ப்பை வலியுறுத்தும்.' },
      ],
    },
    scanner: {
      title: 'செய்தி மற்றும் தகவல் தொடர்பு பாதுகாப்பு',
      subtitle: 'SMS, WhatsApp செய்திகள், மின்னஞ்சல்கள், வங்கி எச்சரிக்கைகள், வேலை வாய்ப்புகள் மற்றும் பணக் கோரிக்கைகளை ஆய்வு செய்யுங்கள்.',
      categoryLabel: 'செய்தி வகை',
      languageLabel: 'மொழி',
      senderLabel: 'அனுப்புநர் விவரம் (விருப்பம்)',
      messageLabel: 'சந்தேகத்திற்கிடமான செய்தி',
      pasteBtn: 'ஒட்டுக (Paste)',
      analyzeBtn: 'செய்தியை ஆய்வு செய்',
      analyzingBtn: 'ஆய்வு செய்யப்படுகிறது…',
      clearBtn: 'அழி',
      offlineBadge: 'ஆஃப்லைன் உள்ளூர் சோதனை — ஆன்லைன் AI இல்லை',
      saveToHistoryLabel: 'இந்த ஆய்வை எனது கணக்கு வரலாற்றில் சேமி',
      savedSuccess: 'ஆய்வு உங்கள் பாதுகாப்பான கணக்கு வரலாற்றில் சேமிக்கப்பட்டது.',
      guestBadge: 'விருந்தினர் முறை — சோதனைகள் சேமிக்கப்படாது',
      signedInBadge: 'உள்நுழைந்துள்ளீர்கள் — கணக்கு வரலாறு உள்ளது',
      privacyNote: 'தனியுரிமை: விருந்தினர் செய்திகள் சேவையகத்தில் நிரந்தரமாக சேமிக்கப்படுவதில்லை.',
      checksHeading: 'இந்த கருவி சோதனை செய்பவை',
      checksBullets: [
        'தமிழ், ஆங்கிலம், ஹிந்தி செய்திகளில் ஆள்மாறாட்டம் & மிரட்டல் ஆய்வு',
        'OTP, UPI PIN, ஸ்கிரீன் ஷேர் கோரிக்கைகள் கண்டறிதல்',
        'சந்தேக இணைப்புகள் மற்றும் போலி கட்டணக் கோரிக்கைகள்',
        'உண்மையான வங்கி அறிவிப்புகளை மோசடியில் இருந்து பிரித்தறிதல்',
      ],
    },
    report: {
      headingLabel: 'செய்தி பாதுகாப்பு மதிப்பீடு',
      aiMethod: 'சூழல் சார்ந்த AI பாதுகாப்பு ஆய்வு',
      ruleMethod: 'விதி அடிப்படை சோதனை',
      languageLabel: 'மொழி',
      riskScore: 'ஆபத்து மதிப்பெண்',
      confidence: 'மதிப்பீட்டு நம்பகத்தன்மை',
      confidenceSub: 'தீவிரத்திலிருந்து தனிப்பட்டது',
      evidenceStrength: 'ஆதார வலிமை',
      indicatorsSuffix: 'அறிகுறி(கள்) கண்டறியப்பட்டது',
      explanationTitle: 'எளிய விளக்கம்',
      notScamCallout: 'இது மோசடி போல் தெரியவில்லை — இது உண்மையான செய்தியாக இருக்கலாம். எனினும் எதிர்பாராத பணம் அல்லது OTP கோரிக்கைகளை சுயமாக உறுதிப்படுத்தவும் (100% உத்தரவாதம் இல்லை).',
      submittedTitle: 'சமர்ப்பிக்கப்பட்ட செய்தி & முக்கிய வரிகள்',
      highlightedCount: 'குறிக்கப்பட்டது',
      indicatorsTitle: 'கண்டறியப்பட்ட அறிகுறிகள்',
      recommendedTitle: 'பரிந்துரைக்கப்படும் பாதுகாப்பு நடவடிக்கைகள்',
      avoidTitle: 'தவிர்க்க வேண்டியவை',
      limitationsTitle: 'ஆய்வு வரம்புகள்',
      copyBtn: 'அறிக்கையை நகலெடு',
      copiedBtn: 'நகலெடுக்கப்பட்டது',
      saveBtn: 'ஆய்வை சேமி',
      savedBtn: 'சேமிக்கப்பட்டது',
      analyzeAnotherBtn: 'மற்றொரு செய்தியை ஆய்வு செய்',
      deleteBtn: 'ஆய்வை நீக்கு',
    },
    bya: {
      title: 'செயல்படும் முன் பாதுகாப்பு சோதனை',
      subtitle: 'பணம் செலுத்தும் முன், QR ஸ்கேன் செய்யும் முன் அல்லது அவசர அழைப்புக்கு பதிலளிக்கும் முன் சரிபார்க்கவும்.',
      askLabel: 'நீங்கள் என்ன செய்யக் கேட்கப்பட்டுள்ளீர்கள்?',
      channelLabel: 'தொடர்பு வழி (விருப்பம்)',
      situationLabel: 'சூழ்நிலையை விவரிக்கவும்',
      amountLabel: 'தொகை (விருப்பம்)',
      submitBtn: 'செயல்படும் முன் ஆய்வு செய்',
      submittingBtn: 'மதிப்பீடு செய்யப்படுகிறது…',
      adviceTitle: 'உடனடி பாதுகாப்பு ஆலோசனை',
      notToDoTitle: 'செய்யக் கூடாதவை',
      verifyTitle: 'பாதுகாப்பான சரிபார்ப்பு படிகள்',
      scenarios: [
        { value: 'payment_request', label: 'பணம் செலுத்த / சரிபார்ப்பு கட்டணம் அனுப்பக் கேட்கிறார்கள்' },
        { value: 'otp_or_pin', label: 'OTP, UPI PIN அல்லது CVV கேட்கிறார்கள்' },
        { value: 'digital_arrest', label: 'போலீஸ் / CBI / டிஜிட்டல் கைது என மிரட்டுகிறார்கள்' },
        { value: 'screen_share_or_app', label: 'Screen-share அல்லது AnyDesk / APK நிறுவச் சொல்கிறார்கள்' },
        { value: 'qr_code', label: 'பணம் பெற QR குறியீட்டை ஸ்கேன் செய்யச் சொல்கிறார்கள்' },
        { value: 'job_offer', label: 'வேலை வாய்ப்புக்கு பதிவு கட்டணம் கேட்கிறார்கள்' },
        { value: 'investment_or_loan', label: 'உறுதியான அதிக லாபம் அல்லது உடனடி கடன் விளம்பரம்' },
        { value: 'link_or_kyc', label: 'KYC / PAN / வங்கி கணக்கு புதுப்பிக்க அவசர இணைப்பு' },
        { value: 'identity_document', label: 'ஆதார், பான் அல்லது KYC செல்ஃபி அனுப்பக் கேட்கிறார்கள்' },
        { value: 'other', label: 'மற்ற சூழ்நிலை' },
      ],
    },
    links: {
      title: 'பாதுகாப்பான இணைப்பு & இணையதள சோதனை',
      subtitle: 'இணையதளத்தைத் திறக்காமலேயே போலி வங்கி முகவரிகள், சுருக்கப்பட்ட இணைப்புகள் மற்றும் ஆபத்துகளைக் கண்டறியுங்கள்.',
      urlLabel: 'சந்தேகத்திற்கிடமான இணையதள இணைப்பு (URL)',
      contextLabel: 'கூடுதல் தகவல் (விருப்பம்)',
      submitBtn: 'இணைப்பைப் பாதுகாப்பாக ஆய்வு செய்',
      submittingBtn: 'இணைப்பு ஆய்வு செய்யப்படுகிறது…',
      recommendedTitle: 'பரிந்துரைக்கப்படும் நடவடிக்கைகள்',
      avoidTitle: 'தவிர்க்க வேண்டியவை',
    },
    analyzers: {
      title: 'சிறப்பு மோசடி தடுப்பு கருவிகள்',
      subtitle: 'QR கட்டணங்கள், ரசீது ஸ்கிரீன்ஷாட்கள், வேலைகள், கடன் ஆப்கள், APK கோப்புகள் மற்றும் அழைப்புகளை ஆய்வு செய்யுங்கள்.',
      tabs: [
        { id: 'qr', label: 'QR & UPI' },
        { id: 'screenshot', label: 'பண ரசீது' },
        { id: 'job', label: 'வேலை மோசடி' },
        { id: 'loan', label: 'கடன் மோசடி' },
        { id: 'apk', label: 'APK சோதனை' },
        { id: 'audio', label: 'அழைப்பு & டிஜிட்டல் கைது' },
      ],
      runBtn: 'ஆய்வு செய்',
      runningBtn: 'ஆய்வு செய்கிறது…',
    },
    assistant: {
      title: 'AI சைபர் பாதுகாப்பு உதவியாளர்',
      subtitle: 'சந்தேக அழைப்புகள், செய்திகள், UPI/QR பணக் கோரிக்கைகள் அல்லது அவசர மோசடி மீட்பு குறித்து கேளுங்கள்.',
      commonHeading: 'பொதுவான பாதுகாப்பு கேள்விகள்',
      askLabel: 'உங்கள் கேள்வியை எழுதுங்கள்',
      placeholder: 'உங்கள் கேள்வியை எழுதுங்கள் (எ.கா: பார்சல் வழக்கு என வீடியோ காலில் பணம் கேட்கிறார்கள்)...',
      askBtn: 'ஆலோசனை பெறுக',
      askingBtn: 'ஆய்வு செய்கிறது…',
      emptyState: 'எந்தவொரு சந்தேகமான அழைப்பு, செய்தி அல்லது பணப் பரிமாற்றம் குறித்தும் விளக்கமான பாதுகாப்பான ஆலோசனையைப் பெறுங்கள்.',
      starterPrompts: [
        'வாட்ஸ்அப் வீடியோ காலில் பார்சல் வழக்கு என டிஜிட்டல் கைது என்று மிரட்டுகிறார்கள். நான் என்ன செய்ய வேண்டும்?',
        'பணம் அனுப்ப QR குறியீட்டை ஸ்கேன் செய்து UPI PIN போடச் சொல்கிறார்கள். இது பாதுகாப்பானதா?',
        'தவறுதலாக OTP பகிர்ந்துவிட்டேன். இந்தியாவில் உடனடியாக என்ன செய்ய வேண்டும்?',
        'பதிவு கட்டணம் கேட்கும் ஆன்லைன் வேலை வாய்ப்பு உண்மையா என எப்படி சரிபார்ப்பது?',
      ],
      risksTitle: 'முக்கிய அபாயங்கள்',
      actionsTitle: 'அடுத்த பாதுகாப்பான படிகள்',
    },
    emergency: {
      title: 'மோசடி அவசர உதவி மையம்',
      subtitle: 'உடனடி பாதுகாப்பு படிகள், இந்திய சைபர் புகார் வழிகள் மற்றும் ஆதார PDF பதிவிறக்கம்.',
      helplineTitle: 'இந்திய சைபர் நிதி மோசடி உதவி எண்',
      helplineAction: 'அழைக்க 1930 · cybercrime.gov.in',
      selectScenario: 'என்ன நடந்தது என்பதைத் தேர்ந்தெடுக்கவும்:',
      openCaseTitle: 'மீட்பு வழக்கு தொடங்கு',
      createCaseBtn: 'வழக்கு & பட்டியல் உருவாக்கு',
      downloadPdfBtn: 'ஆதார PDF பதிவிறக்கு',
      scenarios: [
        { value: 'money_transferred', label: 'பணம் அனுப்பப்பட்டுவிட்டது / UPI கட்டணம்' },
        { value: 'otp_shared', label: 'OTP அல்லது வங்கி கடவுச்சொல் பகிரப்பட்டது' },
        { value: 'remote_access_installed', label: 'AnyDesk / TeamViewer போன்ற ஆப் நிறுவப்பட்டது' },
        { value: 'identity_document_shared', label: 'ஆதார் / பான் ஆவணங்கள் பகிரப்பட்டன' },
        { value: 'suspicious_bank_call', label: 'சந்தேக வங்கி / டிஜிட்டல் கைது அழைப்பு' },
      ],
    },
    safetyCenter: {
      title: 'பாதுகாப்பு மையம், வினாடி-வினா & குடும்ப பாதுகாப்பு',
      subtitle: 'சைபர் விழிப்புணர்வு வினாடி-வினாக்கள், தனிப்பட்ட பாதுகாப்பு பட்டியல், நம்பகமான குடும்ப எச்சரிக்கைகள் மற்றும் சமூக புகார்கள்.',
      lessonsTitle: 'சைபர் பாதுகாப்பு வினாடி-வினாக்கள் (Quizzes)',
      takeQuizBtn: 'வினாடி-வினா தொடங்கு',
      closeQuizBtn: 'மூடு',
      submitQuizBtn: 'பதில்களைச் சமர்ப்பி',
      selectAllError: 'சமர்ப்பிக்கும் முன் எல்லா கேள்விகளுக்கும் ஒரு பதிலைத் தேர்ந்தெடுக்கவும்.',
      bestScore: 'சிறந்த மதிப்பெண்',
      healthTitle: 'தனிப்பட்ட சைபர் பாதுகாப்பு நிலை',
      familyTitle: 'குடும்ப பாதுகாப்பு & நம்பகமான தொடர்புகள்',
      familySubtitle: 'அனுமதி அடிப்படையிலான எச்சரிக்கைகள் மட்டுமே; தனிப்பட்ட செய்திகள் பகிரப்படாது.',
      namePlaceholder: 'நம்பகமான நபர் பெயர்',
      emailPlaceholder: 'மின்னஞ்சல் முகவரி',
      relPlaceholder: 'உறவு (எ.கா: பெற்றோர்)',
      inviteBtn: 'நம்பகமான நபருக்கு அழைப்பு அனுப்பு',
      invitingBtn: 'அழைப்பு அனுப்பப்படுகிறது…',
      acceptBtn: 'ஏற்கப்பட்டது என குறி',
      revokeBtn: 'ரத்து செய்',
      removeBtn: 'நீக்கு',
      communityTitle: 'சரிபார்க்கப்பட்ட சமூக மோசடி போக்குகள்',
      communityEmpty: 'மதிப்பாய்வு செய்யப்பட்ட சமூக புகார்கள் இன்னும் இல்லை.',
      submitReportTitle: 'மோசடி முறை புகாரைச் சமர்ப்பி',
      submitReportBtn: 'ஆய்வுக்கு அனுப்பு',
    },
    dashboard: {
      welcomePrefix: 'நல்வரவு,',
      subtitle: 'உங்கள் பாதுகாப்பு சுருக்கம், சேமித்த சோதனைகள், அறிவிப்புகள் மற்றும் பாதுகாப்பு கருவிகள்.',
      newScanBtn: 'புதிய செய்தி சோதனை',
      emergencyBtn: 'அவசர உதவி',
      savedScans: 'சேமித்த சோதனைகள்',
      highRisk: 'அதிக ஆபத்து எச்சரிக்கைகள்',
      incidents: 'மோசடி வழக்குகள்',
      recoveryCases: 'மீட்பு வழக்குகள்',
      hygiene: 'பாதுகாப்பு மதிப்பெண்',
      quickToolsTitle: 'விரைவு பாதுகாப்பு கருவிகள்',
      recentScansTitle: 'சமீபத்திய சோதனைகள்',
      viewAll: 'அனைத்தையும் பார் →',
      noScansTitle: 'சேமித்த சோதனைகள் இன்னும் இல்லை.',
      noScansDesc: 'உங்கள் பாதுகாப்பைத் தொடங்க ஒரு செய்தி அல்லது இணைப்பைச் சோதிக்கவும்.',
      firstScanLink: 'முதல் செய்தியை ஆய்வு செய் →',
      viewReport: 'அறிக்கை பார்',
      notificationsTitle: 'அறிவிப்புகள்',
      unreadSuffix: 'படிக்காதவை',
      noNotifications: 'புதிய அறிவிப்புகள் இல்லை. அதிக ஆபத்து எச்சரிக்கைகள் மற்றும் குடும்ப அழைப்புகள் இங்கே வரும்.',
      markRead: 'படித்ததாக குறி',
      personalGuidanceTitle: 'தனிப்பட்ட பாதுகாப்பு ஆலோசனை',
    },
    auth: {
      loginTitle: 'SafeSphere AI-ல் உள்நுழைக',
      registerTitle: 'புதிய SafeSphere AI கணக்கு தொடங்குக',
      signInBtn: 'உள்நுழைக',
      createAccBtn: 'கணக்கு உருவாக்கு',
      historyTitle: 'சேமித்த சோதனை வரலாறு',
      journeyTitle: 'மோசடி தடம் & ஆதார வரைபடம்',
      profileTitle: 'உங்கள் சுயவிவரம்',
      settingsTitle: 'கணக்கு அமைப்புகள்',
    },
    risk: {
      high: 'அதிக ஆபத்து (HIGH RISK)',
      suspicious: 'சந்தேக அறிகுறிகள் உள்ளன',
      cautious: 'தெரிந்த அபாயங்கள் இல்லை — உண்மையானதாக இருக்கலாம்',
    },
    footer: {
      aboutTitle: 'SafeSphere AI பற்றி',
      aboutDesc: 'செய்திகள், இணைப்புகள், QR குறியீடுகள், குடும்ப பாதுகாப்பு மற்றும் சைபர் மோசடி அவசர வழிகாட்டுதல். 100% பாதுகாப்பு உத்தரவாதம் இல்லை.',
      toolsTitle: 'பாதுகாப்பு கருவிகள்',
      resourcesTitle: 'அவசர உதவிகள் & விதிமுறைகள்',
      disclaimer: 'பொறுப்புத் துறப்பு: தானியங்கி சோதனை அபாய அறிகுறிகளை மட்டுமே காட்டும்; 100% உத்தரவாதம் அல்ல. நிதி மோசடிக்கு 1930 அல்லது cybercrime.gov.in ஐ அணுகவும்.',
    },
  },
  hi: {
    brandName: 'SafeSphere AI',
    tagline: 'समझदारी से सोचें। सुरक्षित रहें।',
    nav: {
      home: 'होम',
      messageSafety: 'संदेश जांच',
      beforeYouAct: 'कदम उठाने से पहले',
      linkSafety: 'लिंक जांच',
      moreTools: 'अन्य टूल्स',
      assistant: 'AI सहायक',
      emergency: 'आपातकालीन मदद',
      safetyCenter: 'सुरक्षा केंद्र',
      dashboard: 'डैशबोर्ड',
      scamJourney: 'स्कैम ट्रैकर',
      history: 'इतिहास',
      settings: 'सेटिंग्स',
      login: 'लॉगिन',
      createAccount: 'खाता बनाएं',
      logout: 'लॉगआउट',
      guestMode: 'गेस्ट मोड',
    },
    offlineBanner:
      'आप अभी ऑफलाइन हैं। ऑनलाइन AI विश्लेषण उपलब्ध नहीं है—संदेश जांच केवल स्थानीय नियमों का उपयोग कर रही है।',
    hero: {
      badge: 'भारत के लिए डिजिटल धोखाधड़ी सुरक्षा और जागरूकता प्लेटफॉर्म',
      headline: 'भरोसा करने से पहले सोचें। स्कैम से सुरक्षित रहें।',
      description:
        'एक स्मार्ट डिजिटल सुरक्षा साथी जो संदिग्ध संदेशों, लिंक, भुगतान अनुरोधों, QR कोड और ऑनलाइन खतरों को नुकसान से पहले पहचानने में मदद करता है।',
      primaryCta: 'सुरक्षा शुरू करें',
      secondaryCta: 'सुरक्षा टूल्स देखें',
      tertiaryCta: 'भुगतान/कदम जांचें',
      workflowHeading: 'मुख्य सुरक्षा सेवाएं',
      wf1Title: 'कदम उठाने से पहले सुरक्षा सलाह',
      wf1Desc: 'पैसे पाने के लिए QR स्कैन करने, स्क्रीन शेयर करने या फीस देने से पहले जांचें।',
      wf2Title: 'AI साइबर सुरक्षा सहायक',
      wf2Desc: 'संदिग्ध कॉल, नौकरी प्रस्ताव या रिकवरी कदमों के बारे में सरल भाषा में पूछें।',
      wf3Title: 'आपातकालीन मदद (भारत 1930)',
      wf3Desc: 'तुरंत नुकसान रोकने के कदम, सरकारी पोर्टल लिंक और PDF सबूत रिपोर्ट।',
    },
    landing: {
      suiteEyebrow: 'संपूर्ण डिजिटल सुरक्षा सूट',
      suiteTitle: 'रोज़मर्रा के ऑनलाइन खतरों से बचाने वाले टूल्स',
      openTool: 'खोलें →',
      features: [
        { title: 'AI संदेश सुरक्षा', desc: 'SMS, WhatsApp, ईमेल और बैंक अलर्ट की गहराई से जांच।' },
        { title: 'लिंक और वेबसाइट सुरक्षा', desc: 'नकली बैंकिंग डोमेन और फिशिंग लिंक को बिना खोले पहचानें।' },
        { title: 'QR कोड सुरक्षा', desc: 'PIN डालने से पहले QR में छिपे UPI और पेमेंट विवरण देखें।' },
        { title: 'UPI और भुगतान सुरक्षा', desc: 'रिफंड स्कैम, कलेक्ट रिक्वेस्ट और नकली सहायता कॉल से बचाव।' },
        { title: 'नकली पेमेंट रसीद जांच', desc: 'अपलोड की गई रसीदों में बदलाव और गड़बड़ी के संकेत जांचें।' },
        { title: 'नकली नौकरी जांच', desc: 'रजिस्ट्रेशन फीस, टास्क स्कैम और फर्जी रिक्रूटर ईमेल पहचानें।' },
        { title: 'खतरनाक ऐप जागरूकता', desc: 'संदिग्ध Android APK फ़ाइलों की अनुमतियों को सरल भाषा में समझें।' },
        { title: 'AI वॉइस स्कैम जांच', desc: 'डिजिटल अरेस्ट धमकी और नकली अधिकारी कॉल स्क्रिप्ट की पहचान।' },
        { title: 'पारिवारिक सुरक्षा', desc: 'परिवार के विश्वसनीय संपर्कों को निजी चैट दिखाए बिना खतरा अलर्ट भेजें।' },
        { title: 'आपातकालीन साइबर सहायता', desc: '1930 रिपोर्टिंग गाइड, चेकलिस्ट और PDF रिपोर्ट डाउनलोड सुविधा।' },
      ],
      howTitle: 'SafeSphere AI आपकी मदद कैसे करता है',
      howSteps: [
        { title: '1. संकेत पहचानें', desc: 'नकली जल्दबाज़ी, धमकी, छिपी फीस और संदिग्ध लिंक को तुरंत पकड़ें।' },
        { title: '2. कारण समझें', desc: 'सरल शब्दों में समझें कि संदेश क्यों संदिग्ध है या वास्तविक लगता है।' },
        { title: '3. सुरक्षित कदम उठाएं', desc: 'पैसे या OTP साझा करने से पहले आधिकारिक पुष्टि के तरीके जानें।' },
        { title: '4. सुराग जोड़ें', desc: 'संबंधित संदेश, नंबर और लिंक को एक घटना टाइमलाइन में जोड़ें।' },
        { title: '5. तेज़ी से रिकवरी', desc: 'धोखाधड़ी होने पर 1930 और cybercrime.gov.in पर तुरंत रिपोर्ट करें।' },
      ],
      trustCards: [
        { title: 'गोपनीयता-सचेत जांच', desc: 'गेस्ट जांच हमारे सर्वर पर स्थायी रूप से सहेजी नहीं जाती।' },
        { title: 'संदर्भ-आधारित सलाह', desc: 'सामान्य बैंक अलर्ट और असली धोखाधड़ी के बीच स्पष्ट अंतर करता है।' },
        { title: 'हिंदी, तमिल और अंग्रेजी', desc: 'पूरे प्लेटफॉर्म को अपनी पसंदीदा भाषा में इस्तेमाल करें।' },
        { title: 'ईमानदार सुरक्षा सीमाएं', desc: 'कभी 100% गारंटी का झूठा दावा नहीं करता; हमेशा स्वतंत्र पुष्टि की सलाह देता है।' },
      ],
    },
    scanner: {
      title: 'संदेश और संचार सुरक्षा जांच',
      subtitle: 'संदिग्ध SMS, WhatsApp संदेश, ईमेल, बैंक अलर्ट, डिलीवरी लिंक, नौकरी प्रस्ताव और भुगतान अनुरोध की जांच करें।',
      categoryLabel: 'संदेश श्रेणी',
      languageLabel: 'भाषा',
      senderLabel: 'भेजने वाले की जानकारी (वैकल्पिक)',
      messageLabel: 'संदिग्ध संदेश लिखें या पेस्ट करें',
      pasteBtn: 'पेस्ट करें',
      analyzeBtn: 'संदेश जांचें',
      analyzingBtn: 'जांच हो रही है…',
      clearBtn: 'साफ करें',
      offlineBadge: 'ऑफलाइन स्थानीय जांच — ऑनलाइन AI उपलब्ध नहीं',
      saveToHistoryLabel: 'इस रिपोर्ट को मेरे खाते के इतिहास में सहेजें',
      savedSuccess: 'रिपोर्ट आपके सुरक्षित खाता इतिहास में सहेजी गई।',
      guestBadge: 'गेस्ट मोड — जांच सर्वर पर सहेजी नहीं जाएगी',
      signedInBadge: 'लॉगिन है — खाता इतिहास उपलब्ध',
      privacyNote: 'गोपनीयता: गेस्ट संदेश हमारे सर्वर पर स्थायी रूप से सहेजे नहीं जाते।',
      checksHeading: 'यह स्कैनर क्या जांचता है',
      checksBullets: [
        'हिंदी, तमिल और अंग्रेजी संदेशों में धमकी व धोखाधड़ी का संदर्भ',
        'OTP, UPI PIN या स्क्रीन-शेयर मांगने की कोशिश',
        'नकली बैंक/कूरियर लिंक और भुगतान मांग',
        'सामान्य वास्तविक संदेशों को झूठे अलर्ट से अलग रखना',
      ],
    },
    report: {
      headingLabel: 'संदेश सुरक्षा मूल्यांकन',
      aiMethod: 'संदर्भित AI सुरक्षा विश्लेषण',
      ruleMethod: 'नियम आधारित जांच',
      languageLabel: 'भाषा',
      riskScore: 'जोखिम स्कोर',
      confidence: 'विश्वसनीयता',
      confidenceSub: 'जोखिम स्तर से अलग',
      evidenceStrength: 'सबूत मजबूती',
      indicatorsSuffix: 'संकेत मिले',
      explanationTitle: 'सरल भाषा में व्याख्या',
      notScamCallout: 'यह स्कैम जैसा नहीं लगता — यह एक वास्तविक संदेश हो सकता है। फिर भी अनपेक्षित पैसे या OTP अनुरोध की पुष्टि अलग से करें (100% गारंटी संभव नहीं)।',
      submittedTitle: 'संदेश और चिन्हित शब्द',
      highlightedCount: 'चिन्हित',
      indicatorsTitle: 'पाए गए संकेत',
      recommendedTitle: 'अनुशंसित सुरक्षा कदम',
      avoidTitle: 'क्या करने से बचें',
      limitationsTitle: 'जांच की सीमाएं',
      copyBtn: 'रिपोर्ट कॉपी करें',
      copiedBtn: 'कॉपी हो गया',
      saveBtn: 'रिपोर्ट सहेजें',
      savedBtn: 'सहेजा गया',
      analyzeAnotherBtn: 'दूसरा संदेश जांचें',
      deleteBtn: 'रिपोर्ट हटाएं',
    },
    bya: {
      title: 'कदम उठाने से पहले सुरक्षा जांच',
      subtitle: 'पैसे भेजने, QR स्कैन करने, स्क्रीन शेयर करने या धमकी भरी कॉल का जवाब देने से पहले जांचें।',
      askLabel: 'आपसे क्या करने को कहा जा रहा है?',
      channelLabel: 'माध्यम (वैकल्पिक)',
      situationLabel: 'स्थिति का विवरण लिखें',
      amountLabel: 'शामिल राशि (वैकल्पिक)',
      submitBtn: 'कदम उठाने से पहले जांचें',
      submittingBtn: 'सुरक्षा जांच हो रही है…',
      adviceTitle: 'तत्काल सुरक्षा सलाह',
      notToDoTitle: 'क्या न करें',
      verifyTitle: 'सुरक्षित पुष्टि के तरीके',
      scenarios: [
        { value: 'payment_request', label: 'कोई पैसे भेजने या वेरिफिकेशन भुगतान करने को कह रहा है' },
        { value: 'otp_or_pin', label: 'कोई मेरा OTP, UPI PIN या CVV मांग रहा है' },
        { value: 'digital_arrest', label: 'कॉल करने वाला पुलिस / CBI / कस्टम / डिजिटल अरेस्ट बता रहा है' },
        { value: 'screen_share_or_app', label: 'स्क्रीन-शेयर करने या AnyDesk / APK इंस्टॉल करने को कह रहे हैं' },
        { value: 'qr_code', label: 'पैसे पाने के लिए QR कोड स्कैन करने को कहा जा रहा है' },
        { value: 'job_offer', label: 'नौकरी या इंटर्नशिप के नाम पर फीस मांगी जा रही है' },
        { value: 'investment_or_loan', label: 'गारंटीड मुनाफा या बिना KYC तुरंत लोन का ऑफर' },
        { value: 'link_or_kyc', label: 'KYC / PAN / बैंक खाता अपडेट करने का जरूरी लिंक' },
        { value: 'identity_document', label: 'आधार, पैन या सेल्फी भेजने को कहा जा रहा है' },
        { value: 'other', label: 'अन्य स्थिति' },
      ],
    },
    links: {
      title: 'सुरक्षित लिंक और वेबसाइट जांच',
      subtitle: 'वेबसाइट खोले बिना नकली डोमेन, शॉर्ट लिंक, APK डाउनलोड और फिशिंग संकेतों की सुरक्षित जांच करें।',
      urlLabel: 'संदिग्ध लिंक (URL)',
      contextLabel: 'संदर्भ नोट (वैकल्पिक)',
      submitBtn: 'लिंक सुरक्षित रूप से जांचें',
      submittingBtn: 'लिंक जांचा जा रहा है…',
      recommendedTitle: 'अनुशंसित कदम',
      avoidTitle: 'क्या करने से बचें',
    },
    analyzers: {
      title: 'विशेष धोखाधड़ी सुरक्षा जांच टूल्स',
      subtitle: 'QR भुगतान, पेमेंट रसीद, नौकरी प्रस्ताव, लोन ऐप, Android APK और कॉल स्क्रिप्ट की सुरक्षित जांच करें।',
      tabs: [
        { id: 'qr', label: 'QR और UPI' },
        { id: 'screenshot', label: 'पेमेंट रसीद' },
        { id: 'job', label: 'नौकरी स्कैम' },
        { id: 'loan', label: 'लोन स्कैम' },
        { id: 'apk', label: 'APK जांच' },
        { id: 'audio', label: 'कॉल और डिजिटल अरेस्ट' },
      ],
      runBtn: 'सुरक्षित जांच करें',
      runningBtn: 'जांच हो रही है…',
    },
    assistant: {
      title: 'AI साइबर सुरक्षा सहायक',
      subtitle: 'संदिग्ध कॉल, संदेश, UPI/QR भुगतान अनुरोध, फिशिंग लिंक या धोखाधड़ी की आपातकालीन रिपोर्टिंग के बारे में पूछें।',
      commonHeading: 'सामान्य सुरक्षा प्रश्न',
      askLabel: 'अपना प्रश्न पूछें',
      placeholder: 'अपना सवाल पूछें (जैसे: कूरियर/CBI नाम से वीडियो कॉल पर पैसे मांग रहे हैं)...',
      askBtn: 'सुरक्षा सलाह लें',
      askingBtn: 'सोच रहा है…',
      emptyState: 'किसी भी संदिग्ध कॉल, संदेश या पेमेंट अनुरोध के बारे में पूछें और स्पष्ट, व्यावहारिक सलाह पाएं।',
      starterPrompts: [
        'व्हाट्सएप वीडियो कॉल पर पार्सल केस बताकर डिजिटल अरेस्ट की धमकी दे रहे हैं। क्या करें?',
        'खरीदार ने Rs 2,500 भेजने के लिए QR कोड स्कैन कर UPI PIN डालने को कहा। क्या यह सुरक्षित है?',
        'मैंने गलती से OTP बता दिया है। भारत में मुझे तुरंत क्या कदम उठाने चाहिए?',
        'रजिस्ट्रेशन फीस मांगने वाला ऑनलाइन जॉब ऑफर असली है या नकली, कैसे जांचें?',
      ],
      risksTitle: 'मुख्य जोखिम और बिंदु',
      actionsTitle: 'अगले सुरक्षित कदम',
    },
    emergency: {
      title: 'स्कैम आपातकालीन सहायता केंद्र',
      subtitle: 'तुरंत नुकसान रोकने के कदम, आधिकारिक भारतीय रिपोर्टिंग पोर्टल, रिकवरी चेकलिस्ट और PDF रिपोर्ट।',
      helplineTitle: 'राष्ट्रीय साइबर वित्तीय धोखाधड़ी हेल्पलाइन',
      helplineAction: 'कॉल करें 1930 · cybercrime.gov.in',
      selectScenario: 'चुनें कि क्या हुआ:',
      openCaseTitle: 'रिकवरी केस खोलें',
      createCaseBtn: 'केस और चेकलिस्ट बनाएं',
      downloadPdfBtn: 'सबूत PDF डाउनलोड करें',
      scenarios: [
        { value: 'money_transferred', label: 'पैसे भेज दिए गए / UPI भुगतान हो गया' },
        { value: 'otp_shared', label: 'OTP या बैंकिंग पासवर्ड साझा हो गया' },
        { value: 'remote_access_installed', label: 'AnyDesk / TeamViewer ऐप इंस्टॉल हो गया' },
        { value: 'identity_document_shared', label: 'आधार / पैन / पहचान पत्र साझा हुआ' },
        { value: 'suspicious_bank_call', label: 'संदिग्ध बैंक या डिजिटल अरेस्ट कॉल' },
      ],
    },
    safetyCenter: {
      title: 'सुरक्षा केंद्र, क्विज़ और पारिवारिक सुरक्षा',
      subtitle: 'इंटरैक्टिव स्कैम जागरूकता क्विज़, साइबर स्वास्थ्य चेकलिस्ट, विश्वसनीय परिवार अलर्ट और सामुदायिक रुझान।',
      lessonsTitle: 'इंटरैक्टिव स्कैम जागरूकता क्विज़',
      takeQuizBtn: 'क्विज़ शुरू करें',
      closeQuizBtn: 'क्विज़ बंद करें',
      submitQuizBtn: 'उत्तर सबमिट करें',
      selectAllError: 'सबमिट करने से पहले कृपया सभी प्रश्नों का एक उत्तर चुनें।',
      bestScore: 'सर्वश्रेष्ठ स्कोर',
      healthTitle: 'व्यक्तिगत साइबर सुरक्षा स्वास्थ्य',
      familyTitle: 'पारिवारिक सुरक्षा और विश्वसनीय संपर्क',
      familySubtitle: 'केवल सहमति आधारित अलर्ट। निजी संदेश कभी साझा नहीं होते।',
      namePlaceholder: 'विश्वसनीय व्यक्ति का नाम',
      emailPlaceholder: 'ईमेल पता',
      relPlaceholder: 'रिश्ता (जैसे: माता-पिता)',
      inviteBtn: 'विश्वसनीय संपर्क को आमंत्रित करें',
      invitingBtn: 'आमंत्रण भेजा जा रहा है…',
      acceptBtn: 'स्वीकृत करें',
      revokeBtn: 'रद्द करें',
      removeBtn: 'हटाएं',
      communityTitle: 'सत्यापित सामुदायिक स्कैम रुझान',
      communityEmpty: 'अभी कोई मॉडरेट की गई सामुदायिक रिपोर्ट प्रकाशित नहीं है।',
      submitReportTitle: 'गुमनाम पैटर्न रिपोर्ट सबमिट करें',
      submitReportBtn: 'समीक्षा के लिए भेजें',
    },
    dashboard: {
      welcomePrefix: 'स्वागत है,',
      subtitle: 'आपका व्यक्तिगत सुरक्षा सारांश, सहेजी गई जांच, अलर्ट और सुरक्षा टूल्स।',
      newScanBtn: 'नई संदेश जांच',
      emergencyBtn: 'आपातकालीन मदद',
      savedScans: 'सहेजी गई जांच',
      highRisk: 'उच्च जोखिम अलर्ट',
      incidents: 'घटना मामले',
      recoveryCases: 'रिकवरी केस',
      hygiene: 'साइबर सुरक्षा स्कोर',
      quickToolsTitle: 'त्वरित सुरक्षा जांच',
      recentScansTitle: 'हाल की सहेजी गई जांच',
      viewAll: 'सभी देखें →',
      noScansTitle: 'अभी कोई सहेजी गई जांच नहीं है।',
      noScansDesc: 'अपना सुरक्षा इतिहास शुरू करने के लिए कोई संदेश या लिंक जांचें।',
      firstScanLink: 'अपना पहला संदेश जांचें →',
      viewReport: 'रिपोर्ट देखें',
      notificationsTitle: 'सूचनाएं',
      unreadSuffix: 'अपठित',
      noNotifications: 'अभी कोई सूचना नहीं है। उच्च जोखिम अलर्ट और आमंत्रण यहां व ईमेल पर दिखेंगे।',
      markRead: 'पढ़ा हुआ चिह्नित करें',
      personalGuidanceTitle: 'व्यक्तिगत सुरक्षा मार्गदर्शन',
    },
    auth: {
      loginTitle: 'SafeSphere AI में साइन इन करें',
      registerTitle: 'अपना SafeSphere AI खाता बनाएं',
      signInBtn: 'साइन इन करें',
      createAccBtn: 'खाता बनाएं',
      historyTitle: 'सहेजा गया जांच इतिहास',
      journeyTitle: 'स्कैम यात्रा और साक्ष्य ग्राफ',
      profileTitle: 'आपकी प्रोफ़ाइल',
      settingsTitle: 'खाता सेटिंग्स',
    },
    risk: {
      high: 'उच्च जोखिम (HIGH RISK)',
      suspicious: 'संदिग्ध संकेत मिले',
      cautious: 'कोई ज्ञात खतरा नहीं — वास्तविक हो सकता है',
    },
    footer: {
      aboutTitle: 'SafeSphere AI के बारे में',
      aboutDesc: 'संदेश, लिंक, QR जांच, पारिवारिक सुरक्षा और भारत में साइबर धोखाधड़ी सहायता। 100% सुरक्षा की गारंटी नहीं देता।',
      toolsTitle: 'सुरक्षा टूल्स',
      resourcesTitle: 'आपातकालीन संसाधन व नीतियां',
      disclaimer: 'अस्वीकरण: स्वचालित जांच केवल संदिग्ध संकेत दिखाती है, 100% सुरक्षा की गारंटी नहीं। वित्तीय धोखाधड़ी के लिए 1930 या cybercrime.gov.in पर रिपोर्ट करें।',
    },
  },
};
