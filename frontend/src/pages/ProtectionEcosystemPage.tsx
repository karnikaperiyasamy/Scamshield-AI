import React, { useCallback, useEffect, useState } from 'react';
import { BookOpen, CheckCircle2, HeartHandshake, MailCheck, Shield, Trash2, Users } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useLanguage } from '../context/LanguageContext';
import { getAccessToken } from '../services/apiClient';
import {
  AdminEvaluationPanel,
  GuardianConfirmationsPanel,
} from '../components/extensions/PrivacyAndEvaluationPanels';

interface EducationModule {
  slug: string;
  title: string;
  summary: string;
  completed: boolean;
  last_score: number | null;
  questions: { prompt: string; options: string[]; correct_index: number }[];
}

interface PendingReport {
  id: string;
  scam_category: string;
  region: string;
  pattern_summary: string;
  status: string;
}

export const ProtectionEcosystemPage: React.FC = () => {
  const { isAuthenticated, user } = useAuth();
  const { lang, t } = useLanguage();

  const [modules, setModules] = useState<EducationModule[]>([]);
  const [activeQuizSlug, setActiveQuizSlug] = useState<string | null>(null);
  const [quizAnswers, setQuizAnswers] = useState<Record<number, number>>({});
  const [quizError, setQuizError] = useState<string | null>(null);
  const [quizResultBanner, setQuizResultBanner] = useState<string | null>(null);

  const [trends, setTrends] = useState<
    { id: string; scam_category: string; region: string; pattern_summary: string; confidence: number }[]
  >([]);
  const [health, setHealth] = useState<{
    score: number;
    explanation: string;
    items: { key: string; label: string; completed: boolean }[];
  } | null>(null);
  const [contacts, setContacts] = useState<
    { id: string; contact_name: string; contact_email: string; relationship_label: string; status: string }[]
  >([]);
  const [adminOverview, setAdminOverview] = useState<Record<string, unknown> | null>(null);
  const [adminReports, setAdminReports] = useState<PendingReport[]>([]);

  // Family Guardian Form State & Explicit Feedback
  const [contactName, setContactName] = useState('');
  const [contactEmail, setContactEmail] = useState('');
  const [contactRel, setContactRel] = useState('Family');
  const [inviting, setInviting] = useState(false);
  const [inviteStatus, setInviteStatus] = useState<string | null>(null);
  const [inviteError, setInviteError] = useState<string | null>(null);

  const [reportCategory, setReportCategory] = useState('UPI / QR Fraud');
  const [reportRegion, setReportRegion] = useState('India-General');
  const [reportSummary, setReportSummary] = useState('');
  const [statusMsg, setStatusMsg] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const loadData = useCallback(async () => {
    const token = getAccessToken();
    const headers: Record<string, string> = token ? { Authorization: `Bearer ${token}` } : {};

    const [modRes, trendRes] = await Promise.all([
      fetch(`/api/v1/learn/modules?lang=${lang}`, { credentials: 'include', headers }),
      fetch('/api/v1/community/trends', { credentials: 'include' }),
    ]);
    if (modRes.ok) setModules((await modRes.json()).modules || []);
    if (trendRes.ok) setTrends(await trendRes.json());

    if (isAuthenticated && token) {
      const [hRes, cRes] = await Promise.all([
        fetch(`/api/v1/health-center?lang=${lang}`, { credentials: 'include', headers }),
        fetch('/api/v1/family/contacts', { credentials: 'include', headers }),
      ]);
      if (hRes.ok) setHealth(await hRes.json());
      if (cRes.ok) setContacts(await cRes.json());

      if (user?.role === 'ADMIN') {
        const [aRes, rRes] = await Promise.all([
          fetch('/api/v1/admin/overview', { credentials: 'include', headers }),
          fetch('/api/v1/admin/reports', { credentials: 'include', headers }),
        ]);
        if (aRes.ok) setAdminOverview(await aRes.json());
        if (rRes.ok) setAdminReports(await rRes.json());
      }
    }
  }, [isAuthenticated, lang, user?.role]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const handleSubmitQuiz = async (mod: EducationModule) => {
    setQuizError(null);
    setQuizResultBanner(null);

    const allAnswered = mod.questions.every((_, idx) => quizAnswers[idx] !== undefined);
    if (!allAnswered) {
      setQuizError(t.safetyCenter.selectAllError);
      return;
    }

    if (!isAuthenticated) {
      const localCorrect = mod.questions.reduce(
        (acc, q, idx) => acc + (quizAnswers[idx] === q.correct_index ? 1 : 0),
        0
      );
      const localScore = Math.round((localCorrect / mod.questions.length) * 100);
      setQuizResultBanner(
        `Quiz checked for ${mod.title}: ${localScore}% (${localCorrect}/${mod.questions.length}). Sign in to save quiz progress.`
      );
      setActiveQuizSlug(null);
      setQuizAnswers({});
      return;
    }

    const token = getAccessToken();
    if (!token) return;
    const answers = mod.questions.map((_, idx) => quizAnswers[idx]);
    const res = await fetch('/api/v1/learn/quiz', {
      method: 'POST',
      credentials: 'include',
      headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${token}` },
      body: JSON.stringify({ module_slug: mod.slug, answers }),
    });
    if (res.ok) {
      const data = await res.json();
      setQuizResultBanner(`Quiz completed for ${mod.title}: ${data.score}% (${data.correct}/${data.total}).`);
      setActiveQuizSlug(null);
      setQuizAnswers({});
      await loadData();
    } else {
      const err = await res.json().catch(() => ({}));
      setQuizError(err.detail || 'Could not save quiz answers.');
    }
  };

  const handleToggleChecklist = async (key: string) => {
    const token = getAccessToken();
    if (!token) return;
    const res = await fetch(`/api/v1/health-center/checklist/${key}/toggle?lang=${lang}`, {
      method: 'POST',
      credentials: 'include',
      headers: { Authorization: `Bearer ${token}` },
    });
    if (res.ok) setHealth(await res.json());
  };

  const handleInviteContact = async (e: React.FormEvent) => {
    e.preventDefault();
    setInviteStatus(null);
    setInviteError(null);
    const token = getAccessToken();
    if (!token) {
      setInviteError('Please sign in again to send trusted contact invitations.');
      return;
    }
    setInviting(true);
    try {
      const res = await fetch('/api/v1/family/contacts', {
        method: 'POST',
        credentials: 'include',
        headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${token}` },
        body: JSON.stringify({
          contact_name: contactName.trim(),
          contact_email: contactEmail.trim(),
          relationship_label: contactRel.trim(),
        }),
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) {
        setInviteError(
          typeof data.detail === 'string'
            ? data.detail
            : 'Failed to invite trusted contact. Check the name and email format.'
        );
        return;
      }

      const deliveryMsg = data.email_delivery?.detail
        ? ` (${data.email_delivery.detail})`
        : '';
      setInviteStatus(
        `Invitation created for ${data.contact_name} (${data.contact_email})${deliveryMsg}`
      );
      setContactName('');
      setContactEmail('');
      await loadData();
    } catch {
      setInviteError('Network error while sending invitation. Please retry.');
    } finally {
      setInviting(false);
    }
  };

  const handleContactConsent = async (contactId: string, decision: 'ACCEPTED' | 'REVOKED') => {
    const token = getAccessToken();
    if (!token) return;
    setInviteStatus(null);
    setInviteError(null);
    const res = await fetch(`/api/v1/family/contacts/${contactId}/consent?decision=${decision}`, {
      method: 'POST',
      credentials: 'include',
      headers: { Authorization: `Bearer ${token}` },
    });
    if (res.ok) {
      setInviteStatus(`Trusted contact consent marked ${decision}.`);
      await loadData();
    }
  };

  const handleDeleteContact = async (contactId: string) => {
    const token = getAccessToken();
    if (!token) return;
    const res = await fetch(`/api/v1/family/contacts/${contactId}`, {
      method: 'DELETE',
      credentials: 'include',
      headers: { Authorization: `Bearer ${token}` },
    });
    if (res.ok) {
      setInviteStatus('Trusted contact removed.');
      await loadData();
    }
  };

  const handleCommunitySubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrorMsg(null);
    const token = getAccessToken();
    if (!token) return;
    const res = await fetch('/api/v1/community/reports', {
      method: 'POST',
      credentials: 'include',
      headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${token}` },
      body: JSON.stringify({
        scam_category: reportCategory,
        region: reportRegion,
        pattern_summary: reportSummary,
      }),
    });
    if (res.ok) {
      setReportSummary('');
      setStatusMsg('Report submitted for analyst review before publication.');
      await loadData();
    } else {
      const data = await res.json().catch(() => ({}));
      setErrorMsg(data.detail || 'Could not submit community report.');
    }
  };

  const handleModerate = async (reportId: string, decision: 'VALIDATED' | 'REJECTED') => {
    const token = getAccessToken();
    if (!token) return;
    const res = await fetch(`/api/v1/admin/reports/${reportId}/moderate`, {
      method: 'POST',
      credentials: 'include',
      headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${token}` },
      body: JSON.stringify({ status: decision, confidence: 0.85 }),
    });
    if (res.ok) {
      setStatusMsg(`Report marked ${decision}.`);
      await loadData();
    }
  };

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-8">
      <div>
        <h1 id="main-content" tabIndex={-1} className="text-2xl sm:text-3xl font-extrabold text-slate-900">
          {t.safetyCenter.title}
        </h1>
        <p className="text-sm text-slate-600 mt-1">{t.safetyCenter.subtitle}</p>
      </div>

      {statusMsg && (
        <p role="status" className="rounded-xl bg-emerald-50 border border-emerald-300 p-3 text-sm font-semibold text-emerald-900">
          {statusMsg}
        </p>
      )}
      {errorMsg && (
        <p role="alert" className="rounded-xl bg-red-50 border border-red-300 p-3 text-sm font-semibold text-red-900">
          {errorMsg}
        </p>
      )}

      {/* Interactive Scam Awareness Quizzes */}
      <section className="bg-white rounded-2xl border border-slate-200 p-6 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="text-lg font-bold text-slate-900 flex items-center gap-2">
            <BookOpen className="w-5 h-5 text-blue-700" aria-hidden="true" />
            <span>{t.safetyCenter.lessonsTitle}</span>
          </h2>
          <span className="text-xs font-semibold text-slate-500">
            {modules.length} Topics
          </span>
        </div>

        {quizResultBanner && (
          <div role="status" className="rounded-xl bg-emerald-50 border border-emerald-300 p-3 text-xs sm:text-sm font-semibold text-emerald-900">
            {quizResultBanner}
          </div>
        )}

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {modules.map((m) => (
            <div key={m.slug} className="rounded-xl border border-slate-200 bg-slate-50 p-4 space-y-3 flex flex-col justify-between">
              <div className="space-y-2">
                <div className="flex items-center justify-between gap-2">
                  <h3 className="text-sm font-bold text-slate-900">{m.title}</h3>
                  {m.completed && <CheckCircle2 className="w-4 h-4 text-emerald-600 shrink-0" aria-hidden="true" />}
                </div>
                <p className="text-xs text-slate-600 leading-relaxed">{m.summary}</p>
                {m.last_score !== null && (
                  <p className="text-xs font-bold text-emerald-800">
                    {t.safetyCenter.bestScore}: {m.last_score}%
                  </p>
                )}
              </div>

              <div>
                <button
                  type="button"
                  onClick={() => {
                    const nextSlug = activeQuizSlug === m.slug ? null : m.slug;
                    setActiveQuizSlug(nextSlug);
                    setQuizAnswers({});
                    setQuizError(null);
                  }}
                  className="px-3.5 py-1.5 rounded-lg bg-blue-700 hover:bg-blue-800 text-white text-xs font-semibold cursor-pointer"
                >
                  {activeQuizSlug === m.slug ? t.safetyCenter.closeQuizBtn : t.safetyCenter.takeQuizBtn}
                </button>

                {activeQuizSlug === m.slug && (
                  <div className="mt-3 pt-3 border-t border-slate-200 space-y-3">
                    {m.questions.map((q, qIdx) => (
                      <fieldset key={qIdx} className="space-y-1.5">
                        <legend className="text-xs font-bold text-slate-900 mb-1">
                          {qIdx + 1}. {q.prompt}
                        </legend>
                        {q.options.map((opt, oIdx) => (
                          <label
                            key={oIdx}
                            className="flex items-start gap-2 text-xs text-slate-700 cursor-pointer py-0.5"
                          >
                            <input
                              type="radio"
                              name={`${m.slug}-q-${qIdx}`}
                              checked={quizAnswers[qIdx] === oIdx}
                              onChange={() => {
                                setQuizAnswers((prev) => ({ ...prev, [qIdx]: oIdx }));
                                setQuizError(null);
                              }}
                              className="mt-0.5 accent-blue-700"
                            />
                            <span>{opt}</span>
                          </label>
                        ))}
                      </fieldset>
                    ))}

                    {quizError && (
                      <p role="alert" className="text-xs font-semibold text-red-700">
                        {quizError}
                      </p>
                    )}

                    <button
                      type="button"
                      onClick={() => handleSubmitQuiz(m)}
                      className="w-full py-2 rounded-lg bg-slate-900 hover:bg-slate-800 text-white text-xs font-semibold cursor-pointer"
                    >
                      {t.safetyCenter.submitQuizBtn}
                    </button>
                  </div>
                )}
              </div>
            </div>
          ))}
        </div>
      </section>

      {isAuthenticated && health && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <section className="bg-white rounded-2xl border border-slate-200 p-6 space-y-4">
            <div className="flex items-center justify-between">
              <h2 className="text-lg font-bold text-slate-900 flex items-center gap-2">
                <Shield className="w-5 h-5 text-blue-700" aria-hidden="true" />
                <span>{t.safetyCenter.healthTitle}</span>
              </h2>
              <span className="text-lg font-extrabold text-emerald-700">{health.score}%</span>
            </div>
            <p className="text-xs text-slate-600">{health.explanation}</p>
            <ul className="space-y-2">
              {health.items.map((item) => (
                <li key={item.key}>
                  <button
                    type="button"
                    onClick={() => handleToggleChecklist(item.key)}
                    className="w-full text-left flex items-center gap-2.5 p-2.5 rounded-xl border border-slate-200 hover:bg-slate-50 text-xs sm:text-sm cursor-pointer"
                  >
                    <input
                      type="checkbox"
                      readOnly
                      checked={item.completed}
                      className="w-4 h-4 accent-blue-700"
                    />
                    <span>{item.label}</span>
                  </button>
                </li>
              ))}
            </ul>
          </section>

          <section className="bg-white rounded-2xl border border-slate-200 p-6 space-y-4">
            <h2 className="text-lg font-bold text-slate-900 flex items-center gap-2">
              <HeartHandshake className="w-5 h-5 text-blue-700" aria-hidden="true" />
              <span>{t.safetyCenter.familyTitle}</span>
            </h2>
            <p className="text-xs text-slate-600">{t.safetyCenter.familySubtitle}</p>

            <form onSubmit={handleInviteContact} className="grid grid-cols-1 sm:grid-cols-3 gap-2">
              <input
                type="text"
                required
                minLength={2}
                value={contactName}
                onChange={(e) => setContactName(e.target.value)}
                placeholder={t.safetyCenter.namePlaceholder}
                className="rounded-xl border border-slate-300 px-3 py-2 text-xs"
              />
              <input
                type="email"
                required
                value={contactEmail}
                onChange={(e) => setContactEmail(e.target.value)}
                placeholder={t.safetyCenter.emailPlaceholder}
                className="rounded-xl border border-slate-300 px-3 py-2 text-xs"
              />
              <input
                type="text"
                required
                minLength={2}
                value={contactRel}
                onChange={(e) => setContactRel(e.target.value)}
                placeholder={t.safetyCenter.relPlaceholder}
                className="rounded-xl border border-slate-300 px-3 py-2 text-xs"
              />
              <button
                type="submit"
                disabled={inviting}
                className="sm:col-span-3 py-2.5 rounded-xl bg-blue-700 hover:bg-blue-800 text-white text-xs font-semibold cursor-pointer disabled:opacity-60"
              >
                {inviting ? t.safetyCenter.invitingBtn : t.safetyCenter.inviteBtn}
              </button>
            </form>

            {inviteStatus && (
              <div
                role="status"
                className="rounded-xl bg-emerald-50 border border-emerald-300 p-3 text-xs font-semibold text-emerald-950 flex items-start gap-2"
              >
                <MailCheck className="w-4 h-4 text-emerald-700 shrink-0 mt-0.5" aria-hidden="true" />
                <span>{inviteStatus}</span>
              </div>
            )}

            <GuardianConfirmationsPanel contacts={contacts} />

            {inviteError && (
              <div
                role="alert"
                className="rounded-xl bg-red-50 border border-red-300 p-3 text-xs font-semibold text-red-900"
              >
                {inviteError}
              </div>
            )}

            {contacts.length === 0 ? (
              <p className="text-xs text-slate-500 italic">No trusted contacts added yet.</p>
            ) : (
              <ul className="space-y-2 text-xs">
                {contacts.map((c) => (
                  <li
                    key={c.id}
                    className="p-3 rounded-xl bg-slate-50 border border-slate-200 flex flex-wrap items-center justify-between gap-2"
                  >
                    <div>
                      <strong className="text-slate-900">{c.contact_name}</strong> ({c.relationship_label})
                      <div className="text-slate-500">{c.contact_email}</div>
                    </div>
                    <div className="flex flex-wrap items-center gap-1.5">
                      <span
                        className={`px-2 py-0.5 rounded font-bold ${
                          c.status === 'ACCEPTED'
                            ? 'bg-emerald-100 text-emerald-800'
                            : c.status === 'REVOKED'
                            ? 'bg-red-100 text-red-800'
                            : 'bg-amber-100 text-amber-800'
                        }`}
                      >
                        {c.status}
                      </span>
                      {c.status !== 'ACCEPTED' && (
                        <button
                          type="button"
                          onClick={() => handleContactConsent(c.id, 'ACCEPTED')}
                          className="px-2 py-1 rounded bg-emerald-700 text-white font-semibold cursor-pointer"
                        >
                          {t.safetyCenter.acceptBtn}
                        </button>
                      )}
                      {c.status === 'ACCEPTED' && (
                        <button
                          type="button"
                          onClick={() => handleContactConsent(c.id, 'REVOKED')}
                          className="px-2 py-1 rounded bg-amber-700 text-white font-semibold cursor-pointer"
                        >
                          {t.safetyCenter.revokeBtn}
                        </button>
                      )}
                      <button
                        type="button"
                        onClick={() => handleDeleteContact(c.id)}
                        className="p-1 text-red-700 hover:bg-red-50 rounded cursor-pointer"
                        aria-label={`Remove ${c.contact_name}`}
                      >
                        <Trash2 className="w-3.5 h-3.5" aria-hidden="true" />
                      </button>
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </section>
        </div>
      )}

      {/* Community Threat Intelligence */}
      <section className="bg-white rounded-2xl border border-slate-200 p-6 space-y-4">
        <h2 className="text-lg font-bold text-slate-900 flex items-center gap-2">
          <Users className="w-5 h-5 text-blue-700" aria-hidden="true" />
          <span>{t.safetyCenter.communityTitle}</span>
        </h2>
        {trends.length === 0 ? (
          <p className="text-xs text-slate-500">{t.safetyCenter.communityEmpty}</p>
        ) : (
          <ul className="space-y-2">
            {trends.map((item) => (
              <li key={item.id} className="p-3 rounded-xl bg-slate-50 border border-slate-200 text-xs">
                <div className="font-bold text-slate-900">
                  {item.scam_category} ({item.region}) — {Math.round(item.confidence * 100)}%
                </div>
                <div className="text-slate-600 mt-0.5">{item.pattern_summary}</div>
              </li>
            ))}
          </ul>
        )}

        {isAuthenticated && (
          <form onSubmit={handleCommunitySubmit} className="pt-3 border-t border-slate-200 space-y-2">
            <h3 className="text-sm font-bold text-slate-900">{t.safetyCenter.submitReportTitle}</h3>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
              <input
                type="text"
                value={reportCategory}
                onChange={(e) => setReportCategory(e.target.value)}
                className="rounded-xl border border-slate-300 px-3 py-2 text-xs"
              />
              <input
                type="text"
                value={reportRegion}
                onChange={(e) => setReportRegion(e.target.value)}
                className="rounded-xl border border-slate-300 px-3 py-2 text-xs"
              />
            </div>
            <textarea
              rows={2}
              required
              value={reportSummary}
              onChange={(e) => setReportSummary(e.target.value)}
              placeholder="Describe the scam pattern without sharing private personal data..."
              className="w-full rounded-xl border border-slate-300 p-2.5 text-xs"
            />
            <button
              type="submit"
              className="px-4 py-2 rounded-xl bg-slate-900 text-white text-xs font-semibold cursor-pointer"
            >
              {t.safetyCenter.submitReportBtn}
            </button>
          </form>
        )}
      </section>

      {adminOverview && (
        <section className="bg-[#0B1220] text-white rounded-2xl p-6 space-y-4">
          <h2 className="text-base font-bold text-blue-300">Admin Moderation &amp; Platform Status</h2>
          <p className="text-xs text-slate-300">
            Users: {String(adminOverview.total_users)} · Pending Community Reports:{' '}
            {String(adminOverview.pending_community_reports)}
          </p>
          {adminReports.length > 0 && (
            <ul className="space-y-2">
              {adminReports.map((rep) => (
                <li key={rep.id} className="p-3 rounded-xl bg-slate-900 border border-slate-800 text-xs flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <strong>{rep.scam_category}</strong> ({rep.region}) [{rep.status}]:{' '}
                    {rep.pattern_summary}
                  </div>
                  {rep.status === 'PENDING_REVIEW' && (
                    <div className="flex gap-2">
                      <button
                        type="button"
                        onClick={() => handleModerate(rep.id, 'VALIDATED')}
                        className="px-2.5 py-1 rounded bg-emerald-600 text-white font-semibold cursor-pointer"
                      >
                        Validate
                      </button>
                      <button
                        type="button"
                        onClick={() => handleModerate(rep.id, 'REJECTED')}
                        className="px-2.5 py-1 rounded bg-red-600 text-white font-semibold cursor-pointer"
                      >
                        Reject
                      </button>
                    </div>
                  )}
                </li>
              ))}
            </ul>
          )}
          <AdminEvaluationPanel />
        </section>
      )}
    </div>
  );
};
