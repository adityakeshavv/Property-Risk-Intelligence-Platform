import React from 'react';
import { Building2, FileSpreadsheet, ShieldAlert, Sparkles, Database, Gauge } from 'lucide-react';

export default function Navbar({
  portfolios,
  currentPortfolio,
  onSelectPortfolio,
  onSeedSample,
  activeTab,
  onTabChange,
  isProcessing
}) {
  const getScoreBadgeStyle = (score) => {
    if (score >= 85) return 'bg-emerald-950 text-emerald-400 border-emerald-700';
    if (score >= 65) return 'bg-amber-950 text-amber-400 border-amber-700';
    return 'bg-rose-950 text-rose-400 border-rose-700';
  };

  return (
    <header className="bg-slate-900 border-b border-slate-800 sticky top-0 z-30">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex items-center justify-between h-16">
          {/* Brand */}
          <div className="flex items-center space-x-3">
            <div className="bg-gradient-to-tr from-sky-500 to-indigo-600 p-2 rounded-lg shadow-md shadow-sky-500/20">
              <Building2 className="w-6 h-6 text-white" />
            </div>
            <div>
              <div className="flex items-center space-x-2">
                <span className="font-bold text-lg text-white tracking-tight">Nebula9.ai</span>
                <span className="text-xs px-2 py-0.5 rounded-full bg-indigo-950 text-indigo-300 border border-indigo-800 font-medium">
                  Phase 2 Validation & Scoring
                </span>
              </div>
              <p className="text-xs text-slate-400">Property Risk Data Intelligence Platform</p>
            </div>
          </div>

          {/* Portfolio Selector, Score Badge & Actions */}
          <div className="flex items-center space-x-3">
            {currentPortfolio && (
              <div
                className={`hidden sm:flex items-center space-x-1.5 px-3 py-1.5 rounded-lg border text-xs font-semibold ${getScoreBadgeStyle(
                  currentPortfolio.overall_quality_score || 0
                )}`}
                title="4-Factor Portfolio Data Quality Score"
              >
                <Gauge className="w-3.5 h-3.5" />
                <span>Quality: {(currentPortfolio.overall_quality_score || 0).toFixed(1)}%</span>
              </div>
            )}

            <div className="flex items-center space-x-2 bg-slate-800/80 p-1.5 rounded-lg border border-slate-700">
              <Database className="w-4 h-4 text-slate-400 ml-1.5" />
              <select
                className="bg-transparent text-sm text-slate-200 focus:outline-none cursor-pointer pr-4"
                value={currentPortfolio ? currentPortfolio.id : ''}
                onChange={(e) => onSelectPortfolio(e.target.value)}
              >
                {portfolios.map((p) => (
                  <option key={p.id} value={p.id} className="bg-slate-800 text-white">
                    {p.name} ({p.property_count} props)
                  </option>
                ))}
              </select>
            </div>

            <button
              onClick={onSeedSample}
              disabled={isProcessing}
              className="inline-flex items-center px-3 py-1.5 text-xs font-semibold rounded-md bg-gradient-to-r from-sky-600 to-indigo-600 hover:from-sky-500 hover:to-indigo-500 text-white shadow-sm transition disabled:opacity-50"
              title="Loads Apex Commercial Portfolio 2026 with 65 properties, 4 documents & 28 validation tests"
            >
              <Sparkles className="w-3.5 h-3.5 mr-1.5" />
              Reset Sample Portfolio
            </button>
          </div>
        </div>

        {/* Workspace Navigation Tabs */}
        <div className="flex space-x-6 border-t border-slate-800/60 pt-2 pb-2">
          <button
            onClick={() => onTabChange('exposure')}
            className={`flex items-center text-sm font-medium py-1.5 border-b-2 transition ${
              activeTab === 'exposure'
                ? 'border-sky-500 text-sky-400'
                : 'border-transparent text-slate-400 hover:text-slate-200'
            }`}
          >
            <Building2 className="w-4 h-4 mr-2" />
            Standardised Exposure Grid
            {currentPortfolio && (
              <span className="ml-2 px-2 py-0.5 text-xs rounded-full bg-slate-800 text-slate-300">
                {currentPortfolio.property_count}
              </span>
            )}
          </button>

          <button
            onClick={() => onTabChange('validation')}
            className={`flex items-center text-sm font-medium py-1.5 border-b-2 transition ${
              activeTab === 'validation'
                ? 'border-sky-500 text-sky-400'
                : 'border-transparent text-slate-400 hover:text-slate-200'
            }`}
          >
            <ShieldAlert className="w-4 h-4 mr-2" />
            Validation & Conflict Diagnostics
            {currentPortfolio && (
              <span
                className={`ml-2 px-2 py-0.5 text-xs rounded-full font-semibold ${
                  (currentPortfolio.open_issues_count || 0) > 0
                    ? 'bg-rose-950 text-rose-400 border border-rose-800'
                    : 'bg-emerald-950 text-emerald-400 border border-emerald-800'
                }`}
              >
                {currentPortfolio.open_issues_count || 0}
              </span>
            )}
          </button>

          <button
            onClick={() => onTabChange('documents')}
            className={`flex items-center text-sm font-medium py-1.5 border-b-2 transition ${
              activeTab === 'documents'
                ? 'border-sky-500 text-sky-400'
                : 'border-transparent text-slate-400 hover:text-slate-200'
            }`}
          >
            <FileSpreadsheet className="w-4 h-4 mr-2" />
            Document Ingestion Manager
            {currentPortfolio && (
              <span className="ml-2 px-2 py-0.5 text-xs rounded-full bg-slate-800 text-slate-300">
                {currentPortfolio.document_count}
              </span>
            )}
          </button>
        </div>
      </div>
    </header>
  );
}
