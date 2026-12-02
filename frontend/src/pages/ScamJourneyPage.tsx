import React, { useCallback, useEffect, useState } from 'react';
import { GitFork, Plus, ShieldAlert, Trash2 } from 'lucide-react';
import { useLanguage } from '../context/LanguageContext';
import { ApiError, scamJourneyApi } from '../services/apiClient';
import type { IncidentDetailResponse, IncidentSummary } from '../types/api';
import { CampaignAndThreatPanel } from '../components/extensions/CampaignAndThreatPanel';

const INCIDENT_STATUSES = [
  'NEW',
  'ACTION_REQUIRED',
  'REPORTED',
  'FOLLOW_UP',
  'RESOLVED',
  'CLOSED',
] as const;

export const ScamJourneyPage: React.FC = () => {
  const { t } = useLanguage();
  const [incidents, setIncidents] = useState<IncidentSummary[]>([]);
  const [selected, setSelected] = useState<IncidentDetailResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [newTitle, setNewTitle] = useState('');
  const [newCategory, setNewCategory] = useState('Bank Impersonation');
  const [newDesc, setNewDesc] = useState('');
  const [creating, setCreating] = useState(false);

  const [evType, setEvType] = useState('message_scan');
  const [evLabel, setEvLabel] = useState('');
  const [evValue, setEvValue] = useState('');
  const [addingEv, setAddingEv] = useState(false);

  const loadIncidents = useCallback(async () => {
    setLoading(true);
    try {
      const list = await scamJourneyApi.listIncidents();
      setIncidents(list);
      if (list.length > 0 && !selected) {
        const detail = await scamJourneyApi.getIncident(list[0].id);
        setSelected(detail);
      }
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : 'Unable to load incidents.');
    } finally {
      setLoading(false);
    }
  }, [selected]);

  useEffect(() => {
    loadIncidents();
  }, [loadIncidents]);

  const handleCreateIncident = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    if (newTitle.trim().length < 3 || newDesc.trim().length < 5) {
      setError('Enter an incident title and description.');
      return;
    }
    setCreating(true);
    try {
      const created = await scamJourneyApi.createIncident({
        title: newTitle.trim(),
        suspected_category: newCategory,
        description: newDesc.trim(),
      });
      setSelected(created);
      setIncidents((prev) => [created.incident, ...prev]);
      setNewTitle('');
      setNewDesc('');
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : 'Could not create incident.');
    } finally {
      setCreating(false);
    }
  };

  const handleSelectIncident = async (id: string) => {
    setError(null);
    try {
      const detail = await scamJourneyApi.getIncident(id);
      setSelected(detail);
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : 'Could not load incident detail.');
    }
  };

  const handleAddEvidence = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selected) return;
    if (!evLabel.trim() || !evValue.trim()) {
      setError('Provide both an evidence label and value.');
      return;
    }
    setAddingEv(true);
    setError(null);
    try {
      const updated = await scamJourneyApi.addEvidence(selected.incident.id, {
        evidence_type: evType,
        label: evLabel.trim(),
        raw_value: evValue.trim(),
      });
      setSelected(updated);
      setEvLabel('');
      setEvValue('');
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : 'Could not add evidence.');
    } finally {
      setAddingEv(false);
    }
  };

  const handleStatusChange = async (status: string) => {
    if (!selected) return;
    try {
      const updated = await scamJourneyApi.updateIncident(selected.incident.id, { status });
      setSelected(updated);
      setIncidents((prev) =>
        prev.map((inc) => (inc.id === updated.incident.id ? updated.incident : inc))
      );
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : 'Failed to update status.');
    }
  };

  const handleDeleteIncident = async (id: string) => {
    try {
      await scamJourneyApi.deleteIncident(id);
      const next = incidents.filter((i) => i.id !== id);
      setIncidents(next);
      setSelected(next.length > 0 ? await scamJourneyApi.getIncident(next[0].id) : null);
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : 'Failed to delete incident.');
    }
  };

  // Compute deterministic circular SVG layout strictly from actual stored nodes
  const nodes = selected?.graph_nodes || [];
  const edges = selected?.graph_edges || [];
  const coords = new Map<string, { x: number; y: number }>();
  const cx = 240;
  const cy = 145;
  const radius = nodes.length > 1 ? 100 : 0;
  nodes.forEach((node, idx) => {
    const angle = (2 * Math.PI * idx) / Math.max(1, nodes.length);
    coords.set(node.id, {
      x: cx + radius * Math.cos(angle),
      y: cy + radius * Math.sin(angle),
    });
  });

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-6">
      <div>
        <h1 id="main-content" tabIndex={-1} className="text-2xl sm:text-3xl font-extrabold text-slate-900 flex items-center gap-2.5">
          <GitFork className="w-7 h-7 text-blue-700" aria-hidden="true" />
          <span>{t.auth.journeyTitle}</span>
        </h1>
        <p className="text-sm text-slate-600 mt-1">
          Group suspicious messages, links, phone numbers, and payments into an incident to uncover
          explainable indicator connections and timelines.
        </p>
      </div>

      {error && (
        <p role="alert" className="rounded-xl bg-red-50 border border-red-300 p-3 text-sm font-medium text-red-900">
          {error}
        </p>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 items-start">
        {/* Left column: Create + List */}
        <div className="space-y-5">
          <form onSubmit={handleCreateIncident} className="bg-white rounded-2xl border border-slate-200 p-5 shadow-xs space-y-3">
            <h2 className="text-sm font-bold text-slate-900 flex items-center gap-1.5">
              <Plus className="w-4 h-4 text-blue-700" aria-hidden="true" />
              <span>Create Fraud Incident</span>
            </h2>
            <div>
              <label htmlFor="inc-title" className="block text-xs font-semibold text-slate-700 mb-1">
                Incident Title
              </label>
              <input
                id="inc-title"
                type="text"
                value={newTitle}
                onChange={(e) => setNewTitle(e.target.value)}
                placeholder="e.g., Fake Courier Parcel Call"
                className="w-full min-h-[40px] rounded-xl border border-slate-300 px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label htmlFor="inc-cat" className="block text-xs font-semibold text-slate-700 mb-1">
                Suspected Category
              </label>
              <input
                id="inc-cat"
                type="text"
                value={newCategory}
                onChange={(e) => setNewCategory(e.target.value)}
                className="w-full min-h-[40px] rounded-xl border border-slate-300 px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label htmlFor="inc-desc" className="block text-xs font-semibold text-slate-700 mb-1">
                Description
              </label>
              <textarea
                id="inc-desc"
                rows={3}
                value={newDesc}
                onChange={(e) => setNewDesc(e.target.value)}
                placeholder="Summarize what happened..."
                className="w-full rounded-xl border border-slate-300 p-2.5 text-sm"
              />
            </div>
            <button
              type="submit"
              disabled={creating}
              className="w-full py-2.5 rounded-xl bg-blue-700 hover:bg-blue-800 text-white text-sm font-semibold cursor-pointer disabled:opacity-60"
            >
              {creating ? 'Creating…' : 'Open Incident'}
            </button>
          </form>

          <div className="bg-white rounded-2xl border border-slate-200 p-5 shadow-xs space-y-3">
            <h2 className="text-sm font-bold text-slate-900">Your Incidents ({incidents.length})</h2>
            {loading ? (
              <p className="text-xs text-slate-500">Loading incidents…</p>
            ) : incidents.length === 0 ? (
              <p className="text-xs text-slate-500">No incidents created yet.</p>
            ) : (
              <ul className="space-y-2">
                {incidents.map((inc) => (
                  <li key={inc.id}>
                    <button
                      type="button"
                      onClick={() => handleSelectIncident(inc.id)}
                      className={`w-full text-left p-3 rounded-xl border text-xs cursor-pointer ${
                        selected?.incident.id === inc.id
                          ? 'border-blue-600 bg-blue-50'
                          : 'border-slate-200 hover:bg-slate-50'
                      }`}
                    >
                      <div className="font-bold text-slate-900">{inc.title}</div>
                      <div className="text-slate-600 mt-0.5">
                        {inc.suspected_category} • {inc.status}
                      </div>
                    </button>
                  </li>
                ))}
              </ul>
            )}
          </div>
        </div>

        {/* Right 2 columns: Selected Incident, Graph, Evidence & Timeline */}
        <div className="lg:col-span-2 space-y-5">
          {!selected ? (
            <div className="bg-white rounded-2xl border border-slate-200 p-10 text-center text-sm text-slate-600">
              Create or select an incident to attach evidence and inspect its explainable relationship graph.
            </div>
          ) : (
            <>
              <div className="bg-white rounded-2xl border border-slate-200 p-5 shadow-xs space-y-4">
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <h2 className="text-xl font-bold text-slate-900">{selected.incident.title}</h2>
                    <p className="text-sm text-slate-600 mt-1">{selected.incident.description}</p>
                  </div>
                  <div className="flex items-center gap-2">
                    <select
                      aria-label="Incident status"
                      value={selected.incident.status}
                      onChange={(e) => handleStatusChange(e.target.value)}
                      className="rounded-lg border border-slate-300 px-2.5 py-1.5 text-xs font-semibold bg-white"
                    >
                      {INCIDENT_STATUSES.map((st) => (
                        <option key={st} value={st}>
                          {st}
                        </option>
                      ))}
                    </select>
                    <button
                      type="button"
                      onClick={() => handleDeleteIncident(selected.incident.id)}
                      className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg bg-red-50 hover:bg-red-100 text-red-800 border border-red-200 text-xs font-semibold cursor-pointer"
                    >
                      <Trash2 className="w-3.5 h-3.5" aria-hidden="true" />
                      <span>Delete</span>
                    </button>
                  </div>
                </div>

                {/* Relationship Graph Visualization */}
                <div className="rounded-xl bg-slate-950 text-slate-100 p-4">
                  <div className="flex items-center justify-between mb-2">
                    <h3 className="text-xs font-bold uppercase tracking-wider text-cyan-300">
                      Explainable Evidence Relationship Graph ({nodes.length} nodes, {edges.length} edges)
                    </h3>
                  </div>
                  {nodes.length === 0 ? (
                    <p className="text-xs text-slate-400 py-6 text-center">
                      Attach at least two evidence items containing URLs, phone numbers, emails, or UPI IDs to visualize shared indicator links.
                    </p>
                  ) : (
                    <svg
                      viewBox="0 0 480 290"
                      className="w-full max-h-72 bg-slate-900 rounded-lg border border-slate-800"
                      role="img"
                      aria-label="Evidence relationship graph"
                    >
                      {edges.map((edge) => {
                        const s = coords.get(edge.source);
                        const t = coords.get(edge.target);
                        if (!s || !t) return null;
                        return (
                          <g key={edge.id}>
                            <line
                              x1={s.x}
                              y1={s.y}
                              x2={t.x}
                              y2={t.y}
                              stroke={edge.validated ? '#14B8A6' : '#F59E0B'}
                              strokeWidth="2.5"
                            />
                            <text
                              x={(s.x + t.x) / 2}
                              y={(s.y + t.y) / 2 - 6}
                              fill="#94A3B8"
                              fontSize="10"
                              textAnchor="middle"
                            >
                              {edge.relationship_type} ({Math.round(edge.confidence * 100)}%)
                            </text>
                          </g>
                        );
                      })}
                      {nodes.map((node) => {
                        const pos = coords.get(node.id)!;
                        return (
                          <g key={node.id}>
                            <circle
                              cx={pos.x}
                              cy={pos.y}
                              r="22"
                              fill={node.verified ? '#0F766E' : '#1E3A8A'}
                              stroke="#38BDF8"
                              strokeWidth="2"
                            />
                            <text
                              x={pos.x}
                              y={pos.y + 34}
                              fill="#F8FAFC"
                              fontSize="10"
                              textAnchor="middle"
                            >
                              {node.label.slice(0, 22)}
                            </text>
                          </g>
                        );
                      })}
                    </svg>
                  )}
                  <p className="mt-2 text-[11px] text-slate-300 flex items-center gap-1.5">
                    <ShieldAlert className="w-3.5 h-3.5 text-amber-400 shrink-0" aria-hidden="true" />
                    <span>{selected.disclaimer}</span>
                  </p>
                </div>

                {/* Relationship Explanations */}
                {edges.length > 0 && (
                  <div className="space-y-2">
                    <h3 className="text-sm font-bold text-slate-900">Relationship Reasons</h3>
                    <ul className="space-y-2 text-xs">
                      {edges.map((edge) => (
                        <li key={edge.id} className="p-3 rounded-xl bg-teal-50 border border-teal-200 text-slate-800">
                          <span className="font-bold">{edge.relationship_type}</span> (Confidence{' '}
                          {Math.round(edge.confidence * 100)}% —{' '}
                          {edge.validated ? 'Validated Indicator Match' : 'Unverified'}):{' '}
                          {edge.explanation}
                        </li>
                      ))}
                    </ul>
                  </div>
                )}
              </div>

              {/* Add Evidence Form */}
              <form onSubmit={handleAddEvidence} className="bg-white rounded-2xl border border-slate-200 p-5 shadow-xs space-y-3">
                <h3 className="text-sm font-bold text-slate-900">Attach Evidence Item</h3>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                  <div>
                    <label htmlFor="ev-type" className="block text-xs font-semibold text-slate-700 mb-1">
                      Evidence Type
                    </label>
                    <select
                      id="ev-type"
                      value={evType}
                      onChange={(e) => setEvType(e.target.value)}
                      className="w-full min-h-[40px] rounded-xl border border-slate-300 px-3 py-2 text-sm bg-white"
                    >
                      <option value="message_scan">Message / SMS / WhatsApp</option>
                      <option value="url">Suspicious URL</option>
                      <option value="phone">Phone Number</option>
                      <option value="email">Email Address</option>
                      <option value="payment">Payment / UPI Handle</option>
                      <option value="screenshot">Screenshot Details</option>
                      <option value="apk">APK Indicator</option>
                      <option value="audio">Voice / Call Note</option>
                      <option value="observation">Manual Observation</option>
                    </select>
                  </div>
                  <div>
                    <label htmlFor="ev-label" className="block text-xs font-semibold text-slate-700 mb-1">
                      Label
                    </label>
                    <input
                      id="ev-label"
                      type="text"
                      value={evLabel}
                      onChange={(e) => setEvLabel(e.target.value)}
                      placeholder="e.g., Caller Phone or Scam SMS"
                      className="w-full min-h-[40px] rounded-xl border border-slate-300 px-3 py-2 text-sm"
                    />
                  </div>
                </div>
                <div>
                  <label htmlFor="ev-value" className="block text-xs font-semibold text-slate-700 mb-1">
                    Evidence Content / Value
                  </label>
                  <textarea
                    id="ev-value"
                    rows={3}
                    value={evValue}
                    onChange={(e) => setEvValue(e.target.value)}
                    placeholder="Paste message text, URL, phone number, or UPI ID..."
                    className="w-full rounded-xl border border-slate-300 p-2.5 text-sm"
                  />
                </div>
                <button
                  type="submit"
                  disabled={addingEv}
                  className="px-4 py-2 rounded-xl bg-slate-900 hover:bg-slate-800 text-white text-xs font-semibold cursor-pointer disabled:opacity-60"
                >
                  {addingEv ? 'Analyzing & Attaching…' : 'Attach Evidence'}
                </button>
              </form>

              {/* Evidence Timeline */}
              <div className="bg-white rounded-2xl border border-slate-200 p-5 shadow-xs">
                <h3 className="text-sm font-bold text-slate-900 mb-3">Incident Timeline</h3>
                <ol className="space-y-2.5 border-l-2 border-blue-200 pl-4">
                  {selected.timeline.map((ev) => (
                    <li key={ev.id} className="text-xs">
                      <div className="font-bold text-slate-900">{ev.title}</div>
                      <div className="text-slate-600">{ev.detail}</div>
                      <div className="text-slate-400 mt-0.5">
                        {new Date(ev.event_at).toLocaleString()}
                      </div>
                    </li>
                  ))}
                </ol>
              </div>
            </>
          )}
        </div>
      </div>

      <CampaignAndThreatPanel />
    </div>
  );
};
