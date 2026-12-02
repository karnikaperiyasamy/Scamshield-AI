import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { CheckCircle2, MailWarning, User as UserIcon } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useLanguage } from '../context/LanguageContext';
import { ApiError, authApi, usersApi } from '../services/apiClient';

export const ProfilePage: React.FC = () => {
  const { user, setUser, logout } = useAuth();
  const { t } = useLanguage();
  const navigate = useNavigate();

  const [fullName, setFullName] = useState(user?.full_name || '');
  const [preferredLanguage, setPreferredLanguage] = useState(user?.preferred_language || 'auto');
  const [saving, setSaving] = useState(false);
  const [statusMsg, setStatusMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [verifyMsg, setVerifyMsg] = useState<string | null>(null);

  if (!user) return null;

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setStatusMsg(null);
    setError(null);
    try {
      const updated = await usersApi.updateProfile({
        full_name: fullName.trim(),
        preferred_language: preferredLanguage,
      });
      setUser(updated);
      setStatusMsg('Profile updated successfully.');
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : 'Unable to update profile.');
    } finally {
      setSaving(false);
    }
  };

  const handleResendVerification = async () => {
    try {
      const res = await authApi.resendVerification();
      setVerifyMsg(res.email_delivery ? `${res.message} (${res.email_delivery.detail})` : res.message);
    } catch (err) {
      setVerifyMsg(err instanceof ApiError ? err.detail : 'Could not resend verification.');
    }
  };

  const handleLogout = async () => {
    await logout();
    navigate('/');
  };

  return (
    <div className="max-w-3xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-6">
      <div className="flex items-center gap-3">
        <UserIcon className="w-7 h-7 text-blue-700" aria-hidden="true" />
        <h1 id="main-content" tabIndex={-1} className="text-2xl sm:text-3xl font-extrabold text-slate-900">
          {t.auth.profileTitle}
        </h1>
      </div>

      <div className="bg-white rounded-2xl border border-slate-200 shadow-xs p-6 space-y-5">
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-sm border-b border-slate-200 pb-4">
          <div>
            <span className="text-xs font-semibold uppercase text-slate-500 block">Email</span>
            <span className="font-semibold text-slate-900">{user.email}</span>
          </div>
          <div>
            <span className="text-xs font-semibold uppercase text-slate-500 block">
              Email Verification
            </span>
            {user.is_email_verified ? (
              <span className="inline-flex items-center gap-1 text-emerald-700 font-semibold">
                <CheckCircle2 className="w-4 h-4" aria-hidden="true" />
                Verified
              </span>
            ) : (
              <div className="flex flex-wrap items-center gap-2">
                <span className="inline-flex items-center gap-1 text-amber-700 font-semibold">
                  <MailWarning className="w-4 h-4" aria-hidden="true" />
                  Unverified
                </span>
                <button
                  type="button"
                  onClick={handleResendVerification}
                  className="text-xs text-blue-700 font-semibold hover:underline cursor-pointer"
                >
                  Resend Link
                </button>
              </div>
            )}
            {verifyMsg && <p className="text-xs text-slate-600 mt-1">{verifyMsg}</p>}
          </div>
          <div>
            <span className="text-xs font-semibold uppercase text-slate-500 block">Role</span>
            <span className="font-semibold text-slate-900">{user.role}</span>
          </div>
          <div>
            <span className="text-xs font-semibold uppercase text-slate-500 block">
              Account Created
            </span>
            <span className="font-semibold text-slate-900">
              {new Date(user.created_at).toLocaleDateString()}
            </span>
          </div>
        </div>

        <form onSubmit={handleSave} className="space-y-4">
          <div>
            <label htmlFor="profile-name" className="block text-sm font-semibold text-slate-800 mb-1">
              Full Name
            </label>
            <input
              id="profile-name"
              type="text"
              required
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              className="w-full min-h-[44px] rounded-xl border border-slate-300 px-3.5 py-2 text-sm"
            />
          </div>

          <div>
            <label htmlFor="profile-lang" className="block text-sm font-semibold text-slate-800 mb-1">
              Preferred Default Language
            </label>
            <select
              id="profile-lang"
              value={preferredLanguage}
              onChange={(e) => setPreferredLanguage(e.target.value)}
              className="w-full min-h-[44px] rounded-xl border border-slate-300 px-3.5 py-2 text-sm bg-white"
            >
              <option value="auto">Auto Detect</option>
              <option value="en">English</option>
              <option value="ta">Tamil</option>
              <option value="hi">Hindi</option>
              <option value="te">Telugu</option>
              <option value="ml">Malayalam</option>
              <option value="kn">Kannada</option>
              <option value="bn">Bengali</option>
              <option value="mr">Marathi</option>
              <option value="gu">Gujarati</option>
            </select>
          </div>

          {statusMsg && (
            <p role="status" className="text-sm font-semibold text-emerald-700">
              {statusMsg}
            </p>
          )}
          {error && (
            <p role="alert" className="text-sm font-semibold text-red-700">
              {error}
            </p>
          )}

          <div className="flex flex-wrap gap-3 pt-1">
            <button
              type="submit"
              disabled={saving}
              className="px-5 py-2.5 rounded-xl bg-blue-700 hover:bg-blue-800 text-white text-sm font-semibold cursor-pointer disabled:opacity-60"
            >
              {saving ? 'Saving…' : 'Save Profile'}
            </button>
            <Link
              to="/settings"
              className="px-4 py-2.5 rounded-xl bg-slate-100 hover:bg-slate-200 text-slate-800 text-sm font-semibold"
            >
              Password &amp; Account Settings
            </Link>
            <button
              type="button"
              onClick={handleLogout}
              className="px-4 py-2.5 rounded-xl bg-slate-900 hover:bg-slate-800 text-white text-sm font-semibold cursor-pointer"
            >
              Logout
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};
