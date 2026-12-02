import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import {
  BookmarkPlus,
  Check,
  CheckCircle2,
  Copy,
  Flag,
  History,
  Link2,
  MailWarning,
  RotateCcw,
  ShieldAlert,
  Trash2,
} from 'lucide-react';
import { useLanguage } from '../context/LanguageContext';
import type { FeedbackType, MessageAnalysisResponse } from '../types/api';
import { messageApi } from '../services/apiClient';
import { HighlightedMessageViewer } from './HighlightedMessageViewer';
import { RiskBadge } from './RiskBadge';

interface AnalysisReportCardProps {
  report: MessageAnalysisResponse;
  originalMessage: string;
  isAuthenticated: boolean;
  onAnalyzeAnother: () => void;
  onSaveClick?: () => void;
  onDeleteScan?: (scanId: string) => Promise<void>;
  isSaving?: boolean;
}

export const AnalysisReportCard: React.FC<AnalysisReportCardProps> = ({
  report,
  originalMessage,
  isAuthenticated,
  onAnalyzeAnother,
  onSaveClick,
  onDeleteScan,
  isSaving = false,
}) => {
  const { t } = useLanguage();
  const [copied, setCopied] = useState(false);
  const [feedbackOpen, setFeedbackOpen] = useState(false);
  const [feedbackType, setFeedbackType] = useState<FeedbackType>('accurate');
  const [feedbackComment, setFeedbackComment] = useState('');
  const [feedbackStatus, setFeedbackStatus] = useState<string | null>(null);
  const [feedbackError, setFeedbackError] = useState<string | null>(null);
  const [submittingFeedback, setSubmittingFeedback] = useState(false);
  const [deleting, setDeleting] = useState(false);

  const borderTone =
    report.risk_category === 'HIGH RISK'
      ? 'border-red-300 bg-red-50/40'
      : report.risk_category === 'SUSPICIOUS INDICATORS FOUND'
      ? 'border-amber-300 bg-amber-50/40'
      : 'border-emerald-300 bg-emerald-50/30';

  const handleCopyReport = async () => {
    const formatted = [
      `ScamShield AI — Analysis Report`,
      `Risk Status: ${report.risk_category}`,
      `Risk Score: ${report.risk_score}/100 | Confidence: ${Math.round(report.confidence * 100)}% | Evidence: ${report.evidence_strength}`,
      `Category: ${report.message_category} | Detected Language: ${report.detected_language}`,
      `Analyzed At: ${new Date(report.analyzed_at).toLocaleString()}`,
      ``,
      `Explanation:`,
      report.explanation,
      ``,
      `Recommended Actions:`,
      ...report.recommendations.recommended_actions.map((a) => `- ${a}`),
      ``,
      `What to Avoid:`,
      ...report.recommendations.actions_to_avoid.map((a) => `- ${a}`),
      ``,
      `Limitations:`,
      ...report.limitations.map((l) => `- ${l}`),
    ].join('\n');

    try {
      await navigator.clipboard.writeText(formatted);
      setCopied(true);
      setTimeout(() => setCopied(false), 2500);
    } catch {
      setCopied(false);
    }
  };

  const handleFeedbackSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!report.scan_id) return;
    setSubmittingFeedback(true);
    setFeedbackError(null);
    setFeedbackStatus(null);
    try {
      await messageApi.submitFeedback({
        scan_id: report.scan_id,
        feedback_type: feedbackType,
        comment: feedbackComment.trim() || undefined,
      });
      setFeedbackStatus('Thank you. Your feedback has been recorded.');
      setFeedbackComment('');
    } catch (err) {
      setFeedbackError(err instanceof Error ? err.message : 'Unable to submit feedback.');
    } finally {
      setSubmittingFeedback(false);
    }
  };

  const handleDelete = async () => {
    if (!report.scan_id || !onDeleteScan) return;
    setDeleting(true);
    try {
      await onDeleteScan(report.scan_id);
    } finally {
      setDeleting(false);
    }
  };

  return (
    <section
      aria-labelledby="analysis-report-heading"
      className={`rounded-2xl border-2 p-5 sm:p-6 shadow-sm bg-white ${borderTone}`}
    >
      <div className="flex flex-wrap items-start justify-between gap-4 border-b border-slate-200 pb-4">
        <div>
          <p className="text-xs font-semibold uppercase tracking-wider text-slate-500 mb-1.5">
            {t.report.headingLabel}
          </p>
          <h2 id="analysis-report-heading" className="sr-only">
            Analysis Report
          </h2>
          <RiskBadge category={report.risk_category} />
        </div>

        <div className="flex flex-wrap items-center gap-2 text-xs text-slate-700">
          <span className="px-2.5 py-1 rounded-md bg-white border border-slate-200 font-medium">
            {report.analysis_method === 'ai-assisted' ? t.report.aiMethod : t.report.ruleMethod}
          </span>
          <span className="px-2.5 py-1 rounded-md bg-white border border-slate-200 font-medium">
            {t.report.languageLabel}: {report.detected_language}
          </span>
          <span className="px-2.5 py-1 rounded-md bg-white border border-slate-200 font-medium">
            {new Date(report.analyzed_at).toLocaleString()}
          </span>
        </div>
      </div>

      {/* Clear plain-language message when not flagged as scam */}
      {report.risk_category === 'NO KNOWN RED FLAGS YET — STAY CAUTIOUS' && (
        <div className="mt-4 rounded-xl bg-emerald-50 border border-emerald-300 p-3.5 text-xs sm:text-sm font-medium text-emerald-950 flex items-start gap-2.5">
          <CheckCircle2 className="w-5 h-5 text-emerald-700 shrink-0 mt-0.5" aria-hidden="true" />
          <span>{t.report.notScamCallout}</span>
        </div>
      )}

      {/* Metrics row */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 my-5">
        <div className="bg-white rounded-xl border border-slate-200 p-3.5">
          <div className="text-xs text-slate-500 font-medium">{t.report.riskScore}</div>
          <div className="text-2xl font-bold text-slate-900 mt-0.5">{report.risk_score}/100</div>
          <div className="w-full h-2 bg-slate-100 rounded-full mt-2 overflow-hidden">
            <div
              className={`h-full rounded-full ${
                report.risk_score >= 60
                  ? 'bg-red-600'
                  : report.risk_score >= 25
                  ? 'bg-amber-500'
                  : 'bg-emerald-600'
              }`}
              style={{ width: `${report.risk_score}%` }}
            />
          </div>
        </div>
        <div className="bg-white rounded-xl border border-slate-200 p-3.5">
          <div className="text-xs text-slate-500 font-medium">{t.report.confidence}</div>
          <div className="text-2xl font-bold text-slate-900 mt-0.5">
            {Math.round(report.confidence * 100)}%
          </div>
          <p className="text-xs text-slate-500 mt-1">{t.report.confidenceSub}</p>
        </div>
        <div className="bg-white rounded-xl border border-slate-200 p-3.5">
          <div className="text-xs text-slate-500 font-medium">{t.report.evidenceStrength}</div>
          <div className="text-2xl font-bold text-slate-900 capitalize mt-0.5">
            {report.evidence_strength}
          </div>
          <p className="text-xs text-slate-500 mt-1">
            {report.detected_indicators.length} {t.report.indicatorsSuffix}
          </p>
        </div>
      </div>

      {/* Explanation */}
      <div className="bg-white rounded-xl border border-slate-200 p-4 mb-4">
        <h3 className="text-sm font-bold text-slate-900 mb-1.5">{t.report.explanationTitle}</h3>
        <p className="text-sm text-slate-700 leading-relaxed">{report.explanation}</p>
      </div>

      {/* Highlighted Message */}
      <div className="bg-white rounded-xl border border-slate-200 p-4 mb-4">
        <div className="flex items-center justify-between gap-2 mb-2">
          <h3 className="text-sm font-bold text-slate-900">{t.report.submittedTitle}</h3>
          <span className="text-xs text-slate-500">
            {report.highlighted_phrases.length} {t.report.highlightedCount}
          </span>
        </div>
        <div className="bg-slate-50 rounded-lg p-3 border border-slate-200">
          <HighlightedMessageViewer text={originalMessage} phrases={report.highlighted_phrases} />
        </div>
      </div>

      {/* Detected Indicators */}
      {report.detected_indicators.length > 0 && (
        <div className="bg-white rounded-xl border border-slate-200 p-4 mb-4">
          <h3 className="text-sm font-bold text-slate-900 mb-3">{t.report.indicatorsTitle}</h3>
          <ul className="space-y-2.5">
            {report.detected_indicators.map((ind, idx) => (
              <li
                key={`${ind.code}-${idx}`}
                className="p-3 rounded-lg bg-slate-50 border border-slate-200 text-sm"
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="font-semibold text-slate-900">{ind.title}</span>
                  <span
                    className={`text-xs uppercase font-bold px-2 py-0.5 rounded ${
                      ind.severity === 'high'
                        ? 'bg-red-100 text-red-800'
                        : ind.severity === 'medium'
                        ? 'bg-amber-100 text-amber-800'
                        : 'bg-slate-200 text-slate-700'
                    }`}
                  >
                    {ind.severity}
                  </span>
                </div>
                <p className="text-slate-600 text-xs sm:text-sm mt-1">{ind.description}</p>
                {ind.matched_evidence.length > 0 && (
                  <p className="text-xs text-slate-500 mt-1.5">
                    Matched: <span className="font-mono text-slate-700">{ind.matched_evidence.join(', ')}</span>
                  </p>
                )}
              </li>
            ))}
          </ul>
        </div>
      )}

      {/* Sender & URL Warnings */}
      {(report.sender_warnings.length > 0 || report.url_warnings.length > 0) && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-4">
          {report.sender_warnings.length > 0 && (
            <div className="bg-white rounded-xl border border-amber-200 p-4">
              <h3 className="text-sm font-bold text-amber-950 flex items-center gap-1.5 mb-2">
                <MailWarning className="w-4 h-4 text-amber-700" aria-hidden="true" />
                <span>Sender Warnings</span>
              </h3>
              <ul className="space-y-2 text-xs sm:text-sm text-slate-700">
                {report.sender_warnings.map((w, i) => (
                  <li key={i} className="bg-amber-50/70 rounded-lg p-2.5 border border-amber-200">
                    <div className="font-mono text-xs text-slate-900 font-semibold">{w.sender}</div>
                    <div className="mt-0.5">{w.reason}</div>
                  </li>
                ))}
              </ul>
            </div>
          )}

          {report.url_warnings.length > 0 && (
            <div className="bg-white rounded-xl border border-red-200 p-4">
              <h3 className="text-sm font-bold text-red-950 flex items-center gap-1.5 mb-2">
                <Link2 className="w-4 h-4 text-red-700" aria-hidden="true" />
                <span>Suspicious Link Analysis</span>
              </h3>
              <ul className="space-y-2 text-xs sm:text-sm text-slate-700">
                {report.url_warnings.map((w, i) => (
                  <li key={i} className="bg-red-50/70 rounded-lg p-2.5 border border-red-200">
                    <div className="font-mono text-xs break-all text-slate-900 font-semibold">
                      {w.url}
                    </div>
                    <div className="mt-0.5">{w.reason}</div>
                  </li>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}

      {/* Recommendations & Avoid */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-4">
        <div className="bg-white rounded-xl border border-emerald-200 p-4">
          <h3 className="text-sm font-bold text-emerald-950 mb-2">{t.report.recommendedTitle}</h3>
          <ul className="list-disc pl-4 space-y-1.5 text-xs sm:text-sm text-slate-700">
            {report.recommendations.recommended_actions.map((item, idx) => (
              <li key={idx}>{item}</li>
            ))}
          </ul>
        </div>

        <div className="bg-white rounded-xl border border-red-200 p-4">
          <h3 className="text-sm font-bold text-red-950 mb-2">{t.report.avoidTitle}</h3>
          <ul className="list-disc pl-4 space-y-1.5 text-xs sm:text-sm text-slate-700">
            {report.recommendations.actions_to_avoid.map((item, idx) => (
              <li key={idx}>{item}</li>
            ))}
          </ul>
        </div>
      </div>

      {/* Honest Limitations */}
      <div className="bg-slate-900 text-slate-200 rounded-xl p-4 mb-5">
        <h3 className="text-xs font-bold uppercase tracking-wider text-amber-300 flex items-center gap-1.5 mb-1.5">
          <ShieldAlert className="w-4 h-4" aria-hidden="true" />
          <span>{t.report.limitationsTitle}</span>
        </h3>
        <ul className="list-disc pl-4 space-y-1 text-xs text-slate-300">
          {report.limitations.map((lim, idx) => (
            <li key={idx}>{lim}</li>
          ))}
        </ul>
      </div>

      {/* Action Buttons */}
      <div className="flex flex-wrap items-center gap-2.5">
        <button
          type="button"
          onClick={handleCopyReport}
          className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-slate-900 hover:bg-slate-800 text-white text-xs sm:text-sm font-semibold cursor-pointer"
        >
          {copied ? <Check className="w-4 h-4 text-emerald-400" /> : <Copy className="w-4 h-4" />}
          <span>{copied ? t.report.copiedBtn : t.report.copyBtn}</span>
        </button>

        {onSaveClick && (
          <button
            type="button"
            disabled={isSaving || report.saved_to_history}
            onClick={onSaveClick}
            className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-blue-700 hover:bg-blue-800 disabled:bg-emerald-700 text-white text-xs sm:text-sm font-semibold cursor-pointer disabled:cursor-default"
          >
            <BookmarkPlus className="w-4 h-4" aria-hidden="true" />
            <span>
              {report.saved_to_history
                ? t.report.savedBtn
                : isSaving
                ? 'Saving…'
                : t.report.saveBtn}
            </span>
          </button>
        )}

        <button
          type="button"
          onClick={onAnalyzeAnother}
          className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-white hover:bg-slate-100 text-slate-800 border border-slate-300 text-xs sm:text-sm font-semibold cursor-pointer"
        >
          <RotateCcw className="w-4 h-4" aria-hidden="true" />
          <span>{t.report.analyzeAnotherBtn}</span>
        </button>

        {isAuthenticated && report.saved_to_history && report.scan_id && (
          <>
            <Link
              to="/history"
              className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-slate-100 hover:bg-slate-200 text-slate-800 text-xs sm:text-sm font-medium"
            >
              <History className="w-4 h-4" aria-hidden="true" />
              <span>{t.nav.history}</span>
            </Link>

            <button
              type="button"
              onClick={() => setFeedbackOpen((v) => !v)}
              className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-amber-50 hover:bg-amber-100 text-amber-900 border border-amber-300 text-xs sm:text-sm font-medium cursor-pointer"
            >
              <Flag className="w-4 h-4" aria-hidden="true" />
              <span>Submit Feedback / Report Classification</span>
            </button>

            {onDeleteScan && (
              <button
                type="button"
                disabled={deleting}
                onClick={handleDelete}
                className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-red-50 hover:bg-red-100 text-red-800 border border-red-300 text-xs sm:text-sm font-medium cursor-pointer"
              >
                <Trash2 className="w-4 h-4" aria-hidden="true" />
                <span>{deleting ? 'Deleting…' : t.report.deleteBtn}</span>
              </button>
            )}
          </>
        )}
      </div>

      {/* Feedback Panel */}
      {feedbackOpen && report.scan_id && (
        <form
          onSubmit={handleFeedbackSubmit}
          className="mt-4 p-4 rounded-xl bg-white border border-slate-200 space-y-3"
        >
          <h4 className="text-sm font-bold text-slate-900">Report Classification Feedback</h4>
          <div className="flex flex-wrap gap-3 text-xs sm:text-sm">
            {(
              [
                { value: 'accurate', label: 'Accurate' },
                { value: 'false_positive', label: 'False Positive (Legit message flagged)' },
                { value: 'false_negative', label: 'Missed Scam (False Negative)' },
              ] as const
            ).map((opt) => (
              <label key={opt.value} className="inline-flex items-center gap-1.5 cursor-pointer">
                <input
                  type="radio"
                  name="feedback_type"
                  checked={feedbackType === opt.value}
                  onChange={() => setFeedbackType(opt.value)}
                />
                <span>{opt.label}</span>
              </label>
            ))}
          </div>
          <div>
            <label htmlFor="feedback-comment" className="block text-xs font-medium text-slate-700 mb-1">
              Optional Note
            </label>
            <textarea
              id="feedback-comment"
              rows={2}
              maxLength={1000}
              value={feedbackComment}
              onChange={(e) => setFeedbackComment(e.target.value)}
              placeholder="Explain why you think this assessment should be reviewed..."
              className="w-full rounded-lg border border-slate-300 p-2 text-sm"
            />
          </div>
          {feedbackStatus && (
            <p role="status" className="text-xs font-semibold text-emerald-700">
              {feedbackStatus}
            </p>
          )}
          {feedbackError && (
            <p role="alert" className="text-xs font-semibold text-red-700">
              {feedbackError}
            </p>
          )}
          <button
            type="submit"
            disabled={submittingFeedback}
            className="px-4 py-2 rounded-lg bg-slate-900 text-white text-xs font-semibold cursor-pointer disabled:opacity-60"
          >
            {submittingFeedback ? 'Submitting…' : 'Send Feedback'}
          </button>
        </form>
      )}
    </section>
  );
};
