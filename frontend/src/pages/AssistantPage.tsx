import React, { useState } from 'react';
import { Bot, PhoneCall, Send, ShieldAlert, Sparkles } from 'lucide-react';
import { useLanguage } from '../context/LanguageContext';
import { getAccessToken } from '../services/apiClient';

interface AssistantTurn {
  question: string;
  answer: string;
  key_takeaways: string[];
  suggested_actions: string[];
  uncertainty_note: string;
  analysis_method: string;
}

export const AssistantPage: React.FC = () => {
  const { lang, t } = useLanguage();
  const [question, setQuestion] = useState('');
  const [turns, setTurns] = useState<AssistantTurn[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const askQuestion = async (rawPrompt: string) => {
    const trimmed = rawPrompt.trim();
    if (trimmed.length < 3) {
      setError('Please enter at least 3 characters.');
      return;
    }
    setError(null);
    setLoading(true);
    try {
      const token = getAccessToken();
      const res = await fetch('/api/v1/assistant/ask', {
        method: 'POST',
        credentials: 'include',
        headers: {
          'Content-Type': 'application/json',
          ...(token ? { Authorization: `Bearer ${token}` } : {}),
        },
        body: JSON.stringify({ question: trimmed, language: lang }),
      });
      const data = await res.json();
      if (!res.ok) {
        throw new Error(data.detail || 'Unable to reach the assistant right now.');
      }
      setTurns((prev) => [{ question: trimmed, ...data }, ...prev]);
      setQuestion('');
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : 'Network unavailable. Review Emergency Help for cached 1930 guidance.'
      );
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="max-w-5xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 id="main-content" tabIndex={-1} className="text-2xl sm:text-3xl font-extrabold text-slate-900 flex items-center gap-2.5">
            <Bot className="w-7 h-7 text-blue-700" aria-hidden="true" />
            <span>{t.assistant.title}</span>
          </h1>
          <p className="text-sm text-slate-600 mt-1">{t.assistant.subtitle}</p>
        </div>

        <div className="rounded-xl bg-[#0B1220] text-slate-100 px-4 py-2.5 text-xs flex items-center gap-2 border border-slate-800">
          <PhoneCall className="w-4 h-4 text-red-400" aria-hidden="true" />
          <span>India Cyber Helpline: <strong>1930</strong> · cybercrime.gov.in</span>
        </div>
      </div>

      {/* Starter questions */}
      <div className="bg-white rounded-2xl border border-slate-200 p-4 sm:p-5 shadow-xs space-y-3">
        <div className="text-xs font-bold uppercase tracking-wide text-slate-600 flex items-center gap-1.5">
          <Sparkles className="w-3.5 h-3.5 text-blue-700" aria-hidden="true" />
          <span>{t.assistant.commonHeading}</span>
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
          {t.assistant.starterPrompts.map((prompt) => (
            <button
              key={prompt}
              type="button"
              onClick={() => askQuestion(prompt)}
              disabled={loading}
              className="text-left text-xs text-slate-700 bg-slate-50 hover:bg-blue-50 hover:text-blue-900 border border-slate-200 rounded-xl p-3 transition-colors cursor-pointer disabled:opacity-60"
            >
              {prompt}
            </button>
          ))}
        </div>

        <form
          onSubmit={(e) => {
            e.preventDefault();
            askQuestion(question);
          }}
          className="space-y-3 pt-2"
        >
          <label htmlFor="assistant-question" className="block text-sm font-bold text-slate-800">
            {t.assistant.askLabel}
          </label>
          <textarea
            id="assistant-question"
            rows={3}
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            placeholder={t.assistant.placeholder}
            className="w-full rounded-xl border border-slate-300 bg-white p-3.5 text-sm text-slate-900"
          />
          {error && (
            <p role="alert" className="text-xs font-semibold text-red-700 bg-red-50 border border-red-200 rounded-xl p-2.5">
              {error}
            </p>
          )}
          <button
            type="submit"
            disabled={loading}
            className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-blue-700 hover:bg-blue-800 text-white text-sm font-semibold cursor-pointer disabled:opacity-60"
          >
            <Send className="w-4 h-4" aria-hidden="true" />
            <span>{loading ? t.assistant.askingBtn : t.assistant.askBtn}</span>
          </button>
        </form>
      </div>

      {/* Responses */}
      {turns.length === 0 ? (
        <div className="bg-white rounded-2xl border border-slate-200 p-8 text-center text-sm text-slate-600">
          {t.assistant.emptyState}
        </div>
      ) : (
        <div className="space-y-4">
          {turns.map((turn, idx) => (
            <article key={idx} className="bg-white rounded-2xl border border-slate-200 shadow-xs p-5 sm:p-6 space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 pb-3">
                <h2 className="text-sm font-bold text-slate-900">“{turn.question}”</h2>
                <span className="text-xs px-2.5 py-1 rounded-full bg-blue-50 text-blue-800 font-semibold">
                  {turn.analysis_method === 'ai-assisted' ? 'Contextual AI Safety Guidance' : 'Rule-Based Safety Guidance'}
                </span>
              </div>

              <p className="text-sm text-slate-800 leading-relaxed whitespace-pre-line">{turn.answer}</p>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {turn.key_takeaways.length > 0 && (
                  <div className="rounded-xl bg-amber-50/70 border border-amber-200 p-4">
                    <h3 className="text-xs font-bold uppercase text-amber-950 mb-1.5">{t.assistant.risksTitle}</h3>
                    <ul className="list-disc pl-4 space-y-1 text-xs sm:text-sm text-slate-800">
                      {turn.key_takeaways.map((k, i) => (
                        <li key={i}>{k}</li>
                      ))}
                    </ul>
                  </div>
                )}
                {turn.suggested_actions.length > 0 && (
                  <div className="rounded-xl bg-emerald-50/70 border border-emerald-200 p-4">
                    <h3 className="text-xs font-bold uppercase text-emerald-950 mb-1.5">{t.assistant.actionsTitle}</h3>
                    <ul className="list-disc pl-4 space-y-1 text-xs sm:text-sm text-slate-800">
                      {turn.suggested_actions.map((a, i) => (
                        <li key={i}>{a}</li>
                      ))}
                    </ul>
                  </div>
                )}
              </div>

              <div className="rounded-xl bg-[#0B1220] text-slate-200 p-3.5 text-xs flex items-start gap-2">
                <ShieldAlert className="w-4 h-4 text-amber-400 shrink-0 mt-0.5" aria-hidden="true" />
                <span>{turn.uncertainty_note}</span>
              </div>
            </article>
          ))}
        </div>
      )}
    </div>
  );
};
