import React, { useRef, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { Eye, EyeOff, ShieldCheck, UserPlus } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useLanguage } from '../context/LanguageContext';
import { ApiError } from '../services/apiClient';

function validatePassword(pw: string): string | null {
  if (pw.length < 8) return 'Password must be at least 8 characters long.';
  if (!/[A-Z]/.test(pw)) return 'Include at least one uppercase letter.';
  if (!/[a-z]/.test(pw)) return 'Include at least one lowercase letter.';
  if (!/\d/.test(pw)) return 'Include at least one digit.';
  if (!/[^A-Za-z0-9\s]/.test(pw)) return 'Include at least one special character.';
  return null;
}

export const RegisterPage: React.FC = () => {
  const { register, pendingGuestAnalysis } = useAuth();
  const { t } = useLanguage();
  const navigate = useNavigate();

  const [fullName, setFullName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [acceptTerms, setAcceptTerms] = useState(false);
  const [showPassword, setShowPassword] = useState(false);

  const [fieldErrors, setFieldErrors] = useState<Record<string, string>>({});
  const [submitError, setSubmitError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const nameRef = useRef<HTMLInputElement>(null);
  const emailRef = useRef<HTMLInputElement>(null);
  const passwordRef = useRef<HTMLInputElement>(null);
  const confirmRef = useRef<HTMLInputElement>(null);
  const termsRef = useRef<HTMLInputElement>(null);

  const validateField = (field: string, value?: string | boolean) => {
    const next = { ...fieldErrors };
    if (field === 'fullName') {
      const v = String(value ?? fullName).trim();
      if (v.length < 2) next.fullName = 'Full name must be at least 2 characters.';
      else delete next.fullName;
    }
    if (field === 'email') {
      const v = String(value ?? email).trim();
      if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(v)) next.email = 'Enter a valid email address.';
      else delete next.email;
    }
    if (field === 'password') {
      const v = String(value ?? password);
      const err = validatePassword(v);
      if (err) next.password = err;
      else delete next.password;
    }
    if (field === 'confirmPassword') {
      const v = String(value ?? confirmPassword);
      if (v !== password) next.confirmPassword = 'Passwords do not match.';
      else delete next.confirmPassword;
    }
    if (field === 'acceptTerms') {
      const checked = Boolean(value ?? acceptTerms);
      if (!checked) next.acceptTerms = 'Please accept the terms and privacy policy.';
      else delete next.acceptTerms;
    }
    setFieldErrors(next);
    return next;
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitError(null);

    const errors: Record<string, string> = {};
    if (fullName.trim().length < 2) errors.fullName = 'Full name must be at least 2 characters.';
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.trim())) errors.email = 'Enter a valid email address.';
    const pwErr = validatePassword(password);
    if (pwErr) errors.password = pwErr;
    if (confirmPassword !== password) errors.confirmPassword = 'Passwords do not match.';
    if (!acceptTerms) errors.acceptTerms = 'Please accept the terms and privacy policy.';

    setFieldErrors(errors);
    if (Object.keys(errors).length > 0) {
      if (errors.fullName) nameRef.current?.focus();
      else if (errors.email) emailRef.current?.focus();
      else if (errors.password) passwordRef.current?.focus();
      else if (errors.confirmPassword) confirmRef.current?.focus();
      else if (errors.acceptTerms) termsRef.current?.focus();
      return;
    }

    setSubmitting(true);
    try {
      const res = await register({
        full_name: fullName.trim(),
        email: email.trim(),
        password,
        confirm_password: confirmPassword,
        accept_terms: acceptTerms,
      });
      if (pendingGuestAnalysis) {
        navigate('/message-intelligence', {
          state: { registrationNotice: res.email_delivery?.detail },
        });
      } else {
        navigate('/dashboard', {
          state: { registrationNotice: res.email_delivery?.detail },
        });
      }
    } catch (err) {
      setSubmitError(err instanceof ApiError ? err.detail : 'Registration failed. Please try again.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="max-w-lg mx-auto px-4 py-10">
      <div className="bg-white rounded-2xl border border-slate-200 shadow-sm p-6 sm:p-8">
        <div className="flex items-center gap-2.5 mb-2">
          <UserPlus className="w-6 h-6 text-blue-700" aria-hidden="true" />
          <h1 id="main-content" tabIndex={-1} className="text-2xl font-bold text-slate-900">
            {t.auth.registerTitle}
          </h1>
        </div>
        <p className="text-sm text-slate-600 mb-6">
          Save scan history securely, submit feedback, and manage your language preferences.
        </p>

        {pendingGuestAnalysis && (
          <div className="mb-5 rounded-xl bg-blue-50 border border-blue-200 p-3.5 text-xs text-blue-900 flex items-start gap-2">
            <ShieldCheck className="w-4 h-4 text-blue-700 shrink-0 mt-0.5" aria-hidden="true" />
            <span>
              Your recent guest analysis is preserved. After creating your account, you can confirm
              saving it to your cloud history.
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
            <label htmlFor="reg-full-name" className="block text-sm font-semibold text-slate-800 mb-1">
              Full name <span aria-hidden="true" className="text-red-600">*</span>
            </label>
            <input
              ref={nameRef}
              id="reg-full-name"
              name="full_name"
              type="text"
              autoComplete="name"
              required
              value={fullName}
              aria-invalid={fieldErrors.fullName ? 'true' : 'false'}
              aria-describedby={fieldErrors.fullName ? 'reg-name-err' : undefined}
              onChange={(e) => {
                setFullName(e.target.value);
                if (fieldErrors.fullName) validateField('fullName', e.target.value);
              }}
              onBlur={() => validateField('fullName')}
              className="w-full min-h-[48px] rounded-xl border border-slate-300 px-3.5 py-2.5 text-slate-900 bg-white"
            />
            {fieldErrors.fullName && (
              <p id="reg-name-err" className="mt-1 text-xs font-medium text-red-700">
                {fieldErrors.fullName}
              </p>
            )}
          </div>

          <div>
            <label htmlFor="reg-email" className="block text-sm font-semibold text-slate-800 mb-1">
              Email address <span aria-hidden="true" className="text-red-600">*</span>
            </label>
            <input
              ref={emailRef}
              id="reg-email"
              name="email"
              type="email"
              autoComplete="username"
              spellCheck={false}
              required
              value={email}
              aria-invalid={fieldErrors.email ? 'true' : 'false'}
              aria-describedby={fieldErrors.email ? 'reg-email-err' : undefined}
              onChange={(e) => {
                setEmail(e.target.value);
                if (fieldErrors.email) validateField('email', e.target.value);
              }}
              onBlur={() => validateField('email')}
              className="w-full min-h-[48px] rounded-xl border border-slate-300 px-3.5 py-2.5 text-slate-900 bg-white"
            />
            {fieldErrors.email && (
              <p id="reg-email-err" className="mt-1 text-xs font-medium text-red-700">
                {fieldErrors.email}
              </p>
            )}
          </div>

          <div>
            <div className="flex items-center justify-between mb-1">
              <label htmlFor="reg-password" className="block text-sm font-semibold text-slate-800">
                Password <span aria-hidden="true" className="text-red-600">*</span>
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
              id="reg-password"
              name="password"
              type={showPassword ? 'text' : 'password'}
              autoComplete="new-password"
              required
              value={password}
              aria-invalid={fieldErrors.password ? 'true' : 'false'}
              aria-describedby={
                fieldErrors.password ? 'reg-pw-help reg-pw-err' : 'reg-pw-help'
              }
              onChange={(e) => {
                setPassword(e.target.value);
                if (fieldErrors.password) validateField('password', e.target.value);
              }}
              onBlur={() => validateField('password')}
              className="w-full min-h-[48px] rounded-xl border border-slate-300 px-3.5 py-2.5 text-slate-900 bg-white"
            />
            <p id="reg-pw-help" className="mt-1 text-xs text-slate-500">
              At least 8 characters with uppercase, lowercase, number, and symbol.
            </p>
            {fieldErrors.password && (
              <p id="reg-pw-err" className="mt-1 text-xs font-medium text-red-700">
                {fieldErrors.password}
              </p>
            )}
          </div>

          <div>
            <label htmlFor="reg-confirm-password" className="block text-sm font-semibold text-slate-800 mb-1">
              Confirm password <span aria-hidden="true" className="text-red-600">*</span>
            </label>
            <input
              ref={confirmRef}
              id="reg-confirm-password"
              name="confirm_password"
              type={showPassword ? 'text' : 'password'}
              autoComplete="new-password"
              required
              value={confirmPassword}
              aria-invalid={fieldErrors.confirmPassword ? 'true' : 'false'}
              aria-describedby={fieldErrors.confirmPassword ? 'reg-confirm-err' : undefined}
              onChange={(e) => {
                setConfirmPassword(e.target.value);
                if (fieldErrors.confirmPassword) validateField('confirmPassword', e.target.value);
              }}
              onBlur={() => validateField('confirmPassword')}
              className="w-full min-h-[48px] rounded-xl border border-slate-300 px-3.5 py-2.5 text-slate-900 bg-white"
            />
            {fieldErrors.confirmPassword && (
              <p id="reg-confirm-err" className="mt-1 text-xs font-medium text-red-700">
                {fieldErrors.confirmPassword}
              </p>
            )}
          </div>

          <div className="pt-1">
            <div className="flex items-start gap-2.5">
              <input
                ref={termsRef}
                id="reg-accept-terms"
                name="accept_terms"
                type="checkbox"
                checked={acceptTerms}
                aria-invalid={fieldErrors.acceptTerms ? 'true' : 'false'}
                aria-describedby={fieldErrors.acceptTerms ? 'reg-terms-err' : undefined}
                onChange={(e) => {
                  setAcceptTerms(e.target.checked);
                  validateField('acceptTerms', e.target.checked);
                }}
                className="mt-1 w-4 h-4 accent-blue-700"
              />
              <label htmlFor="reg-accept-terms" className="text-xs text-slate-700 leading-relaxed">
                I agree to the SafeSphere AI Terms of Service and Privacy Notice (saved scan history
                is isolated to my account and deleted upon account removal).
              </label>
            </div>
            {fieldErrors.acceptTerms && (
              <p id="reg-terms-err" className="mt-1 text-xs font-medium text-red-700">
                {fieldErrors.acceptTerms}
              </p>
            )}
          </div>

          <button
            type="submit"
            disabled={submitting}
            className="w-full min-h-[48px] rounded-xl bg-blue-700 hover:bg-blue-800 text-white font-semibold text-sm cursor-pointer disabled:opacity-60"
          >
            {submitting ? 'Creating account…' : 'Create Account'}
          </button>
        </form>

        <div className="mt-6 pt-5 border-t border-slate-200 flex flex-wrap items-center justify-between gap-2 text-sm">
          <span className="text-slate-600">
            Already registered?{' '}
            <Link to="/login" className="text-blue-700 font-semibold hover:underline">
              Sign in
            </Link>
          </span>
          <Link to="/message-intelligence" className="text-slate-700 font-medium hover:underline">
            Continue as Guest →
          </Link>
        </div>
      </div>
    </div>
  );
};
