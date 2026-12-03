import React, { useState, useMemo } from 'react';
import {
  ShieldAlert,
  Search,
  Filter,
  RefreshCw,
  AlertOctagon,
  AlertTriangle,
  Info,
  FileText,
  ExternalLink,
  Lightbulb
} from 'lucide-react';
import QualityScorePanel from './QualityScorePanel';

const CATEGORY_LABELS = {
  ALL: 'All Defect Categories',
  arithmetic_mismatch: 'Arithmetic TIV Mismatch',
  cross_document_conflict: 'Cross-Document Conflict',
  missing_required_field: 'Missing Critical Attribute',
  suspected_duplicate: 'Suspected Duplicate Record',
  invalid_format: 'Invalid Format / Address',
  unclassified_vocabulary: 'Unclassified Vocabulary'
};

export default function ValidationIssuesView({
  issues,
  qualityBreakdown,
  onInspectProperty,
  onRevalidate,
  isValidating
}) {
  const [searchTerm, setSearchTerm] = useState('');
  const [severityFilter, setSeverityFilter] = useState('ALL');
  const [categoryFilter, setCategoryFilter] = useState('ALL');

  const filteredIssues = useMemo(() => {
    return issues.filter((iss) => {
      const matchesSeverity = severityFilter === 'ALL' || iss.severity === severityFilter;
      const matchesCategory = categoryFilter === 'ALL' || iss.category === categoryFilter;
      const q = searchTerm.toLowerCase();
      const matchesSearch =
        !searchTerm ||
        (iss.property_ref_id || '').toLowerCase().includes(q) ||
        (iss.property_name || '').toLowerCase().includes(q) ||
        iss.issue_title.toLowerCase().includes(q) ||
        iss.issue_description.toLowerCase().includes(q) ||
        iss.affected_attribute.toLowerCase().includes(q);
      return matchesSeverity && matchesCategory && matchesSearch;
    });
  }, [issues, searchTerm, severityFilter, categoryFilter]);

  const getSeverityBadge = (severity) => {
    switch (severity) {
      case 'critical':
        return (
          <span className="inline-flex items-center px-2.5 py-0.5 rounded-md text-xs font-bold bg-rose-950 text-rose-400 border border-rose-800 uppercase">
            <AlertOctagon className="w-3.5 h-3.5 mr-1" /> Critical
          </span>
        );
      case 'major':
        return (
          <span className="inline-flex items-center px-2.5 py-0.5 rounded-md text-xs font-bold bg-amber-950 text-amber-400 border border-amber-800 uppercase">
            <AlertTriangle className="w-3.5 h-3.5 mr-1" /> Major
          </span>
        );
      default:
        return (
          <span className="inline-flex items-center px-2.5 py-0.5 rounded-md text-xs font-bold bg-sky-950 text-sky-400 border border-sky-800 uppercase">
            <Info className="w-3.5 h-3.5 mr-1" /> Minor
          </span>
        );
    }
  };

  return (
    <div className="space-y-6">
      {/* Top Action Header */}
      <div className="bg-slate-800/60 border border-slate-700/80 rounded-xl p-5 flex flex-col md:flex-row items-start md:items-center justify-between gap-4">
        <div>
          <h2 className="text-lg font-semibold text-white">
            Validation Rules Engine & Conflict Diagnostics (Module 3)
          </h2>
          <p className="text-sm text-slate-400 mt-1">
            Deterministic arithmetic reconciliation, cross-document conflict detection, format validation, and fuzzy duplicate screening across all ingested submissions.
          </p>
        </div>

        <button
          onClick={onRevalidate}
          disabled={isValidating}
          className="inline-flex items-center px-4 py-2 text-sm font-medium rounded-lg bg-indigo-600 hover:bg-indigo-500 text-white shadow transition disabled:opacity-50"
        >
          <RefreshCw className={`w-4 h-4 mr-2 ${isValidating ? 'animate-spin' : ''}`} />
          {isValidating ? 'Re-Validating Portfolio...' : 'Re-Run Validation & Scoring'}
        </button>
      </div>

      {/* 4-Factor Scoring Card */}
      <QualityScorePanel breakdown={qualityBreakdown} />

      {/* Filter Toolbar */}
      <div className="flex flex-col md:flex-row items-center justify-between gap-3 bg-slate-800/60 border border-slate-700/80 p-3.5 rounded-xl">
        <div className="relative flex-1 w-full">
          <Search className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
          <input
            type="text"
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            placeholder="Search exceptions by Loc #, Property, Title or Attribute..."
            className="w-full bg-slate-900 border border-slate-700 rounded-lg pl-9 pr-4 py-1.5 text-sm text-slate-100 placeholder-slate-500 focus:outline-none focus:border-sky-500"
          />
        </div>

        <div className="flex flex-wrap items-center gap-2 w-full md:w-auto justify-end">
          <div className="flex items-center space-x-1.5">
            <Filter className="w-3.5 h-3.5 text-slate-400" />
            <select
              value={severityFilter}
              onChange={(e) => setSeverityFilter(e.target.value)}
              className="bg-slate-900 border border-slate-700 rounded-lg px-2.5 py-1.5 text-xs text-slate-200 focus:outline-none focus:border-sky-500 cursor-pointer"
            >
              <option value="ALL">All Severities</option>
              <option value="critical">Critical Only</option>
              <option value="major">Major Only</option>
              <option value="minor">Minor Only</option>
            </select>
          </div>

          <select
            value={categoryFilter}
            onChange={(e) => setCategoryFilter(e.target.value)}
            className="bg-slate-900 border border-slate-700 rounded-lg px-2.5 py-1.5 text-xs text-slate-200 focus:outline-none focus:border-sky-500 cursor-pointer"
          >
            {Object.entries(CATEGORY_LABELS).map(([val, label]) => (
              <option key={val} value={val}>
                {label}
              </option>
            ))}
          </select>
        </div>
      </div>

      {/* Results Count */}
      <div className="flex items-center justify-between text-xs text-slate-400 px-1">
        <span>
          Showing <strong className="text-slate-200">{filteredIssues.length}</strong> of{' '}
          <strong className="text-slate-200">{issues.length}</strong> detected validation exceptions
        </span>
        <span className="text-slate-500">
          Human-in-the-loop resolution controls will be added in Phase 3
        </span>
      </div>

      {/* Issue Cards List */}
      <div className="space-y-4">
        {filteredIssues.length === 0 ? (
          <div className="bg-slate-900/60 border border-slate-800 rounded-xl p-10 text-center text-slate-400 text-sm">
            No validation exceptions match the current filter.
          </div>
        ) : (
          filteredIssues.map((iss) => (
            <div
              key={iss.id}
              className="bg-slate-900/70 border border-slate-800 hover:border-slate-700 rounded-xl p-5 space-y-4 transition shadow-sm"
            >
              {/* Top Row: Property ID, Title, Badges & Evidence Link */}
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                <div className="space-y-1">
                  <div className="flex flex-wrap items-center gap-2">
                    {getSeverityBadge(iss.severity)}
                    <span className="px-2 py-0.5 rounded text-xs font-medium bg-slate-800 text-slate-300 border border-slate-700">
                      {CATEGORY_LABELS[iss.category] || iss.category}
                    </span>
                    <span className="px-2 py-0.5 rounded text-xs font-mono text-sky-400 bg-sky-950/60 border border-sky-800/80">
                      {iss.property_ref_id}
                    </span>
                    <span className="text-xs font-mono text-slate-400">
                      attr: <span className="text-slate-200">{iss.affected_attribute}</span>
                    </span>
                  </div>
                  <h3 className="text-base font-semibold text-white">
                    {iss.issue_title}{' '}
                    <span className="text-sm font-normal text-slate-400">
                      — {iss.property_name}
                    </span>
                  </h3>
                </div>

                <button
                  onClick={() => onInspectProperty(iss.property_id)}
                  className="inline-flex items-center px-3 py-1.5 text-xs font-medium rounded-lg bg-sky-950 text-sky-400 border border-sky-800 hover:bg-sky-900 transition self-start sm:self-center flex-shrink-0"
                >
                  Inspect Evidence <ExternalLink className="w-3.5 h-3.5 ml-1.5" />
                </button>
              </div>

              {/* Issue Description */}
              <p className="text-sm text-slate-300 leading-relaxed">{iss.issue_description}</p>

              {/* Competing / Evidence Values */}
              {iss.conflicting_values && iss.conflicting_values.length > 0 && (
                <div className="bg-slate-950/80 border border-slate-800 rounded-lg p-3 space-y-2">
                  <span className="text-[11px] font-bold uppercase tracking-wider text-slate-400 block">
                    Source Evidence Snapshot
                  </span>
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-2">
                    {iss.conflicting_values.map((cv, idx) => (
                      <div
                        key={idx}
                        className="bg-slate-900 border border-slate-800 rounded p-2.5 text-xs space-y-1"
                      >
                        <div className="flex items-center justify-between text-slate-400">
                          <span className="inline-flex items-center font-medium text-sky-400 truncate max-w-[240px]">
                            <FileText className="w-3.5 h-3.5 mr-1 flex-shrink-0" />
                            {cv.document_filename}
                          </span>
                          <span className="font-mono text-[11px]">
                            {cv.page_number
                              ? `Page ${cv.page_number}`
                              : cv.row_index
                              ? `Row ${cv.row_index}`
                              : ''}
                          </span>
                        </div>
                        <p className="font-mono text-slate-200 break-words">
                          {cv.attribute_name}: <span className="text-amber-300">"{cv.raw_value}"</span>
                        </p>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Suggested Action & Risk Rationale */}
              <div className="grid grid-cols-1 lg:grid-cols-2 gap-3 pt-1">
                <div className="bg-emerald-950/20 border border-emerald-800/50 rounded-lg p-3 text-xs">
                  <span className="text-emerald-400 font-semibold uppercase tracking-wider text-[11px] block mb-1">
                    Recommended Remediation
                  </span>
                  <p className="text-slate-200 font-medium">{iss.suggested_action}</p>
                  {iss.suggested_value && (
                    <p className="text-emerald-300 font-mono mt-1">
                      Suggested Canonical Value: "{iss.suggested_value}"
                    </p>
                  )}
                </div>

                <div className="bg-slate-950/60 border border-slate-800 rounded-lg p-3 text-xs">
                  <span className="text-indigo-400 font-semibold uppercase tracking-wider text-[11px] flex items-center mb-1">
                    <Lightbulb className="w-3.5 h-3.5 mr-1" /> Underwriting & CAT Risk Rationale
                  </span>
                  <p className="text-slate-300 leading-relaxed">{iss.ai_rationale}</p>
                </div>
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  );
}
