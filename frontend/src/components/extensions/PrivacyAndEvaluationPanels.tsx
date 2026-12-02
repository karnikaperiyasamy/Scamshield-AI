import React, { useCallback, useEffect, useState } from 'react';
import { BarChart3, Lock, ShieldCheck } from 'lucide-react';
import { getAccessToken } from '../../services/apiClient';

export const PrivacyPreferencesPanel: React.FC = () => {
  const [redactPii, setRedactPii] = useState(true);
  const [retentionDays, setRetentionDays] = useState(90);
  const [offlineConsent, setOfflineConsent] = useState(true);
  const [guardianConsent, setGuardianConsent] = useState(true);
  const [statusMsg, setStatusMsg] = useState<string | null>(null);

  useEffect(() => {
    const token = getAccessToken();
    if (!token) return;
    fetch('/api/v1/extensions/privacy', {
      credentials: 'include',
      headers: { Authorization: `Bearer ${token}` },
    })
      .then((r) => (r.ok ? r.json() : null))
      .then((data) => {
        if (data) {
          setRedactPii(Boolean(data.redact_pii_before_ai));
          setRetentionDays(Number(data.auto_delete_scans_days || 90));
          setOfflineConsent(Boolean(data.consent_offline_cache));
          setGuardianConsent(Boolean(data.consent_guardian_alerts));
        }
      })
      .catch(() => {});
  }, []);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    const token = getAccessToken();
    if (!token) return;
    const res = await fetch('/api/v1/extensions/privacy', {
      method: 'PUT',
      credentials: 'include',
      headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${token}` },
      body: JSON.stringify({
        redact_pii_before_ai: redactPii,
        auto_delete_scans_days: retentionDays,
        consent_offline_cache: offlineConsent,
        consent_guardian_alerts: guardianConsent,
      }),
    });
    if (res.ok) setStatusMsg('Privacy and data retention preferences saved.');
  };

  const handlePurge = async () => {
    const token = getAccessToken();
    if (!token) return;
    const res = await fetch('/api/v1/extensions/privacy/purge', {
      method: 'POST',
      credentials: 'include',
      headers: { Authorization: `Bearer ${token}` },
    });
    if (res.ok) {
      const data = await res.json();
      setStatusMsg(`Retention cleanup complete: ${data.deleted_scans} expired scan(s) removed.`);
    }
  };

  return (
    <section className="bg-white rounded-2xl border border-slate-200 p-6 shadow-xs space-y-4">
      <h2 className="text-lg font-bold text-slate-900 flex items-center gap-2">
        <Lock className="w-5 h-5 text-blue-700" aria-hidden="true" />
        <span>Privacy, Redaction &amp; Data Retention (DPDP Controls)</span>
      </h2>
      <form onSubmit={handleSave} className="space-y-3 text-xs sm:text-sm">
        <label className="flex items-center gap-2 cursor-pointer">
          <input type="checkbox" checked={redactPii} onChange={(e) => setRedactPii(e.target.checked)} className="w-4 h-4 accent-blue-700" />
          <span>Automatically redact OTPs, card numbers, Aadhaar &amp; PAN before external AI analysis</span>
        </label>
        <label className="flex items-center gap-2 cursor-pointer">
          <input type="checkbox" checked={offlineConsent} onChange={(e) => setOfflineConsent(e.target.checked)} className="w-4 h-4 accent-blue-700" />
          <span>Allow local offline emergency guidance caching</span>
        </label>
        <label className="flex items-center gap-2 cursor-pointer">
          <input type="checkbox" checked={guardianConsent} onChange={(e) => setGuardianConsent(e.target.checked)} className="w-4 h-4 accent-blue-700" />
          <span>Allow consent-based alerts to my accepted trusted contacts</span>
        </label>
        <div className="flex flex-wrap items-center gap-3 pt-1">
          <label htmlFor="dpdp-days" className="text-xs font-semibold text-slate-700">Auto-retention window (days):</label>
          <input
            id="dpdp-days"
            type="number"
            min={1}
            max={3650}
            value={retentionDays}
            onChange={(e) => setRetentionDays(Number(e.target.value))}
            className="w-24 rounded-lg border border-slate-300 px-2.5 py-1.5 text-xs"
          />
        </div>
        {statusMsg && <p role="status" className="text-xs font-semibold text-emerald-700">{statusMsg}</p>}
        <div className="flex flex-wrap gap-2 pt-1">
          <button type="submit" className="px-4 py-2 rounded-xl bg-blue-700 hover:bg-blue-800 text-white text-xs font-semibold cursor-pointer">
            Save Privacy Controls
          </button>
          <button type="button" onClick={handlePurge} className="px-4 py-2 rounded-xl bg-slate-100 hover:bg-slate-200 text-slate-800 text-xs font-semibold cursor-pointer">
            Purge Expired Scans Now
          </button>
        </div>
      </form>
    </section>
  );
};

export const GuardianConfirmationsPanel: React.FC<{
  contacts: { id: string; contact_name: string; status: string }[];
}> = ({ contacts }) => {
  const acceptedContacts = contacts.filter((c) => c.status === 'ACCEPTED');
  const [confirmations, setConfirmations] = useState<
    { id: string; contact_name: string; scenario_title: string; status: string; confirmation_code: string; amount_at_risk?: string }[]
  >([]);
  const [selectedContact, setSelectedContact] = useState('');
  const [scenario, setScenario] = useState('');
  const [amount, setAmount] = useState('');
  const [msg, setMsg] = useState<string | null>(null);

  const load = useCallback(async () => {
    const token = getAccessToken();
    if (!token) return;
    const res = await fetch('/api/v1/extensions/guardian/confirmations', {
      credentials: 'include',
      headers: { Authorization: `Bearer ${token}` },
    });
    if (res.ok) setConfirmations(await res.json());
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  useEffect(() => {
    if (!selectedContact && acceptedContacts.length > 0) {
      setSelectedContact(acceptedContacts[0].id);
    }
  }, [acceptedContacts, selectedContact]);

  const handleRequest = async (e: React.FormEvent) => {
    e.preventDefault();
    const token = getAccessToken();
    if (!token || !selectedContact) return;
    const res = await fetch('/api/v1/extensions/guardian/confirmations', {
      method: 'POST',
      credentials: 'include',
      headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${token}` },
      body: JSON.stringify({
        contact_id: selectedContact,
        scenario_title: scenario,
        risk_level: 'HIGH RISK',
        amount_at_risk: amount || undefined,
      }),
    });
    if (res.ok) {
      const data = await res.json();
      setScenario('');
      setAmount('');
      setMsg(`Guardian double-check sent (${data.email_delivery_detail}).`);
      await load();
    }
  };

  const handleRespond = async (id: string, decision: 'CONFIRMED_SAFE' | 'BLOCKED_SCAM') => {
    const token = getAccessToken();
    if (!token) return;
    await fetch(`/api/v1/extensions/guardian/confirmations/${id}/respond`, {
      method: 'POST',
      credentials: 'include',
      headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${token}` },
      body: JSON.stringify({ decision }),
    });
    await load();
  };

  if (acceptedContacts.length === 0) return null;

  return (
    <div className="pt-4 border-t border-slate-200 space-y-3">
      <h3 className="text-xs font-bold uppercase tracking-wide text-slate-800 flex items-center gap-1.5">
        <ShieldCheck className="w-4 h-4 text-blue-700" aria-hidden="true" />
        <span>Request High-Risk Guardian Double-Check</span>
      </h3>
      <form onSubmit={handleRequest} className="grid grid-cols-1 sm:grid-cols-3 gap-2">
        <select
          value={selectedContact}
          onChange={(e) => setSelectedContact(e.target.value)}
          className="rounded-xl border border-slate-300 px-2.5 py-1.5 text-xs bg-white"
        >
          {acceptedContacts.map((c) => (
            <option key={c.id} value={c.id}>{c.contact_name}</option>
          ))}
        </select>
        <input
          type="text"
          required
          minLength={3}
          placeholder="Action to double-check (e.g. Rs 10k refund)"
          value={scenario}
          onChange={(e) => setScenario(e.target.value)}
          className="sm:col-span-2 rounded-xl border border-slate-300 px-2.5 py-1.5 text-xs"
        />
        <button type="submit" className="sm:col-span-3 py-1.5 rounded-xl bg-slate-900 text-white text-xs font-semibold cursor-pointer">
          Send Guardian Confirmation Code
        </button>
      </form>
      {msg && <p role="status" className="text-xs font-semibold text-emerald-700">{msg}</p>}
      {confirmations.slice(0, 4).map((conf) => (
        <div key={conf.id} className="p-2.5 rounded-xl bg-slate-50 border border-slate-200 text-xs flex flex-wrap justify-between items-center gap-2">
          <div>
            <strong>{conf.scenario_title}</strong> → {conf.contact_name} (Code: <span className="font-mono">{conf.confirmation_code}</span>) [{conf.status}]
          </div>
          {conf.status === 'PENDING' && (
            <div className="flex gap-1.5">
              <button type="button" onClick={() => handleRespond(conf.id, 'CONFIRMED_SAFE')} className="px-2 py-0.5 rounded bg-emerald-700 text-white font-semibold cursor-pointer">Verified Safe</button>
              <button type="button" onClick={() => handleRespond(conf.id, 'BLOCKED_SCAM')} className="px-2 py-0.5 rounded bg-red-700 text-white font-semibold cursor-pointer">Block Scam</button>
            </div>
          )}
        </div>
      ))}
    </div>
  );
};

export const AdminEvaluationPanel: React.FC = () => {
  const [evalData, setEvalData] = useState<{
    total_evaluations: number;
    false_positives_reported: number;
    false_negatives_reported: number;
    ai_provider_failures: number;
    total_pii_secrets_redacted: number;
    average_confidence: number | null;
    honesty_note: string;
  } | null>(null);

  useEffect(() => {
    const token = getAccessToken();
    if (!token) return;
    fetch('/api/v1/extensions/admin/evaluation', {
      credentials: 'include',
      headers: { Authorization: `Bearer ${token}` },
    })
      .then((r) => (r.ok ? r.json() : null))
      .then((d) => {
        if (d) setEvalData(d);
      })
      .catch(() => {});
  }, []);

  if (!evalData) return null;

  return (
    <div className="pt-4 border-t border-slate-800 space-y-2">
      <h3 className="text-sm font-bold text-blue-300 flex items-center gap-1.5">
        <BarChart3 className="w-4 h-4" aria-hidden="true" />
        <span>Internal Detection Quality &amp; Calibration Metrics</span>
      </h3>
      <div className="grid grid-cols-2 sm:grid-cols-5 gap-2 text-xs">
        <div className="p-2.5 rounded-lg bg-slate-900 border border-slate-800">
          <div className="text-slate-400">Evaluations</div>
          <div className="text-base font-bold">{evalData.total_evaluations}</div>
        </div>
        <div className="p-2.5 rounded-lg bg-slate-900 border border-slate-800">
          <div className="text-slate-400">False Positives</div>
          <div className="text-base font-bold text-amber-300">{evalData.false_positives_reported}</div>
        </div>
        <div className="p-2.5 rounded-lg bg-slate-900 border border-slate-800">
          <div className="text-slate-400">False Negatives</div>
          <div className="text-base font-bold text-red-300">{evalData.false_negatives_reported}</div>
        </div>
        <div className="p-2.5 rounded-lg bg-slate-900 border border-slate-800">
          <div className="text-slate-400">PII Redacted</div>
          <div className="text-base font-bold text-emerald-300">{evalData.total_pii_secrets_redacted}</div>
        </div>
        <div className="p-2.5 rounded-lg bg-slate-900 border border-slate-800">
          <div className="text-slate-400">Avg Confidence</div>
          <div className="text-base font-bold">
            {evalData.average_confidence !== null ? `${Math.round(evalData.average_confidence * 100)}%` : '—'}
          </div>
        </div>
      </div>
      <p className="text-[11px] text-slate-400">{evalData.honesty_note}</p>
    </div>
  );
};
