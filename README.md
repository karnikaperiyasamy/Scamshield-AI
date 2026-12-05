# SafeSphere AI

**Think Smart. Stay Safe.**

SafeSphere AI is an intelligent digital safety and fraud-prevention platform that helps individuals, families, students, senior citizens, and businesses identify digital threats, prevent scams, protect sensitive information, and respond to cyber fraud across India. Built with **React + TypeScript + Vite + Tailwind CSS**, **Python + FastAPI + SQLAlchemy + Alembic**, and **PostgreSQL**.

---

## Core Capabilities

- **AI Message & Communication Safety** (`/message-intelligence`): Contextual analysis across SMS, WhatsApp texts, emails, bank alerts, delivery links, job/loan offers, and payment requests (supports English, Tamil, Hindi, and regional scripts, plus Guest Mode and offline fallback checks).
- **Before-You-Act Advisor & AI Cybersecurity Assistant** (`/before-you-act`, `/assistant`): Contextual guidance before paying, scanning a QR code, sharing a screen, or handling digital-arrest calls.
- **Safe Link & Specialized Fraud Analyzers** (`/url-checker`, `/analyzers`): Static URL phishing inspection, QR/UPI decoding, payment screenshot inspection, job/loan offer checks, Android APK permission checks, and call-script detection.
- **Scam Journey & Cross-Channel Intelligence** (`/scam-journey`): Connects related URLs, phone numbers, UPI IDs, and messages into an explainable incident timeline and evidence graph.
- **Emergency Cyber Fraud Response** (`/emergency`): Immediate containment checklists, official India resources (`1930`, `cybercrime.gov.in`, `sancharsaathi.gov.in`), recovery tracking, and PDF evidence report downloads.
- **Safety Center, Quizzes & Family Protection** (`/protection`): 6 interactive scam-awareness quizzes (EN/TA/HI), cyber hygiene checklist, consent-based trusted contact email alerts, and moderated community threat trends.
- **Security & Notifications**: Argon2id password hashing, JWT access tokens, rotating HttpOnly refresh cookies with reuse revocation, CSRF protection, Gmail SMTP email verification (6-digit OTP + link) and alerts, and RBAC.

---

## Quick Start (Single-Origin Chrome Launch)

From the project root in PowerShell:

```powershell
.\start_safesphere.ps1
```

Then open **`http://127.0.0.1:8010`** in Google Chrome. Both the React application (`frontend/dist`) and all `/api/v1/*` routes run together on `127.0.0.1:8010`.

*(To rebuild the frontend after edits: `cd frontend; npm run build`.)*

---

## Running Tests

- **Backend (Pytest)**: `cd backend; .\.venv\Scripts\python.exe -m pytest -v`
- **Frontend Unit (Vitest)**: `cd frontend; npm test`
- **Single-Origin Chrome E2E (Playwright)**: `cd frontend; $env:SINGLE_ORIGIN_E2E='1'; npx.cmd playwright test --reporter=list`
