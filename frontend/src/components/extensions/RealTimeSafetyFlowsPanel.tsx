import React, { useEffect, useState } from 'react';
import { CheckSquare, PhoneOff, ShieldAlert, Square } from 'lucide-react';

interface SafetyFlowsData {
  pause_before_paying_checklist: { id: string; text: string }[];
  digital_arrest_flow: {
    title: string;
    core_fact: string;
    steps: string[];
    official_helplines: { name: string; contact: string }[];
  };
}

export const RealTimeSafetyFlowsPanel: React.FC = () => {
  const [flows, setFlows] = useState<SafetyFlowsData | null>(null);
  const [checkedIds, setCheckedIds] = useState<Record<string, boolean>>({});
  const [showDigitalArrest, setShowDigitalArrest] = useState(false);

  const [phoneInput, setPhoneInput] = useState('');
  const [callerResult, setCallerResult] = useState<{
    risk_category: string;
    risk_score: number;
    signals: string[];
    limitations: string[];
  } | null>(null);
  const [checkingPhone, setCheckingPhone] = useState(false);

  useEffect(() => {
    fetch('/api/v1/extensions/safety-flows')
      .then((r) => (r.ok ? r.json() : null))
      .then((data) => {
        if (data) setFlows(data);
      })
      .catch(() => {});
  }, []);

  const handleCheckPhone = async (e: React.FormEvent) => {
    e.preventDefault();
    if (phoneInput.trim().length < 4) return;
    setCheckingPhone(true);
    try {
      const res = await fetch('/api/v1/extensions/caller-check', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ phone_number: phoneInput.trim() }),
      });
      if (res.ok) setCallerResult(await res.json());
    } finally {
      setCheckingPhone(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Pause Before Paying Checklist */}
        <section className="bg-white rounded-2xl border border-slate-200 p-5 space-y-3 shadow-xs">
          <h2 className="text-base font-bold text-slate-900">Pause-Before-Paying Safety Checklist</h2>
          <p className="text-xs text-slate-600">Confirm every point below before entering any PIN or scanning a QR code.</p>
          <ul className="space-y-2">
            {(flows?.pause_before_paying_checklist || []).map((item) => {
              const checked = Boolean(checkedIds[item.id]);
              return (
                <li key={item.id}>
                  <button
                    type="button"
                    onClick={() => setCheckedIds((p) => ({ ...p, [item.id]: !p[item.id] }))}
                    className="w-full text-left flex items-start gap-2.5 p-2.5 rounded-xl border border-slate-200 hover:bg-slate-50 text-xs text-slate-800 cursor-pointer"
                  >
                    {checked ? (
                      <CheckSquare className="w-4 h-4 text-emerald-600 shrink-0 mt-0.5" aria-hidden="true" />
                    ) : (
                      <Square className="w-4 h-4 text-slate-400 shrink-0 mt-0.5" aria-hidden="true" />
                    )}
                    <span>{item.text}</span>
                  </button>
                </li>
              );
            })}
          </ul>
        </section>

        {/* Caller Reputation Lookup + Digital Arrest Toggle */}
        <section className="bg-white rounded-2xl border border-slate-200 p-5 space-y-4 shadow-xs">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-base font-bold text-slate-900">Suspicious Call &amp; Number Check</h2>
            <button
              type="button"
              onClick={() => setShowDigitalArrest((v) => !v)}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-red-50 hover:bg-red-100 text-red-800 border border-red-200 text-xs font-bold cursor-pointer"
            >
              <PhoneOff className="w-3.5 h-3.5" aria-hidden="true" />
              <span>{showDigitalArrest ? 'Hide Digital Arrest Guide' : 'Digital Arrest Mode'}</span>
            </button>
          </div>

          <form onSubmit={handleCheckPhone} className="flex gap-2">
            <input
              type="text"
              value={phoneInput}
              onChange={(e) => setPhoneInput(e.target.value)}
              placeholder="+91... or +44... or 140..."
              aria-label="Phone number to check"
              className="flex-1 min-h-[40px] rounded-xl border border-slate-300 px-3 py-2 text-xs font-mono"
            />
            <button
              type="submit"
              disabled={checkingPhone}
              className="px-4 py-2 rounded-xl bg-blue-700 hover:bg-blue-800 text-white text-xs font-semibold cursor-pointer disabled:opacity-60"
            >
              {checkingPhone ? 'Checking…' : 'Check Number'}
            </button>
          </form>

          {callerResult && (
            <div className="rounded-xl bg-slate-50 border border-slate-200 p-3 text-xs space-y-1.5">
              <div className="font-bold text-slate-900">
                {callerResult.risk_category} ({callerResult.risk_score}/100)
              </div>
              <ul className="list-disc pl-4 space-y-1 text-slate-700">
                {callerResult.signals.map((s, i) => (
                  <li key={i}>{s}</li>
                ))}
              </ul>
              <p className="text-[11px] text-slate-500">{callerResult.limitations[0]}</p>
            </div>
          )}

          {showDigitalArrest && flows?.digital_arrest_flow && (
            <div className="rounded-xl bg-[#0B1220] text-slate-100 p-4 space-y-2 text-xs">
              <div className="font-bold text-red-400 flex items-center gap-1.5">
                <ShieldAlert className="w-4 h-4" aria-hidden="true" />
                <span>{flows.digital_arrest_flow.title}</span>
              </div>
              <p className="text-slate-200 font-medium">{flows.digital_arrest_flow.core_fact}</p>
              <ul className="space-y-1 text-slate-300">
                {flows.digital_arrest_flow.steps.map((s) => (
                  <li key={s}>{s}</li>
                ))}
              </ul>
            </div>
          )}
        </section>
      </div>
    </div>
  );
};
