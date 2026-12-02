import React, { useEffect, useState } from 'react';
import { Layers, Search } from 'lucide-react';
import { getAccessToken } from '../../services/apiClient';

export const CampaignAndThreatPanel: React.FC = () => {
  const [campaigns, setCampaigns] = useState<{
    personal_clusters: { indicator_type: string; indicator_value: string; incident_count: number; confidence: number; explanation: string }[];
    validated_campaigns: { id: string; name: string; category: string; report_count: number; status: string; summary: string }[];
    transparency_note: string;
  } | null>(null);

  const [lookupValue, setLookupValue] = useState('');
  const [checkTls, setCheckTls] = useState(false);
  const [lookupResult, setLookupResult] = useState<Record<string, unknown> | null>(null);

  useEffect(() => {
    const token = getAccessToken();
    if (!token) return;
    fetch('/api/v1/extensions/campaigns', {
      credentials: 'include',
      headers: { Authorization: `Bearer ${token}` },
    })
      .then((r) => (r.ok ? r.json() : null))
      .then((data) => {
        if (data) setCampaigns(data);
      })
      .catch(() => {});
  }, []);

  const handleLookup = async (e: React.FormEvent) => {
    e.preventDefault();
    if (lookupValue.trim().length < 3) return;
    const res = await fetch(
      `/api/v1/extensions/threat-intel/lookup?value=${encodeURIComponent(lookupValue.trim())}&check_tls=${checkTls}`
    );
    if (res.ok) setLookupResult(await res.json());
  };

  return (
    <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
      <section className="bg-white rounded-2xl border border-slate-200 p-5 space-y-3 shadow-xs">
        <h2 className="text-base font-bold text-slate-900 flex items-center gap-2">
          <Layers className="w-4 h-4 text-blue-700" aria-hidden="true" />
          <span>Scam Campaign Clusters</span>
        </h2>
        {campaigns ? (
          <div className="space-y-3 text-xs">
            {campaigns.personal_clusters.length > 0 && (
              <div className="space-y-1.5">
                <div className="font-bold text-slate-800">Shared Indicators in Your Incidents</div>
                {campaigns.personal_clusters.map((c) => (
                  <div key={`${c.indicator_type}-${c.indicator_value}`} className="p-2.5 rounded-xl bg-blue-50/70 border border-blue-200">
                    <strong>{c.indicator_value}</strong> ({c.indicator_type}) — {Math.round(c.confidence * 100)}% confidence
                    <div className="text-slate-600">{c.explanation}</div>
                  </div>
                ))}
              </div>
            )}
            <div className="space-y-1.5">
              <div className="font-bold text-slate-800">Analyst-Validated Campaigns</div>
              {campaigns.validated_campaigns.length === 0 ? (
                <p className="text-slate-500">No validated global campaigns published yet.</p>
              ) : (
                campaigns.validated_campaigns.map((vc) => (
                  <div key={vc.id} className="p-2.5 rounded-xl bg-slate-50 border border-slate-200">
                    <strong>{vc.name}</strong> [{vc.status}] · Reports: {vc.report_count}
                    <div className="text-slate-600 mt-0.5">{vc.summary}</div>
                  </div>
                ))
              )}
            </div>
            <p className="text-[11px] text-slate-500">{campaigns.transparency_note}</p>
          </div>
        ) : (
          <p className="text-xs text-slate-500">Loading campaign clusters…</p>
        )}
      </section>

      <section className="bg-white rounded-2xl border border-slate-200 p-5 space-y-3 shadow-xs">
        <h2 className="text-base font-bold text-slate-900 flex items-center gap-2">
          <Search className="w-4 h-4 text-blue-700" aria-hidden="true" />
          <span>Threat Intelligence &amp; Certificate Lookup</span>
        </h2>
        <form onSubmit={handleLookup} className="space-y-2.5">
          <div className="flex gap-2">
            <input
              type="text"
              value={lookupValue}
              onChange={(e) => setLookupValue(e.target.value)}
              placeholder="Domain, UPI handle, or phone indicator..."
              className="flex-1 rounded-xl border border-slate-300 px-3 py-2 text-xs font-mono"
            />
            <button
              type="submit"
              className="px-4 py-2 rounded-xl bg-blue-700 hover:bg-blue-800 text-white text-xs font-semibold cursor-pointer"
            >
              Lookup
            </button>
          </div>
          <label className="inline-flex items-center gap-2 text-xs text-slate-700 cursor-pointer">
            <input
              type="checkbox"
              checked={checkTls}
              onChange={(e) => setCheckTls(e.target.checked)}
              className="accent-blue-700"
            />
            <span>Inspect public HTTPS TLS certificate metadata (safe mode)</span>
          </label>
        </form>

        {lookupResult && (
          <div className="rounded-xl bg-slate-50 border border-slate-200 p-3 text-xs space-y-1">
            <div className="font-bold text-slate-900">
              {String(lookupResult.indicator_value)} — Verified:{' '}
              {lookupResult.verified ? 'Yes' : 'No'} · Score:{' '}
              {String(lookupResult.decayed_reputation_score)}
            </div>
            <p className="text-slate-600">{String(lookupResult.status_note)}</p>
          </div>
        )}
      </section>
    </div>
  );
};
