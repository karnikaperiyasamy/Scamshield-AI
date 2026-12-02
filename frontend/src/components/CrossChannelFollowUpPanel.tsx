import React, { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { GitFork, Link2, PhoneCall, ShieldQuestion } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { getAccessToken } from '../services/apiClient';

interface CrossChannelMatch {
  channel: string;
  record_id: string;
  matched_indicator_type: string;
  matched_indicator_value: string;
  summary: string;
  risk_category: string | null;
  created_at: string;
}

interface CrossChannelFollowUpPanelProps {
  correlationText: string;
  excludeRecordId?: string | null;
  evidenceType: string;
  evidenceLabel: string;
  suspectedCategory: string;
}

export const CrossChannelFollowUpPanel: React.FC<CrossChannelFollowUpPanelProps> = ({
  correlationText,
  excludeRecordId,
  evidenceType,
  evidenceLabel,
  suspectedCategory,
}) => {
  const { isAuthenticated } = useAuth();
  const navigate = useNavigate();

  const [loading, setLoading] = useState(false);
  const [matches, setMatches] = useState<CrossChannelMatch[]>([]);
  const [explanation, setExplanation] = useState<string>('');
  const [escalating, setEscalating] = useState(false);
  const [escalatedMsg, setEscalatedMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!isAuthenticated || !correlationText.trim()) return;
    const token = getAccessToken();
    if (!token) return;

    let active = true;
    setLoading(true);
    setError(null);
    fetch('/api/v1/intelligence/correlate', {
      method: 'POST',
      credentials: 'include',
      headers: {
        'Content-Type': 'application/json',
        Authorization: `Bearer ${token}`,
      },
      body: JSON.stringify({
        text: correlationText.slice(0, 11000),
        exclude_record_id: excludeRecordId || undefined,
      }),
    })
      .then(async (r) => {
        if (!r.ok) throw new Error('Unable to run cross-channel correlation.');
        return r.json();
      })
      .then((data) => {
        if (active) {
          setMatches(data.matches || []);
          setExplanation(data.explanation || '');
        }
      })
      .catch((err) => {
        if (active) setError(err instanceof Error ? err.message : 'Correlation error.');
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, [isAuthenticated, correlationText, excludeRecordId]);

  const handleEscalateToIncident = async () => {
    const token = getAccessToken();
    if (!token) return;
    setEscalating(true);
    setError(null);
    try {
      const res = await fetch('/api/v1/intelligence/attach-to-incident', {
        method: 'POST',
        credentials: 'include',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({
          new_incident_title: `${suspectedCategory}: ${evidenceLabel}`.slice(0, 120),
          suspected_category: suspectedCategory,
          evidence_type: evidenceType,
          label: evidenceLabel.slice(0, 120),
          raw_value: correlationText.slice(0, 9000),
          linked_scan_id: excludeRecordId || undefined,
        }),
      });
      if (!res.ok) throw new Error('Unable to create Scam Journey incident.');
      setEscalatedMsg('Attached to a Scam Journey incident.');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to escalate.');
    } finally {
      setEscalating(false);
    }
  };

  return (
    <section
      aria-label="Cross-Channel Intelligence & Follow-up Actions"
      className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs space-y-4"
    >
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-200 pb-3">
        <h3 className="text-sm font-bold text-slate-900 flex items-center gap-2">
          <Link2 className="w-4 h-4 text-blue-700" aria-hidden="true" />
          <span>Cross-Channel Scam Intelligence &amp; Next Actions</span>
        </h3>
        {isAuthenticated && (
          <span className="text-xs font-semibold text-slate-600">
            {loading ? 'Checking saved scans…' : `${matches.length} cross-channel match(es)`}
          </span>
        )}
      </div>

      {!isAuthenticated ? (
        <p className="text-xs text-slate-600">
          Sign in to automatically check whether URLs, phone numbers, emails, or UPI handles in this
          submission also appeared in your other scans, URL checks, QR scans, or Scam Journey
          incidents.
        </p>
      ) : loading ? (
        <p role="status" className="text-xs text-slate-500">
          Scanning your saved analyses for shared URLs, domains, phones, emails, and UPI handles…
        </p>
      ) : error ? (
        <p role="alert" className="text-xs font-semibold text-red-700">
          {error}
        </p>
      ) : matches.length === 0 ? (
        <p className="text-xs text-slate-600">
          {explanation || 'No matching indicators found in your other saved analyses yet.'}
        </p>
      ) : (
        <div className="space-y-2">
          <p className="text-xs font-semibold text-amber-800 bg-amber-50 border border-amber-200 rounded-lg p-2.5">
            {explanation}
          </p>
          <ul className="space-y-2">
            {matches.slice(0, 6).map((m, i) => (
              <li
                key={`${m.record_id}-${i}`}
                className="text-xs p-2.5 rounded-lg bg-slate-50 border border-slate-200"
              >
                <div className="font-bold text-slate-900">
                  {m.channel} — Matched {m.matched_indicator_type}:{' '}
                  <span className="font-mono text-blue-800">{m.matched_indicator_value}</span>
                </div>
                <div className="text-slate-600 truncate mt-0.5">{m.summary}</div>
              </li>
            ))}
          </ul>
        </div>
      )}

      {escalatedMsg && (
        <div role="status" className="text-xs font-semibold text-emerald-800 bg-emerald-50 border border-emerald-200 rounded-lg p-2.5 flex items-center justify-between">
          <span>{escalatedMsg}</span>
          <Link to="/scam-journey" className="text-blue-700 underline font-bold">
            Open Scam Journey →
          </Link>
        </div>
      )}

      <div className="flex flex-wrap gap-2 pt-1">
        {isAuthenticated && (
          <button
            type="button"
            disabled={escalating}
            onClick={handleEscalateToIncident}
            className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-slate-900 hover:bg-slate-800 text-white text-xs font-semibold cursor-pointer disabled:opacity-60"
          >
            <GitFork className="w-3.5 h-3.5" aria-hidden="true" />
            <span>{escalating ? 'Adding to Incident…' : 'Track in Scam Journey'}</span>
          </button>
        )}
        <button
          type="button"
          onClick={() => navigate('/before-you-act')}
          className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-blue-50 hover:bg-blue-100 text-blue-900 border border-blue-200 text-xs font-semibold cursor-pointer"
        >
          <ShieldQuestion className="w-3.5 h-3.5" aria-hidden="true" />
          <span>Evaluate Before Acting</span>
        </button>
        <button
          type="button"
          onClick={() => navigate('/emergency')}
          className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-red-50 hover:bg-red-100 text-red-900 border border-red-200 text-xs font-semibold cursor-pointer"
        >
          <PhoneCall className="w-3.5 h-3.5" aria-hidden="true" />
          <span>Emergency Response (1930)</span>
        </button>
      </div>
    </section>
  );
};
