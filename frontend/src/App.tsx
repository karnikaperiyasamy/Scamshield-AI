import React, { useEffect, useState } from 'react';
import { BrowserRouter, Link, Navigate, Route, Routes } from 'react-router-dom';
import { WifiOff } from 'lucide-react';
import { Navbar } from './components/Navbar';
import { ProtectedRoute } from './components/ProtectedRoute';
import { AuthProvider } from './context/AuthContext';
import { LanguageProvider, useLanguage } from './context/LanguageContext';
import { AnalysisResultPage } from './pages/AnalysisResultPage';
import { AnalyzersHubPage } from './pages/AnalyzersHubPage';
import { AssistantPage } from './pages/AssistantPage';
import { BeforeYouActPage } from './pages/BeforeYouActPage';
import { DashboardPage } from './pages/DashboardPage';
import { EmergencyCenterPage } from './pages/EmergencyCenterPage';
import { ForgotPasswordPage } from './pages/ForgotPasswordPage';
import { HistoryPage } from './pages/HistoryPage';
import { LandingPage } from './pages/LandingPage';
import { LoginPage } from './pages/LoginPage';
import { MessageIntelligencePage } from './pages/MessageIntelligencePage';
import { ProfilePage } from './pages/ProfilePage';
import { ProtectionEcosystemPage } from './pages/ProtectionEcosystemPage';
import { RegisterPage } from './pages/RegisterPage';
import { ResetPasswordPage } from './pages/ResetPasswordPage';
import { ScamJourneyPage } from './pages/ScamJourneyPage';
import { SettingsPage } from './pages/SettingsPage';
import { UrlCheckerPage } from './pages/UrlCheckerPage';
import { VerifyEmailPage } from './pages/VerifyEmailPage';

export const AppRoutes: React.FC = () => {
  const { t } = useLanguage();
  const [isOnline, setIsOnline] = useState<boolean>(
    typeof navigator !== 'undefined' ? navigator.onLine : true
  );

  useEffect(() => {
    const onOnline = () => setIsOnline(true);
    const onOffline = () => setIsOnline(false);
    window.addEventListener('online', onOnline);
    window.addEventListener('offline', onOffline);
    return () => {
      window.removeEventListener('online', onOnline);
      window.removeEventListener('offline', onOffline);
    };
  }, []);

  return (
    <div className="min-h-screen flex flex-col bg-slate-50">
      <Navbar />
      {!isOnline && (
        <div
          role="status"
          className="bg-amber-100 border-b border-amber-300 text-amber-950 px-4 py-2 text-xs sm:text-sm font-medium flex items-center justify-center gap-2"
        >
          <WifiOff className="w-4 h-4 text-amber-800 shrink-0" aria-hidden="true" />
          <span>{t.offlineBanner}</span>
        </div>
      )}
      <main className="flex-1">
        <Routes>
          <Route path="/" element={<LandingPage />} />
          <Route path="/register" element={<RegisterPage />} />
          <Route path="/login" element={<LoginPage />} />
          <Route path="/forgot-password" element={<ForgotPasswordPage />} />
          <Route path="/reset-password" element={<ResetPasswordPage />} />
          <Route path="/verify-email" element={<VerifyEmailPage />} />
          <Route path="/message-intelligence" element={<MessageIntelligencePage />} />
          <Route path="/before-you-act" element={<BeforeYouActPage />} />
          <Route path="/url-checker" element={<UrlCheckerPage />} />
          <Route path="/analyzers" element={<AnalyzersHubPage />} />
          <Route path="/assistant" element={<AssistantPage />} />
          <Route path="/emergency" element={<EmergencyCenterPage />} />
          <Route path="/protection" element={<ProtectionEcosystemPage />} />
          <Route path="/analysis-result" element={<MessageIntelligencePage />} />

          <Route
            path="/dashboard"
            element={
              <ProtectedRoute>
                <DashboardPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/scam-journey"
            element={
              <ProtectedRoute>
                <ScamJourneyPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/history"
            element={
              <ProtectedRoute>
                <HistoryPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/history/:scanId"
            element={
              <ProtectedRoute>
                <AnalysisResultPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/profile"
            element={
              <ProtectedRoute>
                <ProfilePage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/settings"
            element={
              <ProtectedRoute>
                <SettingsPage />
              </ProtectedRoute>
            }
          />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </main>
      <footer className="bg-[#0B1220] text-slate-300 border-t border-slate-800 py-10">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 grid grid-cols-1 md:grid-cols-3 gap-8 text-xs">
          <div className="space-y-2">
            <div className="text-sm font-extrabold text-white">{t.footer.aboutTitle}</div>
            <p className="text-slate-400 leading-relaxed">{t.footer.aboutDesc}</p>
            <p className="text-slate-400">
              Support Contact: <span className="text-slate-200">support@scamshield.in</span>
            </p>
          </div>
          <div className="space-y-2">
            <div className="font-bold text-white uppercase tracking-wider">{t.footer.toolsTitle}</div>
            <ul className="space-y-1.5 text-slate-400">
              <li>
                <Link to="/message-intelligence" className="hover:text-blue-300">
                  {t.nav.messageSafety}
                </Link>
              </li>
              <li>
                <Link to="/before-you-act" className="hover:text-blue-300">
                  {t.nav.beforeYouAct}
                </Link>
              </li>
              <li>
                <Link to="/url-checker" className="hover:text-blue-300">
                  {t.nav.linkSafety}
                </Link>
              </li>
              <li>
                <Link to="/analyzers" className="hover:text-blue-300">
                  QR, Payment Receipt, Job &amp; Loan Protection
                </Link>
              </li>
              <li>
                <Link to="/assistant" className="hover:text-blue-300">
                  {t.nav.assistant}
                </Link>
              </li>
            </ul>
          </div>
          <div className="space-y-2">
            <div className="font-bold text-white uppercase tracking-wider">{t.footer.resourcesTitle}</div>
            <ul className="space-y-1.5 text-slate-400">
              <li>
                India Cyber Fraud Helpline: <strong className="text-white">1930</strong>
              </li>
              <li>
                <a href="https://cybercrime.gov.in/" target="_blank" rel="noreferrer" className="hover:text-blue-300">
                  cybercrime.gov.in (National Cyber Crime Portal)
                </a>
              </li>
              <li>
                <a href="https://sancharsaathi.gov.in/" target="_blank" rel="noreferrer" className="hover:text-blue-300">
                  sancharsaathi.gov.in (Chakshu &amp; Mobile Safety)
                </a>
              </li>
              <li className="pt-1 flex gap-3 text-slate-400">
                <a href="/#trust-privacy" className="hover:text-blue-300">Privacy &amp; Terms</a>
                <Link to="/emergency" className="hover:text-blue-300">Emergency Help</Link>
              </li>
            </ul>
            <p className="text-[11px] text-slate-400 pt-1 leading-relaxed">{t.footer.disclaimer}</p>
          </div>
        </div>
      </footer>
    </div>
  );
};

export const App: React.FC = () => {
  return (
    <AuthProvider>
      <LanguageProvider>
        <BrowserRouter>
          <AppRoutes />
        </BrowserRouter>
      </LanguageProvider>
    </AuthProvider>
  );
};

export default App;
