import React from 'react';
import { AlertOctagon, AlertTriangle, ShieldCheck } from 'lucide-react';
import { useLanguage } from '../context/LanguageContext';
import type { RiskCategory } from '../types/api';

export const RiskBadge: React.FC<{ category: RiskCategory }> = ({ category }) => {
  const { t } = useLanguage();

  if (category === 'HIGH RISK') {
    return (
      <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs sm:text-sm font-bold bg-red-100 text-red-900 border border-red-300">
        <AlertOctagon className="w-4 h-4 text-red-700" aria-hidden="true" />
        <span>{t.risk.high}</span>
      </span>
    );
  }
  if (category === 'SUSPICIOUS INDICATORS FOUND') {
    return (
      <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs sm:text-sm font-bold bg-amber-100 text-amber-950 border border-amber-300">
        <AlertTriangle className="w-4 h-4 text-amber-700" aria-hidden="true" />
        <span>{t.risk.suspicious}</span>
      </span>
    );
  }
  return (
    <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs sm:text-sm font-bold bg-emerald-100 text-emerald-950 border border-emerald-300">
      <ShieldCheck className="w-4 h-4 text-emerald-700" aria-hidden="true" />
      <span>{t.risk.cautious}</span>
    </span>
  );
};
