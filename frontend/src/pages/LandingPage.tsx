import React from 'react';
import { Link } from 'react-router-dom';
import {
  ArrowRight,
  Bot,
  Briefcase,
  FileWarning,
  Globe2,
  HeartHandshake,
  Image as ImageIcon,
  Link2,
  LockKeyhole,
  MessageSquareWarning,
  PhoneCall,
  QrCode,
  ShieldAlert,
  ShieldCheck,
  ShieldQuestion,
  Wallet,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useLanguage } from '../context/LanguageContext';

const FEATURE_META = [
  { icon: MessageSquareWarning, to: '/message-intelligence' },
  { icon: Link2, to: '/url-checker' },
  { icon: QrCode, to: '/analyzers' },
  { icon: Wallet, to: '/before-you-act' },
  { icon: ImageIcon, to: '/analyzers' },
  { icon: Briefcase, to: '/analyzers' },
  { icon: FileWarning, to: '/analyzers' },
  { icon: PhoneCall, to: '/analyzers' },
  { icon: HeartHandshake, to: '/protection' },
  { icon: ShieldAlert, to: '/emergency' },
] as const;

export const LandingPage: React.FC = () => {
  const { isAuthenticated } = useAuth();
  const { t } = useLanguage();

  return (
    <div className="bg-slate-50">
      {/* Hero */}
      <section className="bg-[#0B1220] text-white py-14 sm:py-20 border-b border-slate-800">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-10 items-center">
            <div className="lg:col-span-7 space-y-6">
              <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-blue-950 border border-blue-800 text-blue-200 text-xs font-semibold">
                <ShieldCheck className="w-4 h-4 text-blue-400" aria-hidden="true" />
                <span>{t.hero.badge}</span>
              </div>
              <h1
                id="main-content"
                tabIndex={-1}
                className="text-3xl sm:text-5xl font-extrabold tracking-tight leading-tight text-white"
              >
                {t.hero.headline}
              </h1>
              <p className="text-base sm:text-lg text-slate-300 leading-relaxed max-w-2xl">
                {t.hero.description}
              </p>
              <div className="flex flex-wrap gap-3 pt-1">
                <Link
                  to="/message-intelligence"
                  className="inline-flex items-center gap-2 px-5 py-3.5 rounded-xl bg-blue-700 hover:bg-blue-600 text-white font-bold text-sm sm:text-base shadow-sm"
                >
                  <span>{t.hero.primaryCta}</span>
                  <ArrowRight className="w-4 h-4" aria-hidden="true" />
                </Link>
                <a
                  href="#features"
                  className="inline-flex items-center gap-2 px-5 py-3.5 rounded-xl bg-slate-900 hover:bg-slate-800 text-slate-100 font-semibold text-sm sm:text-base border border-slate-700"
                >
                  <span>{t.hero.secondaryCta}</span>
                </a>
                {!isAuthenticated && (
                  <Link
                    to="/register"
                    className="inline-flex items-center gap-2 px-5 py-3.5 rounded-xl bg-transparent hover:bg-slate-800/60 text-slate-200 font-semibold text-sm sm:text-base border border-slate-700"
                  >
                    <span>{t.nav.createAccount}</span>
                  </Link>
                )}
              </div>
            </div>

            <div className="lg:col-span-5 bg-slate-900 rounded-2xl border border-slate-800 p-6 space-y-3 shadow-lg">
              <h2 className="text-xs font-bold uppercase tracking-wider text-blue-300">
                {t.hero.workflowHeading}
              </h2>
              <Link
                to="/before-you-act"
                className="block p-4 rounded-xl bg-[#0B1220] border border-slate-800 hover:border-blue-600 transition-colors"
              >
                <div className="flex items-center gap-2 text-sm font-bold text-white">
                  <ShieldQuestion className="w-4 h-4 text-blue-400" aria-hidden="true" />
                  <span>{t.hero.wf1Title}</span>
                </div>
                <p className="text-xs text-slate-400 mt-1">{t.hero.wf1Desc}</p>
              </Link>

              <Link
                to="/assistant"
                className="block p-4 rounded-xl bg-[#0B1220] border border-slate-800 hover:border-blue-600 transition-colors"
              >
                <div className="flex items-center gap-2 text-sm font-bold text-white">
                  <Bot className="w-4 h-4 text-emerald-400" aria-hidden="true" />
                  <span>{t.hero.wf2Title}</span>
                </div>
                <p className="text-xs text-slate-400 mt-1">{t.hero.wf2Desc}</p>
              </Link>

              <Link
                to="/emergency"
                className="block p-4 rounded-xl bg-[#0B1220] border border-slate-800 hover:border-red-500 transition-colors"
              >
                <div className="flex items-center gap-2 text-sm font-bold text-white">
                  <PhoneCall className="w-4 h-4 text-red-400" aria-hidden="true" />
                  <span>{t.hero.wf3Title}</span>
                </div>
                <p className="text-xs text-slate-400 mt-1">{t.hero.wf3Desc}</p>
              </Link>
            </div>
          </div>
        </div>
      </section>

      {/* Product Features */}
      <section id="features" className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-14 space-y-12">
        <div>
          <div className="text-xs font-bold uppercase tracking-wider text-blue-700 mb-1">
            {t.landing.suiteEyebrow}
          </div>
          <h2 className="text-2xl font-extrabold text-slate-900">{t.landing.suiteTitle}</h2>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4 mt-6">
            {t.landing.features.map((feat, idx) => {
              const meta = FEATURE_META[idx] || FEATURE_META[0];
              const Icon = meta.icon;
              return (
                <Link
                  key={feat.title}
                  to={meta.to}
                  className="bg-white rounded-2xl border border-slate-200 p-5 shadow-xs hover:border-blue-500 transition-colors flex flex-col justify-between"
                >
                  <div>
                    <div className="w-9 h-9 rounded-xl bg-blue-50 text-blue-700 flex items-center justify-center mb-3">
                      <Icon className="w-4 h-4" aria-hidden="true" />
                    </div>
                    <h3 className="text-sm font-bold text-slate-900">{feat.title}</h3>
                    <p className="mt-1.5 text-xs text-slate-600 leading-relaxed">{feat.desc}</p>
                  </div>
                  <span className="mt-3 text-xs font-semibold text-blue-700">{t.landing.openTool}</span>
                </Link>
              );
            })}
          </div>
        </div>

        {/* How It Helps */}
        <div className="bg-white rounded-2xl border border-slate-200 p-6 sm:p-8 shadow-xs">
          <h2 className="text-xl font-extrabold text-slate-900 mb-4">{t.landing.howTitle}</h2>
          <div className="grid grid-cols-1 md:grid-cols-5 gap-4 text-xs sm:text-sm text-slate-700">
            {t.landing.howSteps.map((step) => (
              <div key={step.title} className="p-4 rounded-xl bg-slate-50 border border-slate-200">
                <strong className="block text-slate-900 mb-1">{step.title}</strong>
                {step.desc}
              </div>
            ))}
          </div>
        </div>

        {/* Trust & Privacy Section */}
        <div id="trust-privacy" className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
          {t.landing.trustCards.map((item, idx) => (
            <div key={item.title} className="bg-white rounded-2xl border border-slate-200 p-5 shadow-xs">
              <div className="w-8 h-8 rounded-lg bg-slate-100 text-slate-800 flex items-center justify-center mb-3">
                {idx === 2 ? (
                  <Globe2 className="w-4 h-4 text-blue-700" aria-hidden="true" />
                ) : (
                  <LockKeyhole className="w-4 h-4 text-blue-700" aria-hidden="true" />
                )}
              </div>
              <h3 className="text-sm font-bold text-slate-900">{item.title}</h3>
              <p className="mt-1.5 text-xs text-slate-600 leading-relaxed">{item.desc}</p>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
};
