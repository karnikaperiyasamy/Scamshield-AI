import React, { useState } from 'react';
import { Link, NavLink, useNavigate } from 'react-router-dom';
import { Globe, LogOut, Menu, User as UserIcon, X } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useLanguage } from '../context/LanguageContext';
import type { UiLanguage } from '../i18n/translations';

export const Navbar: React.FC = () => {
  const { user, isAuthenticated, logout } = useAuth();
  const { lang, setLang, t } = useLanguage();
  const navigate = useNavigate();
  const [mobileOpen, setMobileOpen] = useState(false);

  const handleLogout = async () => {
    await logout();
    setMobileOpen(false);
    navigate('/');
  };

  const navLinkClass = ({ isActive }: { isActive: boolean }) =>
    `px-2.5 py-1.5 rounded-lg text-sm font-medium whitespace-nowrap transition-colors ${
      isActive
        ? 'bg-blue-600 text-white'
        : 'text-slate-300 hover:bg-slate-800 hover:text-white'
    }`;

  return (
    <header className="bg-[#0B1220] text-white border-b border-slate-800 sticky top-0 z-40">
      <a href="#main-content" className="skip-link visually-hidden">
        Skip to main content
      </a>
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex items-center justify-between h-16 gap-3">
          <Link
            to="/"
            className="flex items-center gap-2.5 text-white font-bold tracking-tight shrink-0"
          >
            <span className="inline-flex items-center justify-center w-9 h-9 rounded-lg bg-slate-900 border border-slate-700/80 shadow-xs overflow-hidden">
              <img src="/safesphere-logo.svg" alt="" className="w-8 h-8" aria-hidden="true" />
            </span>
            <span className="flex flex-col leading-tight">
              <span className="text-base font-extrabold tracking-tight">{t.brandName}</span>
              <span className="text-[11px] font-medium text-blue-300">
                Think Smart. Stay Safe.
              </span>
            </span>
          </Link>

          <nav aria-label="Primary" className="hidden lg:flex items-center gap-1 overflow-x-auto">
            <NavLink to="/" end className={navLinkClass}>
              {t.nav.home}
            </NavLink>
            <NavLink to="/message-intelligence" className={navLinkClass}>
              {t.nav.messageSafety}
            </NavLink>
            <NavLink to="/before-you-act" className={navLinkClass}>
              {t.nav.beforeYouAct}
            </NavLink>
            <NavLink to="/url-checker" className={navLinkClass}>
              {t.nav.linkSafety}
            </NavLink>
            <NavLink to="/analyzers" className={navLinkClass}>
              {t.nav.moreTools}
            </NavLink>
            <NavLink to="/assistant" className={navLinkClass}>
              {t.nav.assistant}
            </NavLink>
            <NavLink to="/emergency" className={navLinkClass}>
              {t.nav.emergency}
            </NavLink>
            <NavLink to="/protection" className={navLinkClass}>
              {t.nav.safetyCenter}
            </NavLink>
            {isAuthenticated && (
              <>
                <NavLink to="/dashboard" className={navLinkClass}>
                  {t.nav.dashboard}
                </NavLink>
                <NavLink to="/scam-journey" className={navLinkClass}>
                  {t.nav.scamJourney}
                </NavLink>
                <NavLink to="/history" className={navLinkClass}>
                  {t.nav.history}
                </NavLink>
              </>
            )}
          </nav>

          <div className="hidden lg:flex items-center gap-2 shrink-0">
            <div className="inline-flex items-center gap-1 bg-slate-900 border border-slate-700 rounded-lg px-2 py-1">
              <Globe className="w-3.5 h-3.5 text-blue-300" aria-hidden="true" />
              <select
                aria-label="Interface language"
                value={lang}
                onChange={(e) => setLang(e.target.value as UiLanguage)}
                className="bg-transparent text-xs text-slate-200 font-medium focus:outline-none cursor-pointer"
              >
                <option value="en" className="bg-slate-900 text-white">English</option>
                <option value="ta" className="bg-slate-900 text-white">தமிழ்</option>
                <option value="hi" className="bg-slate-900 text-white">हिन्दी</option>
              </select>
            </div>

            {isAuthenticated && user ? (
              <>
                <Link
                  to="/profile"
                  className="inline-flex items-center gap-1.5 text-xs bg-slate-900 hover:bg-slate-800 border border-slate-700 px-3 py-1.5 rounded-full text-slate-100"
                >
                  <UserIcon className="w-3.5 h-3.5 text-blue-400" aria-hidden="true" />
                  <span className="max-w-[120px] truncate">{user.full_name}</span>
                  {!user.is_email_verified && (
                    <span className="text-amber-300 font-semibold">(Unverified)</span>
                  )}
                </Link>
                <Link
                  to="/settings"
                  className="px-2.5 py-1.5 rounded-lg text-xs font-medium text-slate-300 hover:bg-slate-800 hover:text-white"
                >
                  {t.nav.settings}
                </Link>
                <button
                  type="button"
                  onClick={handleLogout}
                  className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold bg-slate-800 hover:bg-slate-700 text-slate-100 border border-slate-700 cursor-pointer"
                >
                  <LogOut className="w-3.5 h-3.5" aria-hidden="true" />
                  <span>{t.nav.logout}</span>
                </button>
              </>
            ) : (
              <>
                <Link
                  to="/login"
                  className="px-3 py-1.5 rounded-lg text-sm font-medium text-slate-200 hover:bg-slate-800"
                >
                  {t.nav.login}
                </Link>
                <Link
                  to="/register"
                  className="px-3.5 py-1.5 rounded-lg text-sm font-semibold bg-blue-700 hover:bg-blue-600 text-white"
                >
                  {t.nav.createAccount}
                </Link>
              </>
            )}
          </div>

          <button
            type="button"
            aria-label={mobileOpen ? 'Close navigation menu' : 'Open navigation menu'}
            aria-expanded={mobileOpen}
            onClick={() => setMobileOpen((prev) => !prev)}
            className="lg:hidden p-2 rounded-lg text-slate-200 hover:bg-slate-800"
          >
            {mobileOpen ? <X className="w-6 h-6" /> : <Menu className="w-6 h-6" />}
          </button>
        </div>

        {mobileOpen && (
          <nav
            aria-label="Mobile navigation"
            className="lg:hidden pb-4 pt-2 border-t border-slate-800 flex flex-col gap-1.5"
          >
            <div className="px-2 pb-2 flex items-center justify-between">
              <span className="text-xs text-slate-400">Language</span>
              <select
                aria-label="Mobile interface language"
                value={lang}
                onChange={(e) => setLang(e.target.value as UiLanguage)}
                className="bg-slate-900 border border-slate-700 rounded-lg px-2 py-1 text-xs text-white"
              >
                <option value="en">English</option>
                <option value="ta">தமிழ்</option>
                <option value="hi">हिन्दी</option>
              </select>
            </div>
            <NavLink to="/" end className={navLinkClass} onClick={() => setMobileOpen(false)}>
              {t.nav.home}
            </NavLink>
            <NavLink to="/message-intelligence" className={navLinkClass} onClick={() => setMobileOpen(false)}>
              {t.nav.messageSafety}
            </NavLink>
            <NavLink to="/before-you-act" className={navLinkClass} onClick={() => setMobileOpen(false)}>
              {t.nav.beforeYouAct}
            </NavLink>
            <NavLink to="/url-checker" className={navLinkClass} onClick={() => setMobileOpen(false)}>
              {t.nav.linkSafety}
            </NavLink>
            <NavLink to="/analyzers" className={navLinkClass} onClick={() => setMobileOpen(false)}>
              {t.nav.moreTools}
            </NavLink>
            <NavLink to="/assistant" className={navLinkClass} onClick={() => setMobileOpen(false)}>
              {t.nav.assistant}
            </NavLink>
            <NavLink to="/emergency" className={navLinkClass} onClick={() => setMobileOpen(false)}>
              {t.nav.emergency}
            </NavLink>
            <NavLink to="/protection" className={navLinkClass} onClick={() => setMobileOpen(false)}>
              {t.nav.safetyCenter}
            </NavLink>
            {isAuthenticated ? (
              <>
                <NavLink to="/dashboard" className={navLinkClass} onClick={() => setMobileOpen(false)}>
                  {t.nav.dashboard}
                </NavLink>
                <NavLink to="/scam-journey" className={navLinkClass} onClick={() => setMobileOpen(false)}>
                  {t.nav.scamJourney}
                </NavLink>
                <NavLink to="/history" className={navLinkClass} onClick={() => setMobileOpen(false)}>
                  {t.nav.history}
                </NavLink>
                <NavLink to="/profile" className={navLinkClass} onClick={() => setMobileOpen(false)}>
                  {user?.full_name || 'Profile'}
                </NavLink>
                <NavLink to="/settings" className={navLinkClass} onClick={() => setMobileOpen(false)}>
                  {t.nav.settings}
                </NavLink>
                <button
                  type="button"
                  onClick={handleLogout}
                  className="text-left px-3 py-2 rounded-lg text-sm font-medium text-red-300 hover:bg-slate-800"
                >
                  {t.nav.logout}
                </button>
              </>
            ) : (
              <>
                <NavLink to="/login" className={navLinkClass} onClick={() => setMobileOpen(false)}>
                  {t.nav.login}
                </NavLink>
                <NavLink to="/register" className={navLinkClass} onClick={() => setMobileOpen(false)}>
                  {t.nav.createAccount}
                </NavLink>
              </>
            )}
          </nav>
        )}
      </div>
    </header>
  );
};
