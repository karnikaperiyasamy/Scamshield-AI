import React, { useCallback, useEffect, useState } from 'react';
import { Link, useLocation } from 'react-router-dom';
import {
  AlertTriangle,
  Bell,
  Bot,
  Briefcase,
  CheckCircle2,
  GitFork,
  HeartHandshake,
  History,
  Link2,
  MailWarning,
  PhoneCall,
  QrCode,
  ScanSearch,
  ShieldCheck,
  ShieldQuestion,
} from 'lucide-react';
import { RiskBadge } from '../components/RiskBadge';
import { useAuth } from '../context/AuthContext';
import { useLanguage } from '../context/LanguageContext';
import { authApi, getAccessToken, messageApi, scamJourneyApi } from '../services/apiClient';
import type { ScanHistoryItem } from '../types/api';

interface NotificationItem {
  id: string;
  title: string;
  body: string;
  category: string;
  is_read: boolean;
  created_at: string;
}

const QUICK_TOOLS = [
  { to: '/message-intelligence', title: 'Message Safety', desc: 'SMS, WhatsApp & Email', icon: ScanSearch },
  { to: '/url-checker', title: 'Link Safety', desc: 'Inspect websites safely', icon: Link2 },
  { to: '/analyzers', title: 'QR & UPI Checker', desc: 'Verify payment QRs', icon: QrCode },
  { to: '/analyzers', title: 'Job, Loan & Receipts', desc: 'Detect fake offers', icon: Briefcase },
  { to: '/before-you-act', title: 'Before-You-Act', desc: 'Evaluate risky asks', icon: ShieldQuestion },
  { to: '/assistant', title: 'AI Assistant', desc: 'Ask safety questions', icon: Bot },
  { to: '/protection', title: 'Family Protection', desc: 'Trusted alerts & health', icon: HeartHandshake },
  { to: '/emergency', title: 'Emergency Help', desc: '1930 & PDF evidence', icon: PhoneCall },
];

export const DashboardPage: React.FC = () => {
  const { user } = useAuth();
  const { t } = useLanguage();
  const location = useLocation();
  const registrationNotice = (location.state as { registrationNotice?: string } | null)?.registrationNotice;

  const [recentScans, setRecentScans] = useState<ScanHistoryItem[]>([]);
  const [totalScans, setTotalScans] = useState(0);
  const [incidentCount, setIncidentCount] = useState(0);
  const [emergencyCaseCount, setEmergencyCaseCount] = useState(0);
  const [healthScore, setHealthScore] = useState<number | null>(null);
  const [notifications, setNotifications] = useState<NotificationItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [resendStatus, setResendStatus] = useState<string | null>(null);

  const loadDashboard = useCallback(async () => {
    try {
      const token = getAccessToken();
      const authHeaders: Record<string, string> = token ? { Authorization: `Bearer ${token}` } : {};
      const [histRes, incRes, emRes, notifRes, healthRes] = await Promise.all([
        messageApi.listHistory({ limit: 50, offset: 0 }),
        scamJourneyApi.listIncidents(),
        token
          ? fetch('/api/v1/emergency/cases', { credentials: 'include', headers: authHeaders }).then((r) =>
              r.ok ? r.json() : []
            )
          : Promise.resolve([]),
        token
          ? fetch('/api/v1/notifications', { credentials: 'include', headers: authHeaders }).then((r) =>
              r.ok ? r.json() : []
            )
          : Promise.resolve([]),
        token
          ? fetch('/api/v1/health-center', { credentials: 'include', headers: authHeaders }).then((r) =>
              r.ok ? r.json() : null
            )
          : Promise.resolve(null),
      ]);

      setRecentScans(histRes.items);
      setTotalScans(histRes.total);
      setIncidentCount(incRes.length);
      setEmergencyCaseCount(Array.isArray(emRes) ? emRes.length : 0);
      setNotifications(Array.isArray(notifRes) ? notifRes : []);
      setHealthScore(healthRes && typeof healthRes.score === 'number' ? healthRes.score : null);
    } catch {
      // Fall back cleanly without throwing
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadDashboard();
  }, [loadDashboard]);

  const highRiskCount = recentScans.filter((s) => s.risk_category === 'HIGH RISK').length;
  const unreadNotifs = notifications.filter((n) => !n.is_read).length;

  const handleMarkRead = async (id: string) => {
    const token = getAccessToken();
    if (!token) return;
    const res = await fetch(`/api/v1/notifications/${id}/read`, {
      method: 'POST',
      credentials: 'include',
      headers: { Authorization: `Bearer ${token}` },
    });
    if (res.ok) {
      setNotifications((prev) => prev.map((n) => (n.id === id ? { ...n, is_read: true } : n)));
    }
  };

  const handleResendVerification = async () => {
    try {
      const res = await authApi.resendVerification();
      setResendStatus(res.email_delivery ? `${res.message} (${res.email_delivery.detail})` : res.message);
    } catch (err) {
      setResendStatus(err instanceof Error ? err.message : 'Unable to resend verification email.');
    }
  };

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 id="main-content" tabIndex={-1} className="text-2xl sm:text-3xl font-extrabold text-slate-900">
            {t.dashboard.welcomePrefix} {user?.full_name}
          </h1>
          <p className="text-sm text-slate-600 mt-1">{t.dashboard.subtitle}</p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Link
            to="/message-intelligence"
            className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-blue-700 hover:bg-blue-800 text-white text-sm font-semibold"
          >
            <ScanSearch className="w-4 h-4" aria-hidden="true" />
            <span>{t.dashboard.newScanBtn}</span>
          </Link>
          <Link
            to="/emergency"
            className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-red-50 hover:bg-red-100 text-red-800 border border-red-200 text-sm font-semibold"
          >
            <PhoneCall className="w-4 h-4" aria-hidden="true" />
            <span>{t.dashboard.emergencyBtn}</span>
          </Link>
        </div>
      </div>

      {registrationNotice && (
        <div role="status" className="rounded-xl bg-blue-50 border border-blue-200 p-4 text-sm text-blue-950">
          <strong>Account Created:</strong> {registrationNotice}
        </div>
      )}

      {user && !user.is_email_verified && (
        <div className="rounded-xl bg-amber-50 border border-amber-300 p-4 flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-start gap-2.5 text-sm text-amber-950">
            <MailWarning className="w-5 h-5 text-amber-700 shrink-0 mt-0.5" aria-hidden="true" />
            <div>
              <p className="font-bold">Verify your email to enable all security alerts.</p>
              <p className="text-xs text-amber-900">
                Verification link sent to {user.email}.
              </p>
              {resendStatus && <p className="text-xs font-semibold mt-1">{resendStatus}</p>}
            </div>
          </div>
          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={handleResendVerification}
              className="px-3.5 py-2 rounded-lg bg-amber-700 hover:bg-amber-800 text-white text-xs font-semibold cursor-pointer"
            >
              Resend Verification
            </button>
            <Link
              to="/verify-email"
              className="px-3.5 py-2 rounded-lg bg-white border border-amber-300 text-amber-900 text-xs font-semibold"
            >
              Enter Token
            </Link>
          </div>
        </div>
      )}

      {/* Real Account Metrics */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4">
        <div className="bg-white rounded-2xl border border-slate-200 p-5 shadow-xs">
          <div className="text-xs font-semibold uppercase tracking-wide text-slate-500">
            {t.dashboard.savedScans}
          </div>
          <div className="text-3xl font-extrabold text-slate-900 mt-1">
            {loading ? '—' : totalScans}
          </div>
        </div>
        <div className="bg-white rounded-2xl border border-slate-200 p-5 shadow-xs">
          <div className="text-xs font-semibold uppercase tracking-wide text-red-700 flex items-center gap-1">
            <AlertTriangle className="w-3.5 h-3.5" aria-hidden="true" />
            <span>{t.dashboard.highRisk}</span>
          </div>
          <div className="text-3xl font-extrabold text-red-700 mt-1">
            {loading ? '—' : highRiskCount}
          </div>
        </div>
        <div className="bg-white rounded-2xl border border-slate-200 p-5 shadow-xs">
          <div className="text-xs font-semibold uppercase tracking-wide text-blue-700 flex items-center gap-1">
            <GitFork className="w-3.5 h-3.5" aria-hidden="true" />
            <span>{t.dashboard.incidents}</span>
          </div>
          <div className="text-3xl font-extrabold text-blue-700 mt-1">
            {loading ? '—' : incidentCount}
          </div>
        </div>
        <div className="bg-white rounded-2xl border border-slate-200 p-5 shadow-xs">
          <div className="text-xs font-semibold uppercase tracking-wide text-emerald-700 flex items-center gap-1">
            <ShieldCheck className="w-3.5 h-3.5" aria-hidden="true" />
            <span>{t.dashboard.recoveryCases}</span>
          </div>
          <div className="text-3xl font-extrabold text-emerald-700 mt-1">
            {loading ? '—' : emergencyCaseCount}
          </div>
        </div>
        <div className="bg-white rounded-2xl border border-slate-200 p-5 shadow-xs">
          <div className="text-xs font-semibold uppercase tracking-wide text-slate-600 flex items-center gap-1">
            <CheckCircle2 className="w-3.5 h-3.5 text-blue-700" aria-hidden="true" />
            <span>{t.dashboard.hygiene}</span>
          </div>
          <div className="text-3xl font-extrabold text-slate-900 mt-1">
            {loading || healthScore === null ? '—' : `${healthScore}%`}
          </div>
        </div>
      </div>

      {/* Quick Tools Grid */}
      <section className="bg-white rounded-2xl border border-slate-200 shadow-xs p-5 sm:p-6 space-y-4">
        <h2 className="text-base font-bold text-slate-900">{t.dashboard.quickToolsTitle}</h2>
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
          {QUICK_TOOLS.map((tool) => {
            const Icon = tool.icon;
            return (
              <Link
                key={tool.title}
                to={tool.to}
                className="p-3.5 rounded-xl border border-slate-200 bg-slate-50/70 hover:bg-blue-50/60 hover:border-blue-300 transition-colors flex items-start gap-3"
              >
                <div className="w-8 h-8 rounded-lg bg-blue-100 text-blue-700 flex items-center justify-center shrink-0">
                  <Icon className="w-4 h-4" aria-hidden="true" />
                </div>
                <div className="min-w-0">
                  <div className="text-xs sm:text-sm font-bold text-slate-900 truncate">{tool.title}</div>
                  <div className="text-[11px] text-slate-600 truncate">{tool.desc}</div>
                </div>
              </Link>
            );
          })}
        </div>
      </section>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Recent Scans */}
        <div className="lg:col-span-2 bg-white rounded-2xl border border-slate-200 shadow-xs p-5 sm:p-6">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-lg font-bold text-slate-900 flex items-center gap-2">
              <History className="w-5 h-5 text-blue-700" aria-hidden="true" />
              <span>{t.dashboard.recentScansTitle}</span>
            </h2>
            <Link to="/history" className="text-sm font-semibold text-blue-700 hover:underline">
              {t.dashboard.viewAll}
            </Link>
          </div>

          {loading ? (
            <p className="text-sm text-slate-500 py-6">Loading…</p>
          ) : recentScans.length === 0 ? (
            <div className="text-center py-8 space-y-2 bg-slate-50 rounded-xl border border-dashed border-slate-300">
              <p className="text-sm font-medium text-slate-700">{t.dashboard.noScansTitle}</p>
              <p className="text-xs text-slate-500">{t.dashboard.noScansDesc}</p>
              <Link
                to="/message-intelligence"
                className="inline-block text-sm font-semibold text-blue-700 hover:underline"
              >
                {t.dashboard.firstScanLink}
              </Link>
            </div>
          ) : (
            <ul className="divide-y divide-slate-200">
              {recentScans.slice(0, 5).map((scan) => (
                <li key={scan.id} className="py-3.5 flex flex-wrap items-center justify-between gap-3">
                  <div className="min-w-0 flex-1">
                    <div className="flex flex-wrap items-center gap-2 mb-1">
                      <RiskBadge category={scan.risk_category} />
                      <span className="text-xs font-medium text-slate-500">
                        {scan.message_category} • {scan.detected_language}
                      </span>
                    </div>
                    <p className="text-sm text-slate-800 truncate">{scan.original_message}</p>
                  </div>
                  <Link
                    to={`/history/${scan.id}`}
                    className="px-3 py-1.5 rounded-lg bg-slate-100 hover:bg-slate-200 text-xs font-semibold text-slate-800"
                  >
                    {t.dashboard.viewReport}
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </div>

        {/* Notifications & Security Insights */}
        <div className="bg-white rounded-2xl border border-slate-200 shadow-xs p-5 sm:p-6 space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-base font-bold text-slate-900 flex items-center gap-2">
              <Bell className="w-4 h-4 text-blue-700" aria-hidden="true" />
              <span>{t.dashboard.notificationsTitle}</span>
            </h2>
            {unreadNotifs > 0 && (
              <span className="px-2 py-0.5 rounded-full bg-blue-100 text-blue-800 text-xs font-bold">
                {unreadNotifs} {t.dashboard.unreadSuffix}
              </span>
            )}
          </div>

          {notifications.length === 0 ? (
            <p className="text-xs text-slate-500 py-4 bg-slate-50 rounded-xl p-4 border border-dashed border-slate-300">
              {t.dashboard.noNotifications}
            </p>
          ) : (
            <ul className="space-y-2.5 max-h-72 overflow-y-auto">
              {notifications.slice(0, 6).map((n) => (
                <li
                  key={n.id}
                  className={`p-3 rounded-xl border text-xs ${
                    n.is_read ? 'bg-slate-50 border-slate-200' : 'bg-blue-50/70 border-blue-200'
                  }`}
                >
                  <div className="flex items-start justify-between gap-2">
                    <div className="font-bold text-slate-900">{n.title}</div>
                    {!n.is_read && (
                      <button
                        type="button"
                        onClick={() => handleMarkRead(n.id)}
                        className="text-[11px] font-semibold text-blue-700 hover:underline shrink-0 cursor-pointer"
                      >
                        {t.dashboard.markRead}
                      </button>
                    )}
                  </div>
                  <p className="text-slate-600 mt-1 leading-relaxed">{n.body}</p>
                </li>
              ))}
            </ul>
          )}

          <div className="rounded-xl bg-[#0B1220] text-slate-100 p-4 space-y-1.5 text-xs">
            <div className="font-bold text-blue-300">Personal Safety Guidance</div>
            <p className="text-slate-300 leading-relaxed">
              {highRiskCount > 0
                ? 'You have high-risk detections on file. Consider connecting related clues in Scam Journey and reviewing your Security Checklist.'
                : 'Keep trusted family alerts active in Safety Center and always verify urgent payment links independently.'}
            </p>
          </div>
        </div>
      </div>
    </div>
  );
};
