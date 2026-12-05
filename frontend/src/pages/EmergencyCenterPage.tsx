import React, { useCallback, useEffect, useState } from 'react';
import { CheckSquare, Download, PhoneCall, ShieldAlert, Square, Trash2 } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useLanguage } from '../context/LanguageContext';
import { loadOfflineGuidanceCache, saveOfflineGuidanceCache } from '../utils/offlineAnalyzer';
import { getAccessToken } from '../services/apiClient';
import { EmergencyExtensionsPanel } from '../components/extensions/EmergencyExtensionsPanel';

interface RecoveryTask {
  id: string;
  title: string;
  category: string;
  is_completed: boolean;
}

interface EmergencyCase {
  id: string;
  title: string;
  scenario: string;
  status: string;
  summary: string;
  amount_lost: string | null;
  tasks: RecoveryTask[];
  created_at: string;
}

export const EmergencyCenterPage: React.FC = () => {
  const { isAuthenticated } = useAuth();
  const { t } = useLanguage();
  const [selectedScenario, setSelectedScenario] = useState('money_transferred');
  const [guidance, setGuidance] = useState<{
    steps: { title: string; category: string }[];
    official_india_resources: { name: string; contact: string; url: string }[];
    disclaimer: string;
  } | null>(null);

  const [cases, setCases] = useState<EmergencyCase[]>([]);
  const [caseTitle, setCaseTitle] = useState('');
  const [caseSummary, setCaseSummary] = useState('');
  const [amountLost, setAmountLost] = useState('');
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetch(`/api/v1/emergency/guidance/${selectedScenario}`)
      .then((r) => r.json())
      .then((data) => {
        setGuidance(data);
        saveOfflineGuidanceCache(data);
      })
      .catch(() => {
        const cached = loadOfflineGuidanceCache();
        if (cached?.data && typeof cached.data === 'object') {
          setGuidance(cached.data as typeof guidance);
        }
      });
  }, [selectedScenario]);

  const loadCases = useCallback(async () => {
    if (!isAuthenticated) return;
    const token = getAccessToken();
    if (!token) return;
    const res = await fetch('/api/v1/emergency/cases', {
      credentials: 'include',
      headers: { Authorization: `Bearer ${token}` },
    });
    if (res.ok) {
      setCases(await res.json());
    }
  }, [isAuthenticated]);

  useEffect(() => {
    loadCases();
  }, [loadCases]);

  const handleCreateCase = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    const token = getAccessToken();
    if (!token) return;
    const res = await fetch('/api/v1/emergency/cases', {
      method: 'POST',
      credentials: 'include',
      headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${token}` },
      body: JSON.stringify({
        title: caseTitle,
        scenario: selectedScenario,
        summary: caseSummary,
        amount_lost: amountLost || undefined,
      }),
    });
    if (!res.ok) {
      const data = await res.json();
      setError(data.detail || 'Could not create recovery case.');
      return;
    }
    setCaseTitle('');
    setCaseSummary('');
    setAmountLost('');
    await loadCases();
  };

  const handleToggleTask = async (caseId: string, taskId: string) => {
    const token = getAccessToken();
    if (!token) return;
    await fetch(`/api/v1/emergency/cases/${caseId}/tasks/${taskId}/toggle`, {
      method: 'POST',
      credentials: 'include',
      headers: { Authorization: `Bearer ${token}` },
    });
    await loadCases();
  };

  const handleDownloadPdf = async (caseId: string) => {
    const token = getAccessToken();
    if (!token) return;
    const res = await fetch(`/api/v1/emergency/cases/${caseId}/report.pdf`, {
      credentials: 'include',
      headers: { Authorization: `Bearer ${token}` },
    });
    if (!res.ok) return;
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `safesphere-case-${caseId}.pdf`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const handleDeleteCase = async (caseId: string) => {
    const token = getAccessToken();
    if (!token) return;
    await fetch(`/api/v1/emergency/cases/${caseId}`, {
      method: 'DELETE',
      credentials: 'include',
      headers: { Authorization: `Bearer ${token}` },
    });
    await loadCases();
  };

  return (
    <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-6">
      <div className="rounded-2xl bg-[#0B1220] text-white p-6 flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 id="main-content" tabIndex={-1} className="text-2xl sm:text-3xl font-extrabold flex items-center gap-2.5">
            <PhoneCall className="w-7 h-7 text-red-400" aria-hidden="true" />
            <span>{t.emergency.title}</span>
          </h1>
          <p className="text-sm text-slate-300 mt-1">{t.emergency.subtitle}</p>
        </div>
        <div className="rounded-xl bg-red-950/80 border border-red-700 px-4 py-2.5 text-xs">
          <div className="font-bold text-red-200">{t.emergency.helplineTitle}</div>
          <div className="text-lg font-extrabold text-white">{t.emergency.helplineAction}</div>
        </div>
      </div>

      {/* Scenario Guidance */}
      <div className="bg-white rounded-2xl border border-slate-200 p-5 sm:p-6 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <label htmlFor="em-scenario" className="text-sm font-bold text-slate-900">
            {t.emergency.selectScenario}
          </label>
          <select
            id="em-scenario"
            value={selectedScenario}
            onChange={(e) => setSelectedScenario(e.target.value)}
            className="min-h-[42px] rounded-xl border border-slate-300 px-3 py-2 text-sm bg-white"
          >
            {t.emergency.scenarios.map((s) => (
              <option key={s.value} value={s.value}>
                {s.label}
              </option>
            ))}
          </select>
        </div>

        {guidance && (
          <>
            <ol className="list-decimal pl-5 space-y-2 text-sm text-slate-800">
              {guidance.steps.map((s, idx) => (
                <li key={idx}>
                  <span className="font-semibold">{s.title}</span>{' '}
                  <span className="text-xs uppercase text-slate-500">({s.category})</span>
                </li>
              ))}
            </ol>
            <div className="rounded-xl bg-slate-900 text-slate-200 p-3.5 text-xs flex items-start gap-2">
              <ShieldAlert className="w-4 h-4 text-amber-400 shrink-0 mt-0.5" aria-hidden="true" />
              <span>{guidance.disclaimer}</span>
            </div>
          </>
        )}
      </div>

      {/* Authenticated Recovery Case Tracker + PDF Export */}
      {isAuthenticated && (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 items-start">
          <form onSubmit={handleCreateCase} className="bg-white rounded-2xl border border-slate-200 p-5 space-y-3">
            <h2 className="text-base font-bold text-slate-900">Open Recovery Case</h2>
            <input
              type="text"
              required
              value={caseTitle}
              onChange={(e) => setCaseTitle(e.target.value)}
              placeholder="Case title (e.g., UPI Refund Loss)"
              className="w-full min-h-[42px] rounded-xl border border-slate-300 px-3 py-2 text-sm"
            />
            <input
              type="text"
              value={amountLost}
              onChange={(e) => setAmountLost(e.target.value)}
              placeholder="Amount involved (Optional)"
              className="w-full min-h-[42px] rounded-xl border border-slate-300 px-3 py-2 text-sm"
            />
            <textarea
              rows={3}
              required
              value={caseSummary}
              onChange={(e) => setCaseSummary(e.target.value)}
              placeholder="Brief incident summary & UTR/account details..."
              className="w-full rounded-xl border border-slate-300 p-2.5 text-sm"
            />
            {error && <p className="text-xs font-semibold text-red-700">{error}</p>}
            <button
              type="submit"
              className="w-full py-2.5 rounded-xl bg-teal-600 hover:bg-teal-700 text-white text-sm font-semibold cursor-pointer"
            >
              Create Recovery Case
            </button>
          </form>

          <div className="lg:col-span-2 space-y-4">
            {cases.length === 0 ? (
              <div className="bg-white rounded-2xl border border-slate-200 p-8 text-center text-sm text-slate-600">
                No active recovery cases yet.
              </div>
            ) : (
              cases.map((c) => (
                <div key={c.id} className="bg-white rounded-2xl border border-slate-200 p-5 space-y-3">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div>
                      <h3 className="text-base font-bold text-slate-900">{c.title}</h3>
                      <p className="text-xs text-slate-500">
                        {c.scenario} • {c.status} {c.amount_lost ? `• ${c.amount_lost}` : ''}
                      </p>
                    </div>
                    <div className="flex items-center gap-2">
                      <button
                        type="button"
                        onClick={() => handleDownloadPdf(c.id)}
                        className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg bg-slate-900 text-white text-xs font-semibold cursor-pointer"
                      >
                        <Download className="w-3.5 h-3.5" aria-hidden="true" />
                        <span>Export PDF</span>
                      </button>
                      <button
                        type="button"
                        onClick={() => handleDeleteCase(c.id)}
                        className="p-1.5 rounded-lg bg-red-50 text-red-700 border border-red-200 cursor-pointer"
                        aria-label={`Delete case ${c.title}`}
                      >
                        <Trash2 className="w-4 h-4" aria-hidden="true" />
                      </button>
                    </div>
                  </div>
                  <p className="text-xs text-slate-700">{c.summary}</p>
                  <ul className="space-y-1.5">
                    {c.tasks.map((t) => (
                      <li key={t.id}>
                        <button
                          type="button"
                          onClick={() => handleToggleTask(c.id, t.id)}
                          className="flex items-center gap-2 text-xs text-left text-slate-800 hover:text-blue-700 cursor-pointer"
                        >
                          {t.is_completed ? (
                            <CheckSquare className="w-4 h-4 text-teal-600 shrink-0" />
                          ) : (
                            <Square className="w-4 h-4 text-slate-400 shrink-0" />
                          )}
                          <span className={t.is_completed ? 'line-through text-slate-400' : ''}>
                            {t.title}
                          </span>
                        </button>
                      </li>
                    ))}
                  </ul>
                </div>
              ))
            )}
          </div>
        </div>
      )}

      <EmergencyExtensionsPanel isAuthenticated={isAuthenticated} />
    </div>
  );
};
