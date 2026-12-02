import React, { useState } from 'react';
import {
  Briefcase,
  FileWarning,
  Image as ImageIcon,
  Landmark,
  PhoneCall,
  QrCode,
  ShieldAlert,
} from 'lucide-react';
import { CrossChannelFollowUpPanel } from '../components/CrossChannelFollowUpPanel';
import { RiskBadge } from '../components/RiskBadge';
import { useLanguage } from '../context/LanguageContext';
import { getAccessToken } from '../services/apiClient';
import type { RiskCategory } from '../types/api';

type AnalyzerTab = 'qr' | 'screenshot' | 'job' | 'loan' | 'apk' | 'audio';

function authHeaders(): Record<string, string> {
  const token = getAccessToken();
  return token ? { Authorization: `Bearer ${token}` } : {};
}

export const AnalyzersHubPage: React.FC = () => {
  const { t } = useLanguage();
  const [tab, setTab] = useState<AnalyzerTab>('qr');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<Record<string, unknown> | null>(null);

  // QR states
  const [qrPayload, setQrPayload] = useState('');
  const [qrContext, setQrContext] = useState('');
  const [qrFile, setQrFile] = useState<File | null>(null);

  // Screenshot states
  const [ssFile, setSsFile] = useState<File | null>(null);
  const [ssAmount, setSsAmount] = useState('');
  const [ssUtr, setSsUtr] = useState('');
  const [ssText, setSsText] = useState('');

  // Job states
  const [jobCompany, setJobCompany] = useState('');
  const [jobEmail, setJobEmail] = useState('');
  const [jobOffer, setJobOffer] = useState('');

  // Loan states
  const [loanLender, setLoanLender] = useState('');
  const [loanOffer, setLoanOffer] = useState('');

  // APK states
  const [apkFile, setApkFile] = useState<File | null>(null);

  // Audio / Call states
  const [callTranscript, setCallTranscript] = useState('');

  const switchTab = (next: AnalyzerTab) => {
    setTab(next);
    setError(null);
    setResult(null);
  };

  const runJsonPost = async (url: string, body: unknown) => {
    setLoading(true);
    setError(null);
    try {
      const res = await fetch(`/api/v1${url}`, {
        method: 'POST',
        credentials: 'include',
        headers: { 'Content-Type': 'application/json', ...authHeaders() },
        body: JSON.stringify(body),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || 'Analysis failed.');
      setResult(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Request failed.');
    } finally {
      setLoading(false);
    }
  };

  const runFormPost = async (url: string, formData: FormData) => {
    setLoading(true);
    setError(null);
    try {
      const res = await fetch(`/api/v1${url}`, {
        method: 'POST',
        credentials: 'include',
        headers: authHeaders(),
        body: formData,
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || 'Analysis failed.');
      setResult(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Upload analysis failed.');
    } finally {
      setLoading(false);
    }
  };

  const tabIconMap: Record<AnalyzerTab, React.ReactNode> = {
    qr: <QrCode className="w-4 h-4" />,
    screenshot: <ImageIcon className="w-4 h-4" />,
    job: <Briefcase className="w-4 h-4" />,
    loan: <Landmark className="w-4 h-4" />,
    apk: <FileWarning className="w-4 h-4" />,
    audio: <PhoneCall className="w-4 h-4" />,
  };

  return (
    <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-6">
      <div>
        <h1 id="main-content" tabIndex={-1} className="text-2xl sm:text-3xl font-extrabold text-slate-900">
          {t.analyzers.title}
        </h1>
        <p className="text-sm text-slate-600 mt-1">{t.analyzers.subtitle}</p>
      </div>

      <div className="flex flex-wrap gap-2" role="tablist" aria-label="Safety analyzers">
        {t.analyzers.tabs.map((item) => (
          <button
            key={item.id}
            type="button"
            role="tab"
            aria-selected={tab === item.id}
            onClick={() => switchTab(item.id)}
            className={`inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl text-xs sm:text-sm font-semibold border cursor-pointer ${
              tab === item.id
                ? 'bg-blue-700 text-white border-blue-700'
                : 'bg-white text-slate-700 border-slate-200 hover:bg-slate-100'
            }`}
          >
            {tabIconMap[item.id]}
            <span>{item.label}</span>
          </button>
        ))}
      </div>

      <div className="bg-white rounded-2xl border border-slate-200 shadow-xs p-5 sm:p-6">
        {tab === 'qr' && (
          <div className="space-y-4">
            <h2 className="text-lg font-bold text-slate-900">QR &amp; Payment Request Intelligence</h2>
            <form
              onSubmit={(e) => {
                e.preventDefault();
                if (qrFile) {
                  const fd = new FormData();
                  fd.append('file', qrFile);
                  if (qrContext) fd.append('context_note', qrContext);
                  runFormPost('/qr-intelligence/analyze-image', fd);
                } else {
                  runJsonPost('/qr-intelligence/analyze-payload', {
                    payload: qrPayload,
                    context_note: qrContext || undefined,
                  });
                }
              }}
              className="space-y-3"
            >
              <div>
                <label htmlFor="qr-file" className="block text-xs font-bold text-slate-700 mb-1">
                  Upload QR Image (Optional)
                </label>
                <input
                  id="qr-file"
                  type="file"
                  accept="image/png,image/jpeg,image/webp"
                  onChange={(e) => setQrFile(e.target.files?.[0] || null)}
                  className="text-sm"
                />
              </div>
              <div>
                <label htmlFor="qr-payload" className="block text-xs font-bold text-slate-700 mb-1">
                  Or Paste Decoded QR / UPI URI
                </label>
                <input
                  id="qr-payload"
                  type="text"
                  value={qrPayload}
                  onChange={(e) => setQrPayload(e.target.value)}
                  placeholder="upi://pay?pa=user@okaxis&pn=Name&am=2000"
                  className="w-full min-h-[44px] rounded-xl border border-slate-300 px-3 py-2 font-mono text-sm"
                />
              </div>
              <div>
                <label htmlFor="qr-ctx" className="block text-xs font-bold text-slate-700 mb-1">
                  Context (Optional)
                </label>
                <input
                  id="qr-ctx"
                  type="text"
                  value={qrContext}
                  onChange={(e) => setQrContext(e.target.value)}
                  placeholder="e.g., Buyer asked me to scan this to receive refund"
                  className="w-full min-h-[44px] rounded-xl border border-slate-300 px-3 py-2 text-sm"
                />
              </div>
              <button
                type="submit"
                disabled={loading}
                className="px-5 py-2.5 rounded-xl bg-blue-700 hover:bg-blue-800 text-white text-sm font-semibold cursor-pointer disabled:opacity-60"
              >
                {loading ? 'Analyzing QR…' : 'Analyze QR Content'}
              </button>
            </form>
          </div>
        )}

        {tab === 'screenshot' && (
          <form
            onSubmit={(e) => {
              e.preventDefault();
              if (!ssFile) {
                setError('Select a screenshot PNG/JPEG/WEBP file.');
                return;
              }
              const fd = new FormData();
              fd.append('file', ssFile);
              if (ssAmount) fd.append('claimed_amount', ssAmount);
              if (ssUtr) fd.append('utr_number', ssUtr);
              if (ssText) fd.append('visible_text', ssText);
              runFormPost('/payment-screenshot/analyze', fd);
            }}
            className="space-y-3"
          >
            <h2 className="text-lg font-bold text-slate-900">Fake Payment Screenshot Analyzer</h2>
            <p className="text-xs text-slate-600">
              Checks metadata for photo-editing tools and validates claimed UTR/amount consistency.
              Screenshots never prove money settlement—always check your actual bank app.
            </p>
            <input
              type="file"
              accept="image/png,image/jpeg,image/webp"
              onChange={(e) => setSsFile(e.target.files?.[0] || null)}
              className="text-sm block"
            />
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <input
                type="text"
                value={ssAmount}
                onChange={(e) => setSsAmount(e.target.value)}
                placeholder="Claimed amount (e.g., 5000)"
                className="min-h-[42px] rounded-xl border border-slate-300 px-3 py-2 text-sm"
              />
              <input
                type="text"
                value={ssUtr}
                onChange={(e) => setSsUtr(e.target.value)}
                placeholder="UTR / Reference Number"
                className="min-h-[42px] rounded-xl border border-slate-300 px-3 py-2 text-sm font-mono"
              />
            </div>
            <textarea
              rows={3}
              value={ssText}
              onChange={(e) => setSsText(e.target.value)}
              placeholder="Optional text visible on the screenshot..."
              className="w-full rounded-xl border border-slate-300 p-2.5 text-sm"
            />
            <button
              type="submit"
              disabled={loading}
              className="px-5 py-2.5 rounded-xl bg-blue-700 hover:bg-blue-800 text-white text-sm font-semibold cursor-pointer disabled:opacity-60"
            >
              {loading ? 'Inspecting Screenshot…' : 'Analyze Screenshot'}
            </button>
          </form>
        )}

        {tab === 'job' && (
          <form
            onSubmit={(e) => {
              e.preventDefault();
              runJsonPost('/job-intelligence/analyze', {
                company_name: jobCompany || undefined,
                recruiter_email: jobEmail || undefined,
                offer_text: jobOffer,
              });
            }}
            className="space-y-3"
          >
            <h2 className="text-lg font-bold text-slate-900">Fake Job &amp; Recruitment Checker</h2>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <input
                type="text"
                value={jobCompany}
                onChange={(e) => setJobCompany(e.target.value)}
                placeholder="Company Name (Optional)"
                className="min-h-[42px] rounded-xl border border-slate-300 px-3 py-2 text-sm"
              />
              <input
                type="email"
                value={jobEmail}
                onChange={(e) => setJobEmail(e.target.value)}
                placeholder="Recruiter Email (Optional)"
                className="min-h-[42px] rounded-xl border border-slate-300 px-3 py-2 text-sm"
              />
            </div>
            <textarea
              rows={4}
              value={jobOffer}
              onChange={(e) => setJobOffer(e.target.value)}
              placeholder="Paste the job offer or recruiter message..."
              className="w-full rounded-xl border border-slate-300 p-2.5 text-sm"
            />
            <button
              type="submit"
              disabled={loading}
              className="px-5 py-2.5 rounded-xl bg-blue-700 hover:bg-blue-800 text-white text-sm font-semibold cursor-pointer disabled:opacity-60"
            >
              {loading ? 'Analyzing Offer…' : 'Analyze Job Offer'}
            </button>
          </form>
        )}

        {tab === 'loan' && (
          <form
            onSubmit={(e) => {
              e.preventDefault();
              runJsonPost('/loan-intelligence/analyze', {
                lender_name: loanLender || undefined,
                offer_text: loanOffer,
              });
            }}
            className="space-y-3"
          >
            <h2 className="text-lg font-bold text-slate-900">Loan &amp; Financial Offer Checker</h2>
            <input
              type="text"
              value={loanLender}
              onChange={(e) => setLoanLender(e.target.value)}
              placeholder="Lender / App Name (Optional)"
              className="w-full min-h-[42px] rounded-xl border border-slate-300 px-3 py-2 text-sm"
            />
            <textarea
              rows={4}
              value={loanOffer}
              onChange={(e) => setLoanOffer(e.target.value)}
              placeholder="Paste loan offer text, fee demand, or app link message..."
              className="w-full rounded-xl border border-slate-300 p-2.5 text-sm"
            />
            <button
              type="submit"
              disabled={loading}
              className="px-5 py-2.5 rounded-xl bg-blue-700 hover:bg-blue-800 text-white text-sm font-semibold cursor-pointer disabled:opacity-60"
            >
              {loading ? 'Analyzing Offer…' : 'Analyze Loan Offer'}
            </button>
          </form>
        )}

        {tab === 'apk' && (
          <form
            onSubmit={(e) => {
              e.preventDefault();
              if (!apkFile) {
                setError('Select a .apk file to inspect statically.');
                return;
              }
              const fd = new FormData();
              fd.append('file', apkFile);
              runFormPost('/apk-analyzer/analyze', fd);
            }}
            className="space-y-3"
          >
            <h2 className="text-lg font-bold text-slate-900">Static Android APK Analyzer</h2>
            <p className="text-xs text-slate-600">
              Inspects APK manifest permissions and computes SHA-256 safely without executing the
              package.
            </p>
            <input
              type="file"
              accept=".apk"
              onChange={(e) => setApkFile(e.target.files?.[0] || null)}
              className="text-sm block"
            />
            <button
              type="submit"
              disabled={loading}
              className="px-5 py-2.5 rounded-xl bg-blue-700 hover:bg-blue-800 text-white text-sm font-semibold cursor-pointer disabled:opacity-60"
            >
              {loading ? 'Inspecting APK…' : 'Inspect APK Safely'}
            </button>
          </form>
        )}

        {tab === 'audio' && (
          <form
            onSubmit={(e) => {
              e.preventDefault();
              const fd = new FormData();
              fd.append('transcript', callTranscript);
              runFormPost('/audio-intelligence/analyze', fd);
            }}
            className="space-y-3"
          >
            <h2 className="text-lg font-bold text-slate-900">
              Voice Call &amp; Digital Arrest Scenario Analyzer
            </h2>
            <textarea
              rows={4}
              value={callTranscript}
              onChange={(e) => setCallTranscript(e.target.value)}
              placeholder="Describe what the caller said or paste call transcript..."
              className="w-full rounded-xl border border-slate-300 p-2.5 text-sm"
            />
            <button
              type="submit"
              disabled={loading}
              className="px-5 py-2.5 rounded-xl bg-blue-700 hover:bg-blue-800 text-white text-sm font-semibold cursor-pointer disabled:opacity-60"
            >
              {loading ? 'Analyzing Call…' : 'Analyze Call Script'}
            </button>
          </form>
        )}

        {error && (
          <p role="alert" className="mt-4 rounded-xl bg-red-50 border border-red-300 p-3 text-sm font-semibold text-red-900">
            {error}
          </p>
        )}
      </div>

      {result && (
        <section className="bg-white rounded-2xl border-2 border-slate-200 p-6 space-y-4 shadow-sm">
          <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 pb-3">
            <RiskBadge category={(result.risk_category as RiskCategory) || 'SUSPICIOUS INDICATORS FOUND'} />
            <span className="text-xs font-semibold text-slate-600">
              Risk Score: {String(result.risk_score ?? 0)}/100
            </span>
          </div>
          <p className="text-sm text-slate-800">{String(result.explanation || '')}</p>
          {Array.isArray(result.limitations) && (
            <div className="rounded-xl bg-slate-900 text-slate-200 p-3.5 text-xs flex items-start gap-2">
              <ShieldAlert className="w-4 h-4 text-amber-400 shrink-0 mt-0.5" aria-hidden="true" />
              <ul className="list-disc pl-4 space-y-1">
                {(result.limitations as string[]).map((l, idx) => (
                  <li key={idx}>{l}</li>
                ))}
              </ul>
            </div>
          )}
          <CrossChannelFollowUpPanel
            correlationText={
              String(result.decoded_payload || '') ||
              `${jobEmail} ${jobOffer}` ||
              `${loanOffer}` ||
              `${callTranscript}` ||
              `${ssUtr} ${ssText}` ||
              String(result.package_name || result.file_sha256 || result.explanation || '')
            }
            excludeRecordId={String(result.scan_id || result.analysis_id || '') || null}
            evidenceType={tab === 'qr' ? 'payment' : tab === 'screenshot' ? 'screenshot' : tab === 'apk' ? 'apk' : tab === 'audio' ? 'audio' : 'observation'}
            evidenceLabel={`${tab.toUpperCase()} Analysis (${String(result.risk_category || '')})`}
            suspectedCategory={`${tab.toUpperCase()} Fraud Check`}
          />
        </section>
      )}
    </div>
  );
};
