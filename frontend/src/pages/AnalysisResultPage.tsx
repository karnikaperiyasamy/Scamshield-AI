import React, { useEffect, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { ArrowLeft } from 'lucide-react';
import { AnalysisReportCard } from '../components/AnalysisReportCard';
import { useAuth } from '../context/AuthContext';
import { ApiError, messageApi } from '../services/apiClient';
import type { MessageAnalysisResponse } from '../types/api';

export const AnalysisResultPage: React.FC = () => {
  const { scanId } = useParams<{ scanId: string }>();
  const { isAuthenticated } = useAuth();
  const navigate = useNavigate();

  const [report, setReport] = useState<MessageAnalysisResponse | null>(null);
  const [originalMessage, setOriginalMessage] = useState('');
  const [loading, setLoading] = useState(Boolean(scanId));
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!scanId) return;
    let active = true;
    (async () => {
      try {
        const item = await messageApi.getHistoryItem(scanId);
        if (!active) return;
        setOriginalMessage(item.original_message);
        setReport({
          scan_id: item.id,
          saved_to_history: true,
          message_category: item.message_category,
          requested_language: item.requested_language,
          detected_language: item.detected_language,
          sender_information: item.sender_information,
          risk_category: item.risk_category,
          risk_score: item.risk_score,
          confidence: item.confidence,
          evidence_strength: item.evidence_strength as MessageAnalysisResponse['evidence_strength'],
          detected_indicators: item.detected_indicators,
          highlighted_phrases: item.highlighted_phrases,
          explanation: item.explanation,
          sender_warnings: [],
          url_warnings: [],
          recommendations: item.recommendations,
          limitations: item.limitations,
          analysis_method: item.analysis_method,
          detection_engine_version: item.detection_engine_version,
          ai_provider_status: item.analysis_method === 'ai-assisted' ? 'ai_active' : 'rule-based',
          analyzed_at: item.created_at,
        });
      } catch (err) {
        if (active) {
          setError(err instanceof ApiError ? err.detail : 'Unable to load scan report.');
        }
      } finally {
        if (active) setLoading(false);
      }
    })();
    return () => {
      active = false;
    };
  }, [scanId]);

  const handleDelete = async (id: string) => {
    await messageApi.deleteScan(id);
    navigate('/history');
  };

  return (
    <div className="max-w-5xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-5">
      <div className="flex items-center justify-between">
        <Link
          to="/history"
          className="inline-flex items-center gap-1.5 text-sm font-semibold text-blue-700 hover:underline"
        >
          <ArrowLeft className="w-4 h-4" aria-hidden="true" />
          <span>Back to Scan History</span>
        </Link>
      </div>

      <h1 id="main-content" tabIndex={-1} className="text-2xl font-bold text-slate-900">
        Saved Analysis Report
      </h1>

      {loading && (
        <div role="status" className="p-8 text-center text-sm text-slate-600 bg-white rounded-2xl border border-slate-200">
          Loading scan report…
        </div>
      )}

      {error && (
        <div role="alert" className="p-4 rounded-xl bg-red-50 border border-red-300 text-sm text-red-900 font-medium">
          {error}
        </div>
      )}

      {report && (
        <AnalysisReportCard
          report={report}
          originalMessage={originalMessage}
          isAuthenticated={isAuthenticated}
          onAnalyzeAnother={() => navigate('/message-intelligence')}
          onDeleteScan={handleDelete}
        />
      )}
    </div>
  );
};
