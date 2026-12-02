import React, { useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { Eye, EyeOff, KeyRound } from 'lucide-react';
import { ApiError, authApi } from '../services/apiClient';

export const ResetPasswordPage: React.FC = () => {
  const [searchParams] = useSearchParams();
  const [token, setToken] = useState(() => searchParams.get('token') || '');
  const [newPassword, setNewPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);

  const [statusMessage, setStatusMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setStatusMessage(null);

    if (!token.trim()) {
      setError('Reset token is required.');
      return;
    }
    if (newPassword !== confirmPassword) {
      setError('New password and confirmation do not match.');
      return;
    }

    setSubmitting(true);
    try {
      const res = await authApi.resetPassword({
        token: token.trim(),
        new_password: newPassword,
        confirm_password: confirmPassword,
      });
      setStatusMessage(res.message);
      setNewPassword('');
      setConfirmPassword('');
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : 'Password reset failed.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="max-w-md mx-auto px-4 py-10">
      <div className="bg-white rounded-2xl border border-slate-200 shadow-sm p-6 sm:p-8">
        <div className="flex items-center gap-2.5 mb-2">
          <KeyRound className="w-6 h-6 text-blue-700" aria-hidden="true" />
          <h1 id="main-content" tabIndex={-1} className="text-2xl font-bold text-slate-900">
            Reset Password
          </h1>
        </div>
        <p className="text-sm text-slate-600 mb-6">
          Choose a strong new password. All existing active sessions will be revoked upon reset.
        </p>

        {statusMessage && (
          <div role="status" className="mb-5 rounded-xl bg-emerald-50 border border-emerald-300 p-4 text-sm text-emerald-950">
            <p className="font-semibold">{statusMessage}</p>
            <Link to="/login" className="inline-block mt-2 text-blue-700 font-semibold hover:underline">
              Proceed to Login →
            </Link>
          </div>
        )}

        {error && (
          <div role="alert" className="mb-5 rounded-xl bg-red-50 border border-red-300 p-3.5 text-sm text-red-900 font-medium">
            {error}
          </div>
        )}

        <form method="POST" onSubmit={handleSubmit} noValidate className="space-y-4">
          <div>
            <label htmlFor="reset-token" className="block text-sm font-semibold text-slate-800 mb-1">
              Reset Token
            </label>
            <input
              id="reset-token"
              name="token"
              type="text"
              required
              value={token}
              onChange={(e) => setToken(e.target.value)}
              className="w-full min-h-[48px] rounded-xl border border-slate-300 px-3.5 py-2.5 bg-white font-mono text-sm"
            />
          </div>

          <div>
            <div className="flex items-center justify-between mb-1">
              <label htmlFor="reset-new-pw" className="block text-sm font-semibold text-slate-800">
                New Password
              </label>
              <button
                type="button"
                aria-pressed={showPassword}
                onClick={() => setShowPassword((prev) => !prev)}
                className="inline-flex items-center gap-1 text-xs font-semibold text-blue-700 cursor-pointer"
              >
                {showPassword ? <EyeOff className="w-3.5 h-3.5" /> : <Eye className="w-3.5 h-3.5" />}
                <span>{showPassword ? 'Hide' : 'Show'}</span>
              </button>
            </div>
            <input
              id="reset-new-pw"
              name="new_password"
              type={showPassword ? 'text' : 'password'}
              autoComplete="new-password"
              required
              value={newPassword}
              onChange={(e) => setNewPassword(e.target.value)}
              className="w-full min-h-[48px] rounded-xl border border-slate-300 px-3.5 py-2.5 bg-white"
            />
          </div>

          <div>
            <label htmlFor="reset-confirm-pw" className="block text-sm font-semibold text-slate-800 mb-1">
              Confirm New Password
            </label>
            <input
              id="reset-confirm-pw"
              name="confirm_password"
              type={showPassword ? 'text' : 'password'}
              autoComplete="new-password"
              required
              value={confirmPassword}
              onChange={(e) => setConfirmPassword(e.target.value)}
              className="w-full min-h-[48px] rounded-xl border border-slate-300 px-3.5 py-2.5 bg-white"
            />
          </div>

          <button
            type="submit"
            disabled={submitting}
            className="w-full min-h-[48px] rounded-xl bg-blue-700 hover:bg-blue-800 text-white font-semibold text-sm cursor-pointer disabled:opacity-60"
          >
            {submitting ? 'Resetting Password…' : 'Update Password'}
          </button>
        </form>
      </div>
    </div>
  );
};
