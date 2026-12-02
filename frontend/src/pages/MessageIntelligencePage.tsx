import React, { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import {
  BookmarkCheck,
  ClipboardPaste,
  Eraser,
  Info,
  Lock,
  ScanSearch,
  Sparkles,
  Trash2,
} from 'lucide-react';
import { AnalysisReportCard } from '../components/AnalysisReportCard';
import { CrossChannelFollowUpPanel } from '../components/CrossChannelFollowUpPanel';
import { VoiceAssistantBar } from '../components/extensions/VoiceAssistantBar';
import { useAuth } from '../context/AuthContext';
import { useLanguage } from '../context/LanguageContext';
import { ApiError, messageApi } from '../services/apiClient';
import { analyzeMessageLocallyOffline } from '../utils/offlineAnalyzer';
import type {
  MessageAnalysisResponse,
  MessageInputPayload,
  SupportedLanguage,
} from '../types/api';

const FALLBACK_CATEGORIES = [
  'SMS',
  'WhatsApp',
  'Email',
  'Social Media',
  'Bank Alert',
  'Delivery Notification',
  'Job Offer',
  'Investment Message',
  'Loan Offer',
  'Payment Request',
  'Customer Support',
  'Other',
];

const FALLBACK_LANGUAGES: SupportedLanguage[] = [
  { code: 'auto', name: 'Auto Detect', priority: 'primary', status: 'supported' },
  { code: 'en', name: 'English', priority: 'primary', status: 'supported' },
  { code: 'ta', name: 'Tamil', priority: 'primary', status: 'supported' },
  { code: 'hi', name: 'Hindi', priority: 'primary', status: 'supported' },
  { code: 'te', name: 'Telugu', priority: 'regional', status: 'supported_unicode' },
  { code: 'ml', name: 'Malayalam', priority: 'regional', status: 'supported_unicode' },
  { code: 'kn', name: 'Kannada', priority: 'regional', status: 'supported_unicode' },
  { code: 'bn', name: 'Bengali', priority: 'regional', status: 'supported_unicode' },
  { code: 'mr', name: 'Marathi', priority: 'regional', status: 'supported_unicode' },
  { code: 'gu', name: 'Gujarati', priority: 'regional', status: 'supported_unicode' },
];

const MAX_LENGTH = 10000;

export const MessageIntelligencePage: React.FC = () => {
  const {
    user,
    isAuthenticated,
    pendingGuestAnalysis,
    preserveGuestAnalysisForAuth,
    clearPendingGuestAnalysis,
    guestLocalScans,
    addGuestLocalScan,
    clearGuestLocalScans,
  } = useAuth();
  const navigate = useNavigate();
  const { lang, t } = useLanguage();

  const [categories, setCategories] = useState<string[]>(FALLBACK_CATEGORIES);
  const [languages, setLanguages] = useState<SupportedLanguage[]>(FALLBACK_LANGUAGES);

  const [message, setMessage] = useState('');
  const [category, setCategory] = useState('SMS');
  const [language, setLanguage] = useState(
    lang === 'ta' ? 'ta' : lang === 'hi' ? 'hi' : user?.preferred_language || 'auto'
  );
  const [senderInfo, setSenderInfo] = useState('');
  const [saveToHistory, setSaveToHistory] = useState(true);

  const [validationError, setValidationError] = useState<string | null>(null);
  const [apiError, setApiError] = useState<string | null>(null);
  const [analyzing, setAnalyzing] = useState(false);

  const [currentReport, setCurrentReport] = useState<MessageAnalysisResponse | null>(null);
  const [analyzedInput, setAnalyzedInput] = useState<MessageInputPayload | null>(null);
  const [showGuestAuthPrompt, setShowGuestAuthPrompt] = useState(false);
  const [savingPending, setSavingPending] = useState(false);
  const [saveConfirmationMsg, setSaveConfirmationMsg] = useState<string | null>(null);

  useEffect(() => {
    if (lang === 'ta' || lang === 'hi') {
      setLanguage(lang);
    } else if (user?.preferred_language) {
      setLanguage(user.preferred_language);
    }
  }, [lang, user?.preferred_language]);

  useEffect(() => {
    let mounted = true;
    (async () => {
      try {
        const [catRes, langRes] = await Promise.all([
          messageApi.getSupportedCategories(),
          messageApi.getSupportedLanguages(),
        ]);
        if (mounted) {
          if (catRes.categories?.length) setCategories(catRes.categories);
          if (langRes.languages?.length) setLanguages(langRes.languages);
        }
      } catch {
        // Keep built-in lists if offline
      }
    })();
    return () => {
      mounted = false;
    };
  }, []);

  // Restore guest's preserved report visually when they return after auth (do NOT auto-save without confirmation)
  useEffect(() => {
    if (pendingGuestAnalysis && !currentReport) {
      setMessage(pendingGuestAnalysis.input.message);
      setCategory(pendingGuestAnalysis.input.category);
      setLanguage(pendingGuestAnalysis.input.language);
      setSenderInfo(pendingGuestAnalysis.input.sender_information || '');
      setAnalyzedInput(pendingGuestAnalysis.input);
      setCurrentReport(pendingGuestAnalysis.report);
    }
  }, [pendingGuestAnalysis, currentReport]);

  const handleAnalyze = async (e: React.FormEvent) => {
    e.preventDefault();
    setValidationError(null);
    setApiError(null);
    setSaveConfirmationMsg(null);
    setShowGuestAuthPrompt(false);

    if (!message.trim()) {
      setValidationError('Please paste or enter a message to analyze.');
      return;
    }
    if (message.length > MAX_LENGTH) {
      setValidationError(`Message cannot exceed ${MAX_LENGTH.toLocaleString()} characters.`);
      return;
    }

    const payload: MessageInputPayload = {
      message,
      category,
      language,
      sender_information: senderInfo.trim() || null,
      save_to_history: isAuthenticated ? saveToHistory : false,
    };

    setAnalyzing(true);
    try {
      if (typeof navigator !== 'undefined' && !navigator.onLine) {
        const offlineReport = analyzeMessageLocallyOffline(message, category, language);
        setCurrentReport(offlineReport);
        setAnalyzedInput(payload);
        return;
      }
      const result = isAuthenticated
        ? await messageApi.analyzeAuthenticated(payload)
        : await messageApi.analyzeGuest(payload);
      setCurrentReport(result);
      setAnalyzedInput(payload);
      if (!isAuthenticated) {
        addGuestLocalScan(payload, result);
      }
    } catch (err) {
      setApiError(
        err instanceof ApiError ? err.detail : 'Unable to reach the analysis service. Please retry.'
      );
    } finally {
      setAnalyzing(false);
    }
  };

  const handlePasteClipboard = async () => {
    try {
      const text = await navigator.clipboard.readText();
      if (text) {
        setMessage(text);
        setValidationError(null);
      }
    } catch {
      setValidationError('Clipboard read permission unavailable—please paste directly into the box.');
    }
  };

  const handleClear = () => {
    setMessage('');
    setSenderInfo('');
    setValidationError(null);
    setApiError(null);
    setSaveConfirmationMsg(null);
    setShowGuestAuthPrompt(false);
  };

  const handleAnalyzeAnother = () => {
    setCurrentReport(null);
    setAnalyzedInput(null);
    setMessage('');
    setSenderInfo('');
    setValidationError(null);
    setApiError(null);
    setShowGuestAuthPrompt(false);
  };

  const handleSaveClick = async () => {
    if (!analyzedInput || !currentReport) return;

    if (!isAuthenticated) {
      preserveGuestAnalysisForAuth({ input: analyzedInput, report: currentReport });
      setShowGuestAuthPrompt(true);
      return;
    }

    setSavingPending(true);
    setApiError(null);
    try {
      const saved = await messageApi.saveConfirmedAnalysis(analyzedInput);
      setCurrentReport(saved);
      clearPendingGuestAnalysis();
      setSaveConfirmationMsg(t.scanner.savedSuccess);
    } catch (err) {
      setApiError(err instanceof ApiError ? err.detail : 'Could not save analysis.');
    } finally {
      setSavingPending(false);
    }
  };

  const handleDeleteCurrentScan = async (scanId: string) => {
    await messageApi.deleteScan(scanId);
    setCurrentReport(null);
    setAnalyzedInput(null);
    setSaveConfirmationMsg('Saved scan deleted.');
  };

  return (
    <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-8">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 id="main-content" tabIndex={-1} className="text-2xl sm:text-3xl font-extrabold text-slate-900">
            {t.scanner.title}
          </h1>
          <p className="mt-1 text-sm text-slate-600">
            {t.scanner.subtitle}
          </p>
        </div>
        <div className="inline-flex items-center gap-2 px-3 py-1.5 rounded-xl bg-white border border-slate-200 text-xs font-medium text-slate-700">
          <Lock className="w-4 h-4 text-blue-700" aria-hidden="true" />
          {isAuthenticated ? (
            <span>{t.scanner.signedInBadge} ({user?.full_name})</span>
          ) : (
            <span>{t.scanner.guestBadge}</span>
          )}
        </div>
      </div>

      {/* Explicit user confirmation banner after guest-to-user login/registration */}
      {isAuthenticated && pendingGuestAnalysis && currentReport && !currentReport.saved_to_history && (
        <div
          role="region"
          aria-label="Confirm saving preserved guest analysis"
          className="rounded-2xl bg-blue-50 border-2 border-blue-300 p-4 sm:p-5 flex flex-wrap items-center justify-between gap-4"
        >
          <div className="space-y-1 max-w-2xl">
            <h2 className="text-sm font-bold text-blue-950 flex items-center gap-1.5">
              <BookmarkCheck className="w-4 h-4 text-blue-700" aria-hidden="true" />
              <span>Save your preserved guest analysis?</span>
            </h2>
            <p className="text-xs text-blue-900">
              Your message was kept during sign-in. Confirm below if you want to save this report
              permanently to your personal scan history.
            </p>
          </div>
          <div className="flex items-center gap-2">
            <button
              type="button"
              disabled={savingPending}
              onClick={handleSaveClick}
              className="px-4 py-2 rounded-lg bg-blue-700 hover:bg-blue-800 text-white text-xs font-semibold cursor-pointer disabled:opacity-60"
            >
              {savingPending ? 'Saving…' : 'Confirm & Save to History'}
            </button>
            <button
              type="button"
              onClick={clearPendingGuestAnalysis}
              className="px-3 py-2 rounded-lg bg-white hover:bg-slate-100 text-slate-700 border border-slate-300 text-xs font-semibold cursor-pointer"
            >
              Dismiss
            </button>
          </div>
        </div>
      )}

      {saveConfirmationMsg && (
        <div role="status" className="rounded-xl bg-emerald-50 border border-emerald-300 p-3.5 text-sm font-medium text-emerald-900">
          {saveConfirmationMsg}
        </div>
      )}

      {/* Scanner Input Form */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 items-start">
        <form
          onSubmit={handleAnalyze}
          noValidate
          className="lg:col-span-2 bg-white rounded-2xl border border-slate-200 shadow-sm p-5 sm:p-6 space-y-4"
        >
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <div>
              <label htmlFor="scan-category" className="block text-xs font-bold uppercase tracking-wide text-slate-700 mb-1">
                {t.scanner.categoryLabel}
              </label>
              <select
                id="scan-category"
                name="category"
                value={category}
                onChange={(e) => setCategory(e.target.value)}
                className="w-full min-h-[44px] rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900"
              >
                {categories.map((cat) => (
                  <option key={cat} value={cat}>
                    {cat}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label htmlFor="scan-language" className="block text-xs font-bold uppercase tracking-wide text-slate-700 mb-1">
                {t.scanner.languageLabel}
              </label>
              <select
                id="scan-language"
                name="language"
                value={language}
                onChange={(e) => setLanguage(e.target.value)}
                className="w-full min-h-[44px] rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900"
              >
                {languages.map((lang) => (
                  <option key={lang.code} value={lang.code}>
                    {lang.name}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label htmlFor="scan-sender" className="block text-xs font-bold uppercase tracking-wide text-slate-700 mb-1">
                {t.scanner.senderLabel}
              </label>
              <input
                id="scan-sender"
                name="sender_information"
                type="text"
                maxLength={255}
                value={senderInfo}
                onChange={(e) => setSenderInfo(e.target.value)}
                placeholder="+91... or sender@domain.com"
                className="w-full min-h-[44px] rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900"
              />
            </div>
          </div>

          <div>
            <div className="flex items-center justify-between mb-1">
              <label htmlFor="scan-message" className="block text-sm font-bold text-slate-800">
                {t.scanner.messageLabel}
              </label>
              <span className="text-xs text-slate-500">
                {message.length.toLocaleString()} / {MAX_LENGTH.toLocaleString()} chars
              </span>
            </div>
            <textarea
              id="scan-message"
              name="message"
              rows={7}
              required
              value={message}
              aria-invalid={validationError ? 'true' : 'false'}
              aria-describedby={validationError ? 'scan-msg-err' : 'scan-privacy-note'}
              onChange={(e) => {
                setMessage(e.target.value);
                if (validationError && e.target.value.trim()) setValidationError(null);
              }}
              placeholder="Paste the SMS, WhatsApp text, email, job offer, or bank alert here..."
              className="w-full rounded-xl border border-slate-300 bg-white p-3.5 text-sm text-slate-900 leading-relaxed"
            />
            {validationError && (
              <p id="scan-msg-err" role="alert" className="mt-1.5 text-xs font-semibold text-red-700">
                {validationError}
              </p>
            )}
            <div className="mt-2.5">
              <VoiceAssistantBar
                onTranscript={(txt) => setMessage((p) => (p ? `${p} ${txt}` : txt))}
                textToRead={currentReport?.explanation}
              />
            </div>
          </div>

          {isAuthenticated && (
            <label className="inline-flex items-center gap-2 text-xs sm:text-sm text-slate-700 cursor-pointer">
              <input
                type="checkbox"
                checked={saveToHistory}
                onChange={(e) => setSaveToHistory(e.target.checked)}
                className="w-4 h-4 accent-blue-700"
              />
              <span>{t.scanner.saveToHistoryLabel}</span>
            </label>
          )}

          {apiError && (
            <div role="alert" className="rounded-xl bg-red-50 border border-red-300 p-3 text-sm text-red-900 font-medium">
              {apiError}
            </div>
          )}

          <div className="flex flex-wrap items-center gap-3 pt-1">
            <button
              type="submit"
              disabled={analyzing}
              className="inline-flex items-center gap-2 px-5 py-3 rounded-xl bg-blue-700 hover:bg-blue-800 text-white text-sm font-semibold cursor-pointer disabled:opacity-60"
            >
              <ScanSearch className="w-4 h-4" aria-hidden="true" />
              <span>{analyzing ? t.scanner.analyzingBtn : t.scanner.analyzeBtn}</span>
            </button>

            <button
              type="button"
              onClick={handlePasteClipboard}
              className="inline-flex items-center gap-1.5 px-4 py-3 rounded-xl bg-slate-100 hover:bg-slate-200 text-slate-800 text-sm font-semibold cursor-pointer"
            >
              <ClipboardPaste className="w-4 h-4" aria-hidden="true" />
              <span>{t.scanner.pasteBtn}</span>
            </button>

            <button
              type="button"
              onClick={handleClear}
              className="inline-flex items-center gap-1.5 px-4 py-3 rounded-xl bg-slate-100 hover:bg-slate-200 text-slate-800 text-sm font-semibold cursor-pointer"
            >
              <Eraser className="w-4 h-4" aria-hidden="true" />
              <span>{t.scanner.clearBtn}</span>
            </button>
          </div>

          <p id="scan-privacy-note" className="text-xs text-slate-500 flex items-start gap-1.5 pt-1">
            <Info className="w-4 h-4 text-slate-400 shrink-0 mt-0.5" aria-hidden="true" />
            <span>{t.scanner.privacyNote}</span>
          </p>
        </form>

        {/* Right rail: Real Recent Scans & Cross-Channel Guidance */}
        <aside className="space-y-4">
          <div className="bg-[#0B1220] text-slate-100 rounded-2xl border border-slate-800 p-5 shadow-xs space-y-2.5">
            <h2 className="text-sm font-bold text-blue-300 flex items-center gap-1.5">
              <Sparkles className="w-4 h-4" aria-hidden="true" />
              <span>{t.scanner.checksHeading}</span>
            </h2>
            <ul className="text-xs text-slate-300 space-y-1.5 list-disc pl-4">
              {t.scanner.checksBullets.map((item) => (
                <li key={item}>{item}</li>
              ))}
            </ul>
          </div>

          {!isAuthenticated ? (
            <div className="bg-white rounded-2xl border border-slate-200 p-5 shadow-xs space-y-3">
              <div className="flex items-center justify-between">
                <h2 className="text-sm font-bold text-slate-900">Temporary Guest Scans</h2>
                {guestLocalScans.length > 0 && (
                  <button
                    type="button"
                    onClick={clearGuestLocalScans}
                    className="text-xs text-red-700 hover:underline inline-flex items-center gap-1 cursor-pointer"
                  >
                    <Trash2 className="w-3 h-3" aria-hidden="true" />
                    <span>Clear</span>
                  </button>
                )}
              </div>
              {guestLocalScans.length === 0 ? (
                <p className="text-xs text-slate-500">
                  Your recent guest scans appear temporarily in this browser tab only.
                </p>
              ) : (
                <ul className="space-y-2 max-h-60 overflow-y-auto">
                  {guestLocalScans.map((item) => (
                    <li key={item.id}>
                      <button
                        type="button"
                        onClick={() => {
                          setMessage(item.input.message);
                          setCategory(item.input.category);
                          setLanguage(item.input.language);
                          setSenderInfo(item.input.sender_information || '');
                          setAnalyzedInput(item.input);
                          setCurrentReport(item.report);
                        }}
                        className="w-full text-left p-2.5 rounded-lg border border-slate-200 hover:bg-slate-50 text-xs cursor-pointer"
                      >
                        <div className="font-bold text-slate-900 truncate">
                          {item.report.risk_category} ({item.report.risk_score}/100)
                        </div>
                        <div className="text-slate-600 truncate mt-0.5">{item.input.message}</div>
                      </button>
                    </li>
                  ))}
                </ul>
              )}
              <div className="pt-2 border-t border-slate-200 text-xs text-slate-600">
                Want permanent cloud history?{' '}
                <Link to="/register" className="text-blue-700 font-semibold hover:underline">
                  Create free account
                </Link>
              </div>
            </div>
          ) : (
            <div className="bg-white rounded-2xl border border-slate-200 p-5 shadow-xs space-y-2">
              <h2 className="text-sm font-bold text-slate-900">Cloud Scan History</h2>
              <p className="text-xs text-slate-600">
                Manage saved reports, filter by risk, or submit accuracy feedback.
              </p>
              <Link
                to="/history"
                className="inline-block mt-1 text-xs font-semibold text-blue-700 hover:underline"
              >
                Open Scan History →
              </Link>
            </div>
          )}
        </aside>
      </div>

      {/* Guest Save Prompt Modal */}
      {showGuestAuthPrompt && !isAuthenticated && (
        <div
          role="dialog"
          aria-modal="true"
          aria-labelledby="guest-save-dialog-title"
          className="fixed inset-0 z-50 bg-slate-950/60 flex items-center justify-center p-4"
        >
          <div className="bg-white rounded-2xl max-w-md w-full p-6 shadow-xl border border-slate-200 space-y-4">
            <h2 id="guest-save-dialog-title" className="text-lg font-bold text-slate-900">
              Sign in or Register to Save Analysis
            </h2>
            <p className="text-sm text-slate-600">
              Guest Mode does not store scans on our servers. Your current analysis is preserved—create
              an account or log in to confirm saving it to your cloud history.
            </p>
            <div className="flex flex-wrap gap-2.5 pt-2">
              <button
                type="button"
                onClick={() => navigate('/register')}
                className="flex-1 px-4 py-2.5 rounded-xl bg-blue-700 hover:bg-blue-800 text-white text-sm font-semibold cursor-pointer"
              >
                Register &amp; Save
              </button>
              <button
                type="button"
                onClick={() => navigate('/login')}
                className="flex-1 px-4 py-2.5 rounded-xl bg-slate-900 hover:bg-slate-800 text-white text-sm font-semibold cursor-pointer"
              >
                Log In
              </button>
              <button
                type="button"
                onClick={() => setShowGuestAuthPrompt(false)}
                className="w-full px-4 py-2 rounded-xl bg-slate-100 hover:bg-slate-200 text-slate-700 text-xs font-semibold cursor-pointer"
              >
                Continue as Guest
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Results View */}
      {currentReport && analyzedInput && (
        <div className="space-y-4">
          <AnalysisReportCard
            report={currentReport}
            originalMessage={analyzedInput.message}
            isAuthenticated={isAuthenticated}
            onAnalyzeAnother={handleAnalyzeAnother}
            onSaveClick={!currentReport.saved_to_history ? handleSaveClick : undefined}
            onDeleteScan={isAuthenticated ? handleDeleteCurrentScan : undefined}
            isSaving={savingPending}
          />
          <CrossChannelFollowUpPanel
            correlationText={`${analyzedInput.message} ${analyzedInput.sender_information || ''}`}
            excludeRecordId={currentReport.scan_id}
            evidenceType="message_scan"
            evidenceLabel={`${currentReport.message_category} (${currentReport.risk_category})`}
            suspectedCategory={currentReport.message_category}
          />
        </div>
      )}
    </div>
  );
};
