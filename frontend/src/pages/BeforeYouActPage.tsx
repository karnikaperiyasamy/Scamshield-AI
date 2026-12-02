import React, { useState } from 'react';
import { ShieldAlert, ShieldQuestion } from 'lucide-react';
import { RiskBadge } from '../components/RiskBadge';
import { useAuth } from '../context/AuthContext';
import { useLanguage } from '../context/LanguageContext';
import { ApiError, beforeYouActApi } from '../services/apiClient';
import type { BeforeYouActResponse, RiskCategory } from '../types/api';
import { VoiceAssistantBar } from '../components/extensions/VoiceAssistantBar';
import { RealTimeSafetyFlowsPanel } from '../components/extensions/RealTimeSafetyFlowsPanel';

export const BeforeYouActPage: React.FC = () => {
  const { isAuthenticated } = useAuth();
  const { t } = useLanguage();

  const [scenarioType, setScenarioType] = useState('payment_request');
  const [situation, setSituation] = useState('');
  const [channel, setChannel] = useState('');
  const [amountInvolved, setAmountInvolved] = useState('');
  const [result, setResult] = useState<BeforeYouActResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    if (situation.trim().length < 5) {
      setError('Please describe the situation in at least a few words.');
      return;
    }
    setLoading(true);
    try {
      const payload = {
        scenario_type: scenarioType,
        situation: situation.trim(),
        channel: channel.trim() || undefined,
        amount_involved: amountInvolved.trim() || undefined,
        save_to_history: isAuthenticated,
      };
      const res = isAuthenticated
        ? await beforeYouActApi.evaluateAuthenticated(payload)
        : await beforeYouActApi.evaluateGuest(payload);
      setResult(res);
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : 'Unable to evaluate scenario right now.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="max-w-5xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-6">
      <div>
        <h1 id="main-content" tabIndex={-1} className="text-2xl sm:text-3xl font-extrabold text-slate-900 flex items-center gap-2.5">
          <ShieldQuestion className="w-7 h-7 text-blue-700" aria-hidden="true" />
          <span>{t.bya.title}</span>
        </h1>
        <p className="text-sm text-slate-600 mt-1">{t.bya.subtitle}</p>
      </div>

      <form onSubmit={handleSubmit} noValidate className="bg-white rounded-2xl border border-slate-200 shadow-xs p-5 sm:p-6 space-y-4">
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          <div className="sm:col-span-2">
            <label htmlFor="bya-scenario" className="block text-xs font-bold uppercase text-slate-700 mb-1">
              {t.bya.askLabel}
            </label>
            <select
              id="bya-scenario"
              value={scenarioType}
              onChange={(e) => setScenarioType(e.target.value)}
              className="w-full min-h-[44px] rounded-xl border border-slate-300 px-3 py-2 text-sm bg-white"
            >
              {t.bya.scenarios.map((s) => (
                <option key={s.value} value={s.value}>
                  {s.label}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label htmlFor="bya-channel" className="block text-xs font-bold uppercase text-slate-700 mb-1">
              {t.bya.channelLabel}
            </label>
            <input
              id="bya-channel"
              type="text"
              value={channel}
              onChange={(e) => setChannel(e.target.value)}
              placeholder="WhatsApp, Phone Call, SMS..."
              className="w-full min-h-[44px] rounded-xl border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          <div className="sm:col-span-2">
            <label htmlFor="bya-situation" className="block text-sm font-bold text-slate-800 mb-1">
              {t.bya.situationLabel}
            </label>
            <textarea
              id="bya-situation"
              rows={4}
              value={situation}
              onChange={(e) => setSituation(e.target.value)}
              placeholder="Example: Someone claiming to be from FedEx/CBI says my parcel has illegal items and asked me to stay on a video call and transfer a security deposit..."
              className="w-full rounded-xl border border-slate-300 p-3 text-sm"
            />
          </div>
          <div>
            <label htmlFor="bya-amount" className="block text-sm font-bold text-slate-800 mb-1">
              {t.bya.amountLabel}
            </label>
            <input
              id="bya-amount"
              type="text"
              value={amountInvolved}
              onChange={(e) => setAmountInvolved(e.target.value)}
              placeholder="e.g., Rs 5,000"
              className="w-full min-h-[44px] rounded-xl border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
        </div>

        <VoiceAssistantBar
          onTranscript={(spoken) => setSituation((p) => (p ? `${p} ${spoken}` : spoken))}
          textToRead={result?.explanation}
        />

        {error && (
          <p role="alert" className="text-sm font-semibold text-red-700 bg-red-50 border border-red-200 rounded-xl p-3">
            {error}
          </p>
        )}

        <button
          type="submit"
          disabled={loading}
          className="px-5 py-3 rounded-xl bg-blue-700 hover:bg-blue-800 text-white text-sm font-semibold cursor-pointer disabled:opacity-60"
        >
          {loading ? t.bya.submittingBtn : t.bya.submitBtn}
        </button>
      </form>

      {result && (
        <section className="bg-white rounded-2xl border-2 border-slate-200 p-6 space-y-5 shadow-sm">
          <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 pb-4">
            <RiskBadge category={result.risk_category as RiskCategory} />
            <span className="text-xs font-semibold text-slate-600">
              {t.report.riskScore}: {result.risk_score}/100 • {t.report.confidence}: {Math.round(result.confidence * 100)}%
            </span>
          </div>

          <p className="text-sm text-slate-800 leading-relaxed">{result.explanation}</p>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="rounded-xl bg-emerald-50 border border-emerald-200 p-4">
              <h2 className="text-sm font-bold text-emerald-950 mb-2">{t.bya.adviceTitle}</h2>
              <ul className="list-disc pl-4 space-y-1.5 text-xs sm:text-sm text-slate-800">
                {result.immediate_safety_advice.map((item, i) => (
                  <li key={i}>{item}</li>
                ))}
              </ul>
            </div>
            <div className="rounded-xl bg-red-50 border border-red-200 p-4">
              <h2 className="text-sm font-bold text-red-950 mb-2">{t.bya.notToDoTitle}</h2>
              <ul className="list-disc pl-4 space-y-1.5 text-xs sm:text-sm text-slate-800">
                {result.what_not_to_do.map((item, i) => (
                  <li key={i}>{item}</li>
                ))}
              </ul>
            </div>
          </div>

          <div className="rounded-xl bg-blue-50 border border-blue-200 p-4">
            <h2 className="text-sm font-bold text-blue-950 mb-2">{t.bya.verifyTitle}</h2>
            <ul className="list-disc pl-4 space-y-1 text-xs sm:text-sm text-slate-800">
              {result.safer_verification_steps.map((s, i) => (
                <li key={i}>{s}</li>
              ))}
            </ul>
          </div>

          <div className="rounded-xl bg-[#0B1220] text-slate-100 p-4 space-y-2">
            <h2 className="text-xs font-bold uppercase tracking-wider text-blue-300 flex items-center gap-1.5">
              <ShieldAlert className="w-4 h-4" aria-hidden="true" />
              <span>{t.emergency.helplineAction}</span>
            </h2>
            <ul className="text-xs space-y-1">
              {result.official_resources.map((r) => (
                <li key={r.name}>
                  <strong>{r.name}</strong> ({r.contact}) — {r.purpose}
                </li>
              ))}
            </ul>
            <ul className="text-[11px] text-slate-300 list-disc pl-4 pt-1">
              {result.limitations.map((l, i) => (
                <li key={i}>{l}</li>
              ))}
            </ul>
          </div>
        </section>
      )}

      <RealTimeSafetyFlowsPanel />
    </div>
  );
};
