import React, { useEffect, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { MailCheck } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useLanguage } from '../context/LanguageContext';
import { ApiError, authApi } from '../services/apiClient';

// Guard against React StrictMode double-effect consuming one-time tokens twice
const attemptedInitialTokens = new Set<string>();

export const VerifyEmailPage: React.FC = () => {
  const [searchParams] = useSearchParams();
  const initialToken = (searchParams.get('token') || '').trim();
  const { isAuthenticated, user, refreshUserProfile } = useAuth();
  const { lang } = useLanguage();

  const [token, setToken] = useState(initialToken);
  const [statusMessage, setStatusMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const [resendEmail, setResendEmail] = useState(user?.email || '');
  const [resendMessage, setResendMessage] = useState<string | null>(null);
  const [resendError, setResendError] = useState<string | null>(null);

  const copy = {
    en: {
      title: 'Email Verification',
      subtitle: 'Enter the 6-digit OTP code or verification token from your email.',
      alreadyVerified: 'Your email address is verified.',
      inputLabel: '6-Digit OTP Code or Verification Token',
      placeholder: 'Enter 6-digit OTP (e.g. 482910) or token...',
      submit: 'Verify Email',
      submitting: 'Verifying…',
      needNew: 'Need a new verification link or OTP?',
      resendBtn: 'Resend Verification Email',
      goDashboard: 'Go to Dashboard →',
      signIn: 'Sign in →',
    },
    ta: {
      title: 'மின்னஞ்சல் சரிபார்ப்பு',
      subtitle: 'உங்கள் மின்னஞ்சலுக்கு வந்த 6 இலக்க OTP குறியீடு அல்லது டோக்கனை உள்ளிடவும்.',
      alreadyVerified: 'உங்கள் மின்னஞ்சல் முகவரி சரிபார்க்கப்பட்டது.',
      inputLabel: '6 இலக்க OTP குறியீடு அல்லது சரிபார்ப்பு டோக்கன்',
      placeholder: '6 இலக்க OTP (எ.கா. 482910) அல்லது டோக்கனை உள்ளிடவும்...',
      submit: 'மின்னஞ்சலை சரிபார்',
      submitting: 'சரிபார்க்கிறது…',
      needNew: 'புதிய சரிபார்ப்பு இணைப்பு அல்லது OTP வேண்டுமா?',
      resendBtn: 'மின்னஞ்சலை மீண்டும் அனுப்பு',
      goDashboard: 'டாஷ்போர்டுக்குச் செல் →',
      signIn: 'உள்நுழைக →',
    },
    hi: {
      title: 'ईमेल सत्यापन',
      subtitle: 'अपने ईमेल में आया 6 अंकों का OTP कोड या सत्यापन टोकन दर्ज करें।',
      alreadyVerified: 'आपका ईमेल पता सत्यापित हो चुका है।',
      inputLabel: '6 अंकों का OTP कोड या सत्यापन टोकन',
      placeholder: '6 अंकों का OTP (उदा. 482910) या टोकन डालें...',
      submit: 'ईमेल सत्यापित करें',
      submitting: 'सत्यापित किया जा रहा है…',
      needNew: 'नया सत्यापन लिंक या OTP चाहिए?',
      resendBtn: 'सत्यापन ईमेल फिर से भेजें',
      goDashboard: 'डैशबोर्ड पर जाएं →',
      signIn: 'लॉगिन करें →',
    },
  }[lang];

  const verify = async (rawToken: string) => {
    setSubmitting(true);
    setError(null);
    setStatusMessage(null);
    try {
      const res = await authApi.verifyEmail(rawToken.trim());
      setStatusMessage(res.message);
      if (isAuthenticated) {
        await refreshUserProfile();
      }
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : 'Verification failed.');
    } finally {
      setSubmitting(false);
    }
  };

  useEffect(() => {
    if (initialToken && !attemptedInitialTokens.has(initialToken)) {
      attemptedInitialTokens.add(initialToken);
      verify(initialToken);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [initialToken]);

  const handleManualVerify = (e: React.FormEvent) => {
    e.preventDefault();
    const cleaned = token.trim();
    if (cleaned.length < 6) {
      setError('Please enter the 6-digit OTP code or full verification token.');
      return;
    }
    verify(cleaned);
  };

  const handleResend = async () => {
    setResendMessage(null);
    setResendError(null);
    try {
      const res = await authApi.resendVerification(isAuthenticated ? undefined : resendEmail.trim());
      setResendMessage(
        res.email_delivery ? `${res.message} (${res.email_delivery.detail})` : res.message
      );
    } catch (err) {
      setResendError(err instanceof ApiError ? err.detail : 'Unable to resend verification email.');
    }
  };

  return (
    <div className="max-w-lg mx-auto px-4 py-10">
      <div className="bg-white rounded-2xl border border-slate-200 shadow-sm p-6 sm:p-8 space-y-6">
        <div>
          <div className="flex items-center gap-2.5 mb-2">
            <MailCheck className="w-6 h-6 text-blue-700" aria-hidden="true" />
            <h1 id="main-content" tabIndex={-1} className="text-2xl font-bold text-slate-900">
              {copy.title}
            </h1>
          </div>
          <p className="text-sm text-slate-600">{copy.subtitle}</p>
        </div>

        {(statusMessage || user?.is_email_verified) && (
          <div role="status" className="rounded-xl bg-emerald-50 border border-emerald-300 p-4 text-sm text-emerald-950">
            <p className="font-semibold">{statusMessage || copy.alreadyVerified}</p>
            <Link
              to={isAuthenticated ? '/dashboard' : '/login'}
              className="inline-block mt-2 text-blue-700 font-semibold hover:underline"
            >
              {isAuthenticated ? copy.goDashboard : copy.signIn}
            </Link>
          </div>
        )}

        {error && !user?.is_email_verified && (
          <div role="alert" className="rounded-xl bg-red-50 border border-red-300 p-3.5 text-sm text-red-900 font-medium">
            {error}
          </div>
        )}

        <form onSubmit={handleManualVerify} className="space-y-3">
          <div>
            <label htmlFor="verify-token" className="block text-sm font-semibold text-slate-800 mb-1">
              {copy.inputLabel}
            </label>
            <input
              id="verify-token"
              name="token"
              type="text"
              value={token}
              onChange={(e) => setToken(e.target.value)}
              placeholder={copy.placeholder}
              className="w-full min-h-[48px] rounded-xl border border-slate-300 px-3.5 py-2.5 font-mono text-sm"
            />
          </div>
          <button
            type="submit"
            disabled={submitting}
            className="w-full min-h-[48px] rounded-xl bg-blue-700 hover:bg-blue-800 text-white font-semibold text-sm cursor-pointer disabled:opacity-60"
          >
            {submitting ? copy.submitting : copy.submit}
          </button>
        </form>

        <div className="pt-4 border-t border-slate-200 space-y-3">
          <h2 className="text-sm font-bold text-slate-900">{copy.needNew}</h2>
          {!isAuthenticated && (
            <div>
              <label htmlFor="resend-email" className="block text-xs font-semibold text-slate-700 mb-1">
                Account Email
              </label>
              <input
                id="resend-email"
                type="email"
                value={resendEmail}
                onChange={(e) => setResendEmail(e.target.value)}
                className="w-full min-h-[44px] rounded-xl border border-slate-300 px-3 py-2 text-sm"
              />
            </div>
          )}
          {resendMessage && (
            <p role="status" className="text-xs font-semibold text-emerald-700">
              {resendMessage}
            </p>
          )}
          {resendError && (
            <p role="alert" className="text-xs font-semibold text-red-700">
              {resendError}
            </p>
          )}
          <button
            type="button"
            onClick={handleResend}
            className="px-4 py-2.5 rounded-xl bg-slate-100 hover:bg-slate-200 text-slate-800 text-sm font-semibold cursor-pointer"
          >
            {copy.resendBtn}
          </button>
        </div>
      </div>
    </div>
  );
};
