import React, { useCallback, useEffect, useState } from 'react';
import { Clock, Copy, FileCheck2, Lock, ShieldCheck, Trash2 } from 'lucide-react';
import { getAccessToken } from '../../services/apiClient';

interface VaultItem {
  id: string;
  title: string;
  evidence_type: string;
  content_excerpt: string;
  sha256_hash: string;
  recorded_at: string;
  verified_intact: boolean;
}

export const EmergencyExtensionsPanel: React.FC<{ isAuthenticated: boolean }> = ({
  isAuthenticated,
}) => {
  // Golden Hour & Complaint Draft
  const [incidentTime, setIncidentTime] = useState('');
  const [bankKey, setBankKey] = useState('sbi');
  const [paymentChannel, setPaymentChannel] = useState('UPI');
  const [amountLost, setAmountLost] = useState('');
  const [utrRef, setUtrRef] = useState('');
  const [accusedContact, setAccusedContact] = useState('');
  const [scamSummary, setScamSummary] = useState('');
  const [planResult, setPlanResult] = useState<{
    elapsed_minutes: number;
    window_label: string;
    urgency_guidance: string;
    bank_guidance: { name: string; helpline: string; action: string };
    complaint_draft: string;
    disclaimer: string;
  } | null>(null);
  const [draftCopied, setDraftCopied] = useState(false);

  // Evidence Vault
  const [vaultItems, setVaultItems] = useState<VaultItem[]>([]);
  const [vaultTitle, setVaultTitle] = useState('');
  const [vaultType, setVaultType] = useState('message');
  const [vaultContent, setVaultContent] = useState('');
  const [vaultMsg, setVaultMsg] = useState<string | null>(null);

  const loadVault = useCallback(async () => {
    if (!isAuthenticated) return;
    const token = getAccessToken();
    if (!token) return;
    const res = await fetch('/api/v1/extensions/vault', {
      credentials: 'include',
      headers: { Authorization: `Bearer ${token}` },
    });
    if (res.ok) setVaultItems(await res.json());
  }, [isAuthenticated]);

  useEffect(() => {
    loadVault();
  }, [loadVault]);

  const handleGeneratePlan = async (e: React.FormEvent) => {
    e.preventDefault();
    const res = await fetch('/api/v1/extensions/golden-hour', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        incident_time_iso: incidentTime || undefined,
        bank_key: bankKey,
        payment_channel: paymentChannel,
        amount_lost: amountLost,
        transaction_ref: utrRef,
        accused_contact: accusedContact || undefined,
        scam_summary: scamSummary,
      }),
    });
    if (res.ok) setPlanResult(await res.json());
  };

  const handleCopyDraft = async () => {
    if (!planResult) return;
    try {
      await navigator.clipboard.writeText(planResult.complaint_draft);
      setDraftCopied(true);
      setTimeout(() => setDraftCopied(false), 2000);
    } catch {
      // Ignore clipboard failure
    }
  };

  const handleAddVault = async (e: React.FormEvent) => {
    e.preventDefault();
    setVaultMsg(null);
    const token = getAccessToken();
    if (!token) return;
    const res = await fetch('/api/v1/extensions/vault', {
      method: 'POST',
      credentials: 'include',
      headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${token}` },
      body: JSON.stringify({
        title: vaultTitle,
        evidence_type: vaultType,
        content_excerpt: vaultContent,
      }),
    });
    if (res.ok) {
      setVaultTitle('');
      setVaultContent('');
      setVaultMsg('Evidence sealed in Vault with SHA-256 integrity hash.');
      await loadVault();
    }
  };

  const handleVerifyVault = async (id: string) => {
    const token = getAccessToken();
    if (!token) return;
    const res = await fetch(`/api/v1/extensions/vault/${id}/verify`, {
      method: 'POST',
      credentials: 'include',
      headers: { Authorization: `Bearer ${token}` },
    });
    if (res.ok) {
      const data = await res.json();
      setVaultMsg(`Integrity Check: ${data.integrity_status} (${data.sha256_hash.slice(0, 16)}…)`);
      await loadVault();
    }
  };

  const handleDeleteVault = async (id: string) => {
    const token = getAccessToken();
    if (!token) return;
    await fetch(`/api/v1/extensions/vault/${id}`, {
      method: 'DELETE',
      credentials: 'include',
      headers: { Authorization: `Bearer ${token}` },
    });
    await loadVault();
  };

  return (
    <div className="space-y-6">
      {/* Golden Hour & Complaint Draft Generator */}
      <section className="bg-white rounded-2xl border border-slate-200 p-5 sm:p-6 space-y-4">
        <div className="flex items-center gap-2">
          <Clock className="w-5 h-5 text-blue-700" aria-hidden="true" />
          <h2 className="text-lg font-bold text-slate-900">
            Golden Hour Response Timer &amp; Cybercrime Complaint Draft
          </h2>
        </div>
        <p className="text-xs text-slate-600">
          Calculate reporting urgency, look up verified official bank fraud helplines, and prepare an
          auto-filled draft for cybercrime.gov.in. SafeSphere AI never submits complaints automatically.
        </p>

        <form onSubmit={handleGeneratePlan} className="grid grid-cols-1 sm:grid-cols-3 gap-3">
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Incident Time (Optional)</label>
            <input
              type="datetime-local"
              value={incidentTime}
              onChange={(e) => setIncidentTime(e.target.value)}
              className="w-full rounded-xl border border-slate-300 px-3 py-2 text-xs"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Bank / Provider</label>
            <select
              value={bankKey}
              onChange={(e) => setBankKey(e.target.value)}
              className="w-full rounded-xl border border-slate-300 px-3 py-2 text-xs bg-white"
            >
              <option value="sbi">State Bank of India (SBI)</option>
              <option value="hdfc">HDFC Bank</option>
              <option value="icici">ICICI Bank</option>
              <option value="axis">Axis Bank</option>
              <option value="upi_other">Other Bank / UPI (NPCI)</option>
            </select>
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Payment Channel</label>
            <input
              type="text"
              value={paymentChannel}
              onChange={(e) => setPaymentChannel(e.target.value)}
              className="w-full rounded-xl border border-slate-300 px-3 py-2 text-xs"
            />
          </div>
          <input
            type="text"
            placeholder="Amount lost (e.g. Rs 5,000)"
            value={amountLost}
            onChange={(e) => setAmountLost(e.target.value)}
            className="rounded-xl border border-slate-300 px-3 py-2 text-xs"
          />
          <input
            type="text"
            placeholder="UTR / Transaction Ref"
            value={utrRef}
            onChange={(e) => setUtrRef(e.target.value)}
            className="rounded-xl border border-slate-300 px-3 py-2 text-xs"
          />
          <input
            type="text"
            placeholder="Fraudster phone / UPI / URL"
            value={accusedContact}
            onChange={(e) => setAccusedContact(e.target.value)}
            className="rounded-xl border border-slate-300 px-3 py-2 text-xs"
          />
          <textarea
            rows={2}
            required
            minLength={5}
            placeholder="Describe what happened..."
            value={scamSummary}
            onChange={(e) => setScamSummary(e.target.value)}
            className="sm:col-span-3 rounded-xl border border-slate-300 p-2.5 text-xs"
          />
          <button
            type="submit"
            className="sm:col-span-3 py-2.5 rounded-xl bg-blue-700 hover:bg-blue-800 text-white text-xs font-semibold cursor-pointer"
          >
            Generate Golden Hour Plan &amp; Complaint Draft
          </button>
        </form>

        {planResult && (
          <div className="space-y-3 pt-2 border-t border-slate-200">
            <div className="rounded-xl bg-amber-50 border border-amber-300 p-3 text-xs space-y-1">
              <div className="font-bold text-amber-950">{planResult.window_label}</div>
              <p className="text-slate-800">{planResult.urgency_guidance}</p>
              <p className="text-slate-900 font-semibold">
                {planResult.bank_guidance.name}: {planResult.bank_guidance.helpline}
              </p>
              <p className="text-slate-700">{planResult.bank_guidance.action}</p>
            </div>
            <div className="bg-slate-950 text-slate-100 rounded-xl p-4 space-y-2">
              <div className="flex items-center justify-between">
                <span className="text-xs font-bold text-blue-300">Auto-Filled Complaint Draft</span>
                <button
                  type="button"
                  onClick={handleCopyDraft}
                  className="inline-flex items-center gap-1 px-2.5 py-1 rounded bg-slate-800 text-xs font-semibold text-white cursor-pointer"
                >
                  <Copy className="w-3.5 h-3.5" aria-hidden="true" />
                  <span>{draftCopied ? 'Copied' : 'Copy Draft'}</span>
                </button>
              </div>
              <pre className="text-[11px] whitespace-pre-wrap font-mono text-slate-200 leading-relaxed">
                {planResult.complaint_draft}
              </pre>
            </div>
          </div>
        )}
      </section>

      {/* Tamper-Evident Evidence Vault */}
      {isAuthenticated && (
        <section className="bg-white rounded-2xl border border-slate-200 p-5 sm:p-6 space-y-4">
          <div className="flex items-center gap-2">
            <Lock className="w-5 h-5 text-blue-700" aria-hidden="true" />
            <h2 className="text-lg font-bold text-slate-900">Tamper-Evident Evidence Vault (SHA-256)</h2>
          </div>

          <form onSubmit={handleAddVault} className="grid grid-cols-1 sm:grid-cols-3 gap-2.5">
            <input
              type="text"
              required
              minLength={3}
              placeholder="Evidence title"
              value={vaultTitle}
              onChange={(e) => setVaultTitle(e.target.value)}
              className="sm:col-span-2 rounded-xl border border-slate-300 px-3 py-2 text-xs"
            />
            <select
              value={vaultType}
              onChange={(e) => setVaultType(e.target.value)}
              className="rounded-xl border border-slate-300 px-3 py-2 text-xs bg-white"
            >
              <option value="message">Message / Chat</option>
              <option value="transaction">Transaction / UTR</option>
              <option value="url">URL / Website</option>
              <option value="screenshot">Screenshot Note</option>
            </select>
            <textarea
              rows={2}
              required
              minLength={3}
              placeholder="Exact preserved message, UTR, caller number, or incident note..."
              value={vaultContent}
              onChange={(e) => setVaultContent(e.target.value)}
              className="sm:col-span-3 rounded-xl border border-slate-300 p-2.5 text-xs"
            />
            <button
              type="submit"
              className="sm:col-span-3 py-2 rounded-xl bg-slate-900 hover:bg-slate-800 text-white text-xs font-semibold cursor-pointer"
            >
              Seal in Evidence Vault
            </button>
          </form>

          {vaultMsg && (
            <p role="status" className="text-xs font-semibold text-emerald-800 bg-emerald-50 border border-emerald-200 rounded-xl p-2.5">
              {vaultMsg}
            </p>
          )}

          {vaultItems.length > 0 && (
            <ul className="space-y-2 text-xs">
              {vaultItems.map((v) => (
                <li key={v.id} className="p-3 rounded-xl bg-slate-50 border border-slate-200 flex flex-wrap items-center justify-between gap-2">
                  <div className="min-w-0 flex-1">
                    <div className="font-bold text-slate-900 flex items-center gap-1.5">
                      <ShieldCheck className="w-3.5 h-3.5 text-emerald-600" aria-hidden="true" />
                      <span>{v.title}</span>
                      <span className="text-[10px] px-1.5 py-0.5 rounded bg-slate-200 text-slate-700">{v.evidence_type}</span>
                    </div>
                    <div className="font-mono text-[10px] text-slate-500 truncate">SHA-256: {v.sha256_hash}</div>
                  </div>
                  <div className="flex items-center gap-1.5">
                    <button
                      type="button"
                      onClick={() => handleVerifyVault(v.id)}
                      className="inline-flex items-center gap-1 px-2.5 py-1 rounded bg-blue-700 text-white font-semibold cursor-pointer"
                    >
                      <FileCheck2 className="w-3 h-3" aria-hidden="true" />
                      <span>Verify</span>
                    </button>
                    <button
                      type="button"
                      onClick={() => handleDeleteVault(v.id)}
                      className="p-1 text-red-700 hover:bg-red-50 rounded cursor-pointer"
                      aria-label={`Delete vault item ${v.title}`}
                    >
                      <Trash2 className="w-3.5 h-3.5" aria-hidden="true" />
                    </button>
                  </div>
                </li>
              ))}
            </ul>
          )}
        </section>
      )}
    </div>
  );
};
