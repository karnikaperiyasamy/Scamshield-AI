import React, { createContext, useContext, useEffect, useState } from 'react';
import { TRANSLATIONS, type TranslationBundle, type UiLanguage } from '../i18n/translations';
import { useAuth } from './AuthContext';

interface LanguageContextValue {
  lang: UiLanguage;
  setLang: (next: UiLanguage) => void;
  t: TranslationBundle;
}

const STORAGE_KEY = 'safesphere_ui_lang';

const LanguageContext = createContext<LanguageContextValue | undefined>(undefined);

function isSupportedUiLang(val: string | undefined | null): val is UiLanguage {
  return val === 'en' || val === 'ta' || val === 'hi';
}

export const LanguageProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { user } = useAuth();
  const [lang, setLangState] = useState<UiLanguage>(() => {
    try {
      const saved = localStorage.getItem(STORAGE_KEY);
      return isSupportedUiLang(saved) ? saved : 'en';
    } catch {
      return 'en';
    }
  });

  useEffect(() => {
    if (isSupportedUiLang(user?.preferred_language)) {
      const stored = (() => {
        try {
          return localStorage.getItem(STORAGE_KEY);
        } catch {
          return null;
        }
      })();
      if (!stored) {
        setLangState(user.preferred_language);
      }
    }
  }, [user?.preferred_language]);

  const setLang = (next: UiLanguage) => {
    setLangState(next);
    try {
      localStorage.setItem(STORAGE_KEY, next);
    } catch {
      // Ignore storage failures
    }
  };

  return (
    <LanguageContext.Provider value={{ lang, setLang, t: TRANSLATIONS[lang] }}>
      {children}
    </LanguageContext.Provider>
  );
};

export function useLanguage(): LanguageContextValue {
  const ctx = useContext(LanguageContext);
  if (!ctx) {
    throw new Error('useLanguage must be used within LanguageProvider');
  }
  return ctx;
}
