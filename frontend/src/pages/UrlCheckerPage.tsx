import React, { useState } from 'react';
import { GlobeLock, Link2, ShieldAlert } from 'lucide-react';
import { CrossChannelFollowUpPanel } from '../components/CrossChannelFollowUpPanel';
import { RiskBadge } from '../components/RiskBadge';
import { useAuth } from '../context/AuthContext';
import { useLanguage } from '../context/LanguageContext';
import { ApiError, urlApi } from '../services/apiClient';
import type { RiskCategory, URLAnalysisResponse } from '../types/api';

export const UrlCheckerPage: React.FC = () => {
  const { isAuthenticated } = useAuth();
  const { t } = useLanguage();
  const [urlInput, setUrlInput] = useState('');
  const [contextNote, setContextNote] = useState('');
  const [result, setResult] = useState<URLAnalysisResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const handleAnalyze = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    if (!urlInput.trim()) {
      setError('Enter a URL to inspect.');
      return;
    }
    setLoading(true);
    try {
      const payload = {
        url: urlInput.trim(),
        context_note: contextNote.trim() || undefined,
        save_to_history: isAuthenticated,
      };
      const res = isAuthenticated
        ? await urlApi.analyzeAuthenticated(payload)
        : await urlApi.analyzeGuest(payload);
      setResult(res);
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : 'Unable to analyze URL.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="max-w-5xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-6">
      <div>
        <h1 id="main-content" tabIndex={-1} className="text-2xl sm:text-3xl font-extrabold text-slate-900 flex items-center gap-2.5">
          <GlobeLock className="w-7 h-7 text-blue-700" aria-hidden="true" />
          <span>{t.links.title}</span>
        </h1>
        <p className="text-sm text-slate-600 mt-1">{t.links.subtitle}</p>
      </div>

      <form onSubmit={handleAnalyze} noValidate className="bg-white rounded-2xl border border-slate-200 shadow-xs p-5 sm:p-6 space-y-4">
        <div>
          <label htmlFor="url-input" className="block text-sm font-bold text-slate-800 mb-1">
            {t.links.urlLabel}
          </label>
          <input
            id="url-input"
            type="text"
            spellCheck={false}
            value={urlInput}
            onChange={(e) => setUrlInput(e.target.value)}
            placeholder="https://example.com/verify or bit.ly/..."
            className="w-full min-h-[48px] rounded-xl border border-slate-300 px-3.5 py-2.5 font-mono text-sm"
          />
        </div>

        <div>
          <label htmlFor="url-context" className="block text-xs font-bold uppercase text-slate-700 mb-1">
            {t.links.contextLabel}
          </label>
          <input
            id="url-context"
            type="text"
            value={contextNote}
            onChange={(e) => setContextNote(e.target.value)}
            placeholder="e.g., Received in SMS claiming SBI KYC update"
            className="w-full min-h-[44px] rounded-xl border border-slate-300 px-3.5 py-2 text-sm"
          />
        </div>

        {error && (
          <p role="alert" className="text-sm font-semibold text-red-700 bg-red-50 border border-red-200 rounded-xl p-3">
            {error}
          </p>
        )}

        <button
          type="submit"
          disabled={loading}
          className="inline-flex items-center gap-2 px-5 py-3 rounded-xl bg-blue-700 hover:bg-blue-800 text-white text-sm font-semibold cursor-pointer disabled:opacity-60"
        >
          <Link2 className="w-4 h-4" aria-hidden="true" />
          <span>{loading ? t.links.submittingBtn : t.links.submitBtn}</span>
        </button>
      </form>

      {result && (
        <section className="bg-white rounded-2xl border-2 border-slate-200 p-6 space-y-4 shadow-sm">
          <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 pb-4">
            <RiskBadge category={result.risk_category as RiskCategory} />
            <span className="text-xs font-semibold text-slate-600">
              Score: {result.risk_score}/100 • Host: {result.hostname} • HTTPS:{' '}
              {result.is_https ? 'Yes' : 'No'}
            </span>
          </div>

          <p className="text-sm text-slate-800">{result.explanation}</p>

          {result.detected_indicators.length > 0 && (
            <ul className="space-y-2">
              {result.detected_indicators.map((ind, idx) => (
                <li key={idx} className="p-3 rounded-xl bg-slate-50 border border-slate-200 text-sm">
                  <div className="font-bold text-slate-900">{ind.title}</div>
                  <div className="text-xs text-slate-600 mt-0.5">{ind.detail}</div>
                </li>
              ))}
            </ul>
          )}

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="rounded-xl bg-emerald-50 border border-emerald-200 p-4">
              <h2 className="text-sm font-bold text-emerald-950 mb-1.5">{t.links.recommendedTitle}</h2>
              <ul className="list-disc pl-4 space-y-1 text-xs sm:text-sm text-slate-800">
                {result.recommended_actions.map((a, i) => (
                  <li key={i}>{a}</li>
                ))}
              </ul>
            </div>
            <div className="rounded-xl bg-red-50 border border-red-200 p-4">
              <h2 className="text-sm font-bold text-red-950 mb-1.5">{t.links.avoidTitle}</h2>
              <ul className="list-disc pl-4 space-y-1 text-xs sm:text-sm text-slate-800">
                {result.actions_to_avoid.map((a, i) => (
                  <li key={i}>{a}</li>
                ))}
              </ul>
            </div>
          </div>

          <div className="rounded-xl bg-slate-900 text-slate-200 p-4 text-xs flex items-start gap-2">
            <ShieldAlert className="w-4 h-4 text-amber-400 shrink-0 mt-0.5" aria-hidden="true" />
            <ul className="list-disc pl-4 space-y-1">
              {result.limitations.map((l, i) => (
                <li key={i}>{l}</li>
              ))}
            </ul>
          </div>
          <CrossChannelFollowUpPanel
            correlationText={`${result.submitted_url} ${result.normalized_url}`}
            excludeRecordId={result.scan_id}
            evidenceType="url"
            evidenceLabel={result.hostname}
            suspectedCategory="Suspicious URL"
          />
        </section>
      )}
    </div>
  );
};
