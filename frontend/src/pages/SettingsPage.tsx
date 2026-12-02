import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { KeyRound, Settings as SettingsIcon, Trash2 } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useLanguage } from '../context/LanguageContext';
import { ApiError, usersApi } from '../services/apiClient';
import { PrivacyPreferencesPanel } from '../components/extensions/PrivacyAndEvaluationPanels';

export const SettingsPage: React.FC = () => {
  const { setUser } = useAuth();
  const { t } = useLanguage();
  const navigate = useNavigate();

  const [currentPassword, setCurrentPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [pwMsg, setPwMsg] = useState<string | null>(null);
  const [pwErr, setPwErr] = useState<string | null>(null);
  const [changingPw, setChangingPw] = useState(false);

  const [deletePassword, setDeletePassword] = useState('');
  const [deleteErr, setDeleteErr] = useState<string | null>(null);
  const [deleting, setDeleting] = useState(false);

  const handleChangePassword = async (e: React.FormEvent) => {
    e.preventDefault();
    setPwMsg(null);
    setPwErr(null);

    if (newPassword !== confirmPassword) {
      setPwErr('New password and confirmation do not match.');
      return;
    }

    setChangingPw(true);
    try {
      const res = await usersApi.changePassword({
        current_password: currentPassword,
        new_password: newPassword,
        confirm_password: confirmPassword,
      });
      setPwMsg(res.message);
      setCurrentPassword('');
      setNewPassword('');
      setConfirmPassword('');
      setUser(null);
      navigate('/login');
    } catch (err) {
      setPwErr(err instanceof ApiError ? err.detail : 'Unable to update password.');
    } finally {
      setChangingPw(false);
    }
  };

  const handleDeleteAccount = async (e: React.FormEvent) => {
    e.preventDefault();
    setDeleteErr(null);
    if (!deletePassword) {
      setDeleteErr('Please enter your current password to confirm account deletion.');
      return;
    }
    if (
      !window.confirm(
        'Permanently delete your account and all saved scan history? This cannot be undone.'
      )
    ) {
      return;
    }
    setDeleting(true);
    try {
      await usersApi.deleteAccount(deletePassword);
      setUser(null);
      navigate('/');
    } catch (err) {
      setDeleteErr(err instanceof ApiError ? err.detail : 'Account deletion failed.');
    } finally {
      setDeleting(false);
    }
  };

  return (
    <div className="max-w-3xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-6">
      <div className="flex items-center gap-2.5">
        <SettingsIcon className="w-7 h-7 text-blue-700" aria-hidden="true" />
        <h1 id="main-content" tabIndex={-1} className="text-2xl sm:text-3xl font-extrabold text-slate-900">
          {t.auth.settingsTitle}
        </h1>
      </div>

      {/* Change Password */}
      <section className="bg-white rounded-2xl border border-slate-200 p-6 shadow-xs space-y-4">
        <h2 className="text-lg font-bold text-slate-900 flex items-center gap-2">
          <KeyRound className="w-5 h-5 text-blue-700" aria-hidden="true" />
          <span>Change Password</span>
        </h2>
        <p className="text-xs text-slate-600">
          Updating your password revokes all active refresh sessions across devices.
        </p>

        <form onSubmit={handleChangePassword} className="space-y-3">
          <div>
            <label htmlFor="chg-current" className="block text-sm font-semibold text-slate-800 mb-1">
              Current Password
            </label>
            <input
              id="chg-current"
              type="password"
              autoComplete="current-password"
              required
              value={currentPassword}
              onChange={(e) => setCurrentPassword(e.target.value)}
              className="w-full min-h-[44px] rounded-xl border border-slate-300 px-3.5 py-2 text-sm"
            />
          </div>
          <div>
            <label htmlFor="chg-new" className="block text-sm font-semibold text-slate-800 mb-1">
              New Password
            </label>
            <input
              id="chg-new"
              type="password"
              autoComplete="new-password"
              required
              value={newPassword}
              onChange={(e) => setNewPassword(e.target.value)}
              className="w-full min-h-[44px] rounded-xl border border-slate-300 px-3.5 py-2 text-sm"
            />
          </div>
          <div>
            <label htmlFor="chg-confirm" className="block text-sm font-semibold text-slate-800 mb-1">
              Confirm New Password
            </label>
            <input
              id="chg-confirm"
              type="password"
              autoComplete="new-password"
              required
              value={confirmPassword}
              onChange={(e) => setConfirmPassword(e.target.value)}
              className="w-full min-h-[44px] rounded-xl border border-slate-300 px-3.5 py-2 text-sm"
            />
          </div>
          {pwMsg && (
            <p role="status" className="text-sm font-semibold text-emerald-700">
              {pwMsg}
            </p>
          )}
          {pwErr && (
            <p role="alert" className="text-sm font-semibold text-red-700">
              {pwErr}
            </p>
          )}
          <button
            type="submit"
            disabled={changingPw}
            className="px-5 py-2.5 rounded-xl bg-blue-700 hover:bg-blue-800 text-white text-sm font-semibold cursor-pointer disabled:opacity-60"
          >
            {changingPw ? 'Updating…' : 'Change Password'}
          </button>
        </form>
      </section>

      <PrivacyPreferencesPanel />

      {/* Delete Account */}
      <section className="bg-red-50/70 rounded-2xl border border-red-300 p-6 space-y-4">
        <h2 className="text-lg font-bold text-red-950 flex items-center gap-2">
          <Trash2 className="w-5 h-5 text-red-700" aria-hidden="true" />
          <span>Delete Account &amp; Data</span>
        </h2>
        <p className="text-sm text-red-900">
          Deleting your account permanently removes your profile, active sessions, saved scan
          history, and feedback entries from your account.
        </p>

        <form onSubmit={handleDeleteAccount} className="space-y-3">
          <div>
            <label htmlFor="del-pw" className="block text-sm font-semibold text-red-950 mb-1">
              Confirm Password to Delete Account
            </label>
            <input
              id="del-pw"
              type="password"
              autoComplete="current-password"
              required
              value={deletePassword}
              onChange={(e) => setDeletePassword(e.target.value)}
              className="w-full min-h-[44px] rounded-xl border border-red-300 bg-white px-3.5 py-2 text-sm"
            />
          </div>
          {deleteErr && (
            <p role="alert" className="text-sm font-semibold text-red-800">
              {deleteErr}
            </p>
          )}
          <button
            type="submit"
            disabled={deleting}
            className="px-5 py-2.5 rounded-xl bg-red-700 hover:bg-red-800 text-white text-sm font-semibold cursor-pointer disabled:opacity-60"
          >
            {deleting ? 'Deleting Account…' : 'Permanently Delete Account'}
          </button>
        </form>
      </section>
    </div>
  );
};
