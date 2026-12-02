import React, { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Search, Trash2 } from 'lucide-react';
import { RiskBadge } from '../components/RiskBadge';
import { useLanguage } from '../context/LanguageContext';
import { ApiError, messageApi } from '../services/apiClient';
import type { ScanHistoryItem } from '../types/api';

export const HistoryPage: React.FC = () => {
  const { t } = useLanguage();
  const [items, setItems] = useState<ScanHistoryItem[]>([]);
  const [total, setTotal] = useState(0);
  const [search, setSearch] = useState('');
  const [riskFilter, setRiskFilter] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [statusMsg, setStatusMsg] = useState<string | null>(null);

  const loadHistory = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await messageApi.listHistory({
        limit: 50,
        offset: 0,
        search: search.trim() || undefined,
        risk_category: riskFilter || undefined,
      });
      setItems(res.items);
      setTotal(res.total);
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : 'Failed to load scan history.');
    } finally {
      setLoading(false);
    }
  }, [search, riskFilter]);

  useEffect(() => {
    loadHistory();
  }, [loadHistory]);

  const handleDeleteOne = async (id: string) => {
    try {
      await messageApi.deleteScan(id);
      setStatusMsg('Scan deleted.');
      await loadHistory();
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : 'Unable to delete scan.');
    }
  };

  const handleClearAll = async () => {
    if (!window.confirm('Delete all saved scan history from your account? This cannot be undone.')) {
      return;
    }
    try {
      const res = await messageApi.clearHistory();
      setStatusMsg(res.message);
      await loadHistory();
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : 'Unable to clear history.');
    }
  };

  return (
    <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 id="main-content" tabIndex={-1} className="text-2xl sm:text-3xl font-extrabold text-slate-900">
            {t.auth.historyTitle}
          </h1>
          <p className="text-sm text-slate-600 mt-1">
            Private account history stored securely ({total} total record{total === 1 ? '' : 's'}).
          </p>
        </div>

        {items.length > 0 && (
          <button
            type="button"
            onClick={handleClearAll}
            className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-red-50 hover:bg-red-100 text-red-800 border border-red-300 text-xs font-semibold cursor-pointer"
          >
            <Trash2 className="w-4 h-4" aria-hidden="true" />
            <span>Clear All History</span>
          </button>
        )}
      </div>

      <search>
        <form
          onSubmit={(e) => {
            e.preventDefault();
            loadHistory();
          }}
          className="bg-white rounded-2xl border border-slate-200 p-4 flex flex-wrap gap-3 items-end"
        >
          <div className="flex-1 min-w-[200px]">
            <label htmlFor="history-search" className="block text-xs font-bold text-slate-700 mb-1">
              Search messages or explanations
            </label>
            <div className="relative">
              <Search className="w-4 h-4 text-slate-400 absolute left-3 top-3" aria-hidden="true" />
              <input
                id="history-search"
                type="search"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Search keyword, sender, or phrase..."
                className="w-full min-h-[42px] pl-9 pr-3 py-2 rounded-xl border border-slate-300 text-sm"
              />
            </div>
          </div>

          <div className="w-full sm:w-64">
            <label htmlFor="history-risk-filter" className="block text-xs font-bold text-slate-700 mb-1">
              Risk Category
            </label>
            <select
              id="history-risk-filter"
              value={riskFilter}
              onChange={(e) => setRiskFilter(e.target.value)}
              className="w-full min-h-[42px] rounded-xl border border-slate-300 px-3 py-2 text-sm bg-white"
            >
              <option value="">All Risk Categories</option>
              <option value="HIGH RISK">HIGH RISK</option>
              <option value="SUSPICIOUS INDICATORS FOUND">SUSPICIOUS INDICATORS FOUND</option>
              <option value="NO KNOWN RED FLAGS YET — STAY CAUTIOUS">
                NO KNOWN RED FLAGS YET — STAY CAUTIOUS
              </option>
            </select>
          </div>

          <button
            type="submit"
            className="min-h-[42px] px-4 py-2 rounded-xl bg-slate-900 hover:bg-slate-800 text-white text-sm font-semibold cursor-pointer"
          >
            Apply Filters
          </button>
        </form>
      </search>

      {statusMsg && (
        <p role="status" className="rounded-xl bg-emerald-50 border border-emerald-300 p-3 text-sm font-medium text-emerald-900">
          {statusMsg}
        </p>
      )}
      {error && (
        <p role="alert" className="rounded-xl bg-red-50 border border-red-300 p-3 text-sm font-medium text-red-900">
          {error}
        </p>
      )}

      {loading ? (
        <div className="bg-white rounded-2xl border border-slate-200 p-8 text-center text-sm text-slate-600">
          Loading saved scans…
        </div>
      ) : items.length === 0 ? (
        <div className="bg-white rounded-2xl border border-slate-200 p-10 text-center space-y-2">
          <p className="text-sm text-slate-600">No matching saved scans found.</p>
          <Link
            to="/message-intelligence"
            className="inline-block text-sm font-semibold text-blue-700 hover:underline"
          >
            Analyze a message →
          </Link>
        </div>
      ) : (
        <div className="space-y-3">
          {items.map((item) => (
            <article
              key={item.id}
              className="bg-white rounded-2xl border border-slate-200 p-4 sm:p-5 shadow-xs flex flex-wrap items-start justify-between gap-4"
            >
              <div className="space-y-1.5 flex-1 min-w-[240px]">
                <div className="flex flex-wrap items-center gap-2">
                  <RiskBadge category={item.risk_category} />
                  <span className="text-xs font-semibold text-slate-700">
                    Score {item.risk_score}/100
                  </span>
                  <span className="text-xs text-slate-500">
                    {item.message_category} • {item.detected_language} •{' '}
                    {new Date(item.created_at).toLocaleString()}
                  </span>
                </div>
                <p className="text-sm text-slate-900 line-clamp-2">{item.original_message}</p>
                <p className="text-xs text-slate-600 line-clamp-2">{item.explanation}</p>
              </div>
              <div className="flex items-center gap-2 shrink-0">
                <Link
                  to={`/history/${item.id}`}
                  className="px-3.5 py-2 rounded-lg bg-blue-700 hover:bg-blue-800 text-white text-xs font-semibold"
                >
                  Open Report
                </Link>
                <button
                  type="button"
                  aria-label={`Delete scan from ${new Date(item.created_at).toLocaleString()}`}
                  onClick={() => handleDeleteOne(item.id)}
                  className="px-3 py-2 rounded-lg bg-red-50 hover:bg-red-100 text-red-800 border border-red-200 text-xs font-semibold cursor-pointer"
                >
                  Delete
                </button>
              </div>
            </article>
          ))}
        </div>
      )}
    </div>
  );
};
