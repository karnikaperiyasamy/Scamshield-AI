import React, { useRef, useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { Eye, EyeOff, LogIn, ShieldCheck } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useLanguage } from '../context/LanguageContext';
import { ApiError } from '../services/apiClient';

export const LoginPage: React.FC = () => {
  const { login, pendingGuestAnalysis } = useAuth();
  const { t } = useLanguage();
  const navigate = useNavigate();
  const location = useLocation();
  const fromPath = (location.state as { from?: string } | null)?.from;

  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [rememberMe, setRememberMe] = useState(false);
  const [showPassword, setShowPassword] = useState(false);
  const [fieldErrors, setFieldErrors] = useState<Record<string, string>>({});
  const [submitError, setSubmitError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const emailRef = useRef<HTMLInputElement>(null);
  const passwordRef = useRef<HTMLInputElement>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitError(null);

    const errors: Record<string, string> = {};
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.trim())) {
      errors.email = 'Please enter a valid email address.';
    }
    if (!password) {
      errors.password = 'Please enter your password.';
    }
    setFieldErrors(errors);

    if (Object.keys(errors).length > 0) {
      if (errors.email) emailRef.current?.focus();
      else passwordRef.current?.focus();
      return;
    }

    setSubmitting(true);
    try {
      await login(email.trim(), password, rememberMe);
      if (pendingGuestAnalysis) {
        navigate('/message-intelligence', { replace: true });
      } else {
        navigate(fromPath || '/dashboard', { replace: true });
      }
    } catch (err) {
      setSubmitError(err instanceof ApiError ? err.detail : 'Unable to sign in. Please try again.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="max-w-md mx-auto px-4 py-10">
      <div className="bg-white rounded-2xl border border-slate-200 shadow-sm p-6 sm:p-8">
        <div className="flex items-center gap-2.5 mb-2">
          <LogIn className="w-6 h-6 text-blue-700" aria-hidden="true" />
          <h1 id="main-content" tabIndex={-1} className="text-2xl font-bold text-slate-900">
            {t.auth.loginTitle}
          </h1>
        </div>
        <p className="text-sm text-slate-600 mb-6">
          Access your saved cloud scan history, profile preferences, and feedback tools.
        </p>

        {pendingGuestAnalysis && (
          <div className="mb-5 rounded-xl bg-blue-50 border border-blue-200 p-3.5 text-xs text-blue-900 flex items-start gap-2">
            <ShieldCheck className="w-4 h-4 text-blue-700 shrink-0 mt-0.5" aria-hidden="true" />
            <span>
              Your guest analysis is preserved. After signing in, you can choose whether to save it
              to your history.
            </span>
          </div>
        )}

        {submitError && (
          <div role="alert" className="mb-5 rounded-xl bg-red-50 border border-red-300 p-3.5 text-sm text-red-900 font-medium">
            {submitError}
          </div>
        )}

        <form method="POST" onSubmit={handleSubmit} noValidate className="space-y-4">
          <div>
            <label htmlFor="login-email" className="block text-sm font-semibold text-slate-800 mb-1">
              Email address
            </label>
            <input
              ref={emailRef}
              id="login-email"
              name="email"
              type="email"
              autoComplete="username"
              spellCheck={false}
              required
              value={email}
              aria-invalid={fieldErrors.email ? 'true' : 'false'}
              aria-describedby={fieldErrors.email ? 'login-email-err' : undefined}
              onChange={(e) => {
                setEmail(e.target.value);
                if (fieldErrors.email) {
                  setFieldErrors((prev) => {
                    const next = { ...prev };
                    delete next.email;
                    return next;
                  });
                }
              }}
              className="w-full min-h-[48px] rounded-xl border border-slate-300 px-3.5 py-2.5 text-slate-900 bg-white"
            />
            {fieldErrors.email && (
              <p id="login-email-err" className="mt-1 text-xs font-medium text-red-700">
                {fieldErrors.email}
              </p>
            )}
          </div>

          <div>
            <div className="flex items-center justify-between mb-1">
              <label htmlFor="login-password" className="block text-sm font-semibold text-slate-800">
                Password
              </label>
              <button
                type="button"
                aria-pressed={showPassword}
                onClick={() => setShowPassword((prev) => !prev)}
                className="inline-flex items-center gap-1 text-xs font-semibold text-blue-700 hover:text-blue-800 cursor-pointer"
              >
                {showPassword ? <EyeOff className="w-3.5 h-3.5" /> : <Eye className="w-3.5 h-3.5" />}
                <span>{showPassword ? 'Hide password' : 'Show password'}</span>
              </button>
            </div>
            <input
              ref={passwordRef}
              id="login-password"
              name="password"
              type={showPassword ? 'text' : 'password'}
              autoComplete="current-password"
              required
              value={password}
              aria-invalid={fieldErrors.password ? 'true' : 'false'}
              aria-describedby={fieldErrors.password ? 'login-pw-err' : undefined}
              onChange={(e) => {
                setPassword(e.target.value);
                if (fieldErrors.password) {
                  setFieldErrors((prev) => {
                    const next = { ...prev };
                    delete next.password;
                    return next;
                  });
                }
              }}
              className="w-full min-h-[48px] rounded-xl border border-slate-300 px-3.5 py-2.5 text-slate-900 bg-white"
            />
            {fieldErrors.password && (
              <p id="login-pw-err" className="mt-1 text-xs font-medium text-red-700">
                {fieldErrors.password}
              </p>
            )}
          </div>

          <div className="flex items-center justify-between gap-2 text-xs sm:text-sm">
            <label className="inline-flex items-center gap-2 text-slate-700 cursor-pointer">
              <input
                type="checkbox"
                checked={rememberMe}
                onChange={(e) => setRememberMe(e.target.checked)}
                className="w-4 h-4 accent-blue-700"
              />
              <span>Remember me (30 days)</span>
            </label>
            <Link to="/forgot-password" className="text-blue-700 font-semibold hover:underline">
              Forgot password?
            </Link>
          </div>

          <button
            type="submit"
            disabled={submitting}
            className="w-full min-h-[48px] rounded-xl bg-blue-700 hover:bg-blue-800 text-white font-semibold text-sm cursor-pointer disabled:opacity-60"
          >
            {submitting ? 'Signing in…' : 'Sign In'}
          </button>
        </form>

        <div className="mt-6 pt-5 border-t border-slate-200 space-y-3 text-sm">
          <div className="flex items-center justify-between">
            <span className="text-slate-600">New to SafeSphere AI?</span>
            <Link to="/register" className="text-blue-700 font-semibold hover:underline">
              Create an account
            </Link>
          </div>
          <Link
            to="/message-intelligence"
            className="block w-full text-center py-2.5 rounded-xl bg-slate-100 hover:bg-slate-200 text-slate-800 font-semibold text-sm"
          >
            Continue as Guest
          </Link>
        </div>
      </div>
    </div>
  );
};
