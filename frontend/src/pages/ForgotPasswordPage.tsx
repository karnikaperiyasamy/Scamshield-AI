import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { KeyRound } from 'lucide-react';
import { ApiError, authApi } from '../services/apiClient';

export const ForgotPasswordPage: React.FC = () => {
  const [email, setEmail] = useState('');
  const [statusMessage, setStatusMessage] = useState<string | null>(null);
  const [deliveryDetail, setDeliveryDetail] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setStatusMessage(null);
    setDeliveryDetail(null);

    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.trim())) {
      setError('Please enter a valid email address.');
      return;
    }

    setSubmitting(true);
    try {
      const res = await authApi.forgotPassword(email.trim());
      setStatusMessage(res.message);
      if (res.email_delivery) {
        setDeliveryDetail(res.email_delivery.detail);
      }
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : 'Unable to process reset request.');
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
            Forgot Password
          </h1>
        </div>
        <p className="text-sm text-slate-600 mb-6">
          Enter your email address. If an account exists, we will prepare a single-use expiring
          reset link.
        </p>

        {statusMessage && (
          <div role="status" className="mb-5 rounded-xl bg-emerald-50 border border-emerald-300 p-4 text-sm text-emerald-950 space-y-1">
            <p className="font-semibold">{statusMessage}</p>
            {deliveryDetail && <p className="text-xs text-emerald-800">{deliveryDetail}</p>}
          </div>
        )}

        {error && (
          <div role="alert" className="mb-5 rounded-xl bg-red-50 border border-red-300 p-3.5 text-sm text-red-900 font-medium">
            {error}
          </div>
        )}

        <form method="POST" onSubmit={handleSubmit} noValidate className="space-y-4">
          <div>
            <label htmlFor="forgot-email" className="block text-sm font-semibold text-slate-800 mb-1">
              Email address
            </label>
            <input
              id="forgot-email"
              name="email"
              type="email"
              autoComplete="username"
              spellCheck={false}
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="w-full min-h-[48px] rounded-xl border border-slate-300 px-3.5 py-2.5 bg-white"
            />
          </div>

          <button
            type="submit"
            disabled={submitting}
            className="w-full min-h-[48px] rounded-xl bg-blue-700 hover:bg-blue-800 text-white font-semibold text-sm cursor-pointer disabled:opacity-60"
          >
            {submitting ? 'Preparing Reset Link…' : 'Send Reset Link'}
          </button>
        </form>

        <div className="mt-6 pt-4 border-t border-slate-200 flex items-center justify-between text-sm">
          <Link to="/login" className="text-blue-700 font-semibold hover:underline">
            Back to Sign In
          </Link>
          <Link to="/reset-password" className="text-slate-600 hover:underline">
            Have a reset token?
          </Link>
        </div>
      </div>
    </div>
  );
};
