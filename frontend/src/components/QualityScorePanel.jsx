import React from 'react';
import { Gauge, CheckCircle2, AlertTriangle, TrendingUp, Layers } from 'lucide-react';

export default function QualityScorePanel({ breakdown }) {
  if (!breakdown) return null;

  const pillars = [
    {
      key: 'completeness',
      label: 'Completeness',
      weight: '40%',
      score: breakdown.completeness_score,
      barColor: 'bg-sky-500',
      desc: 'Weighted core & secondary CAT modeling fields populated'
    },
    {
      key: 'consistency',
      label: 'Consistency',
      weight: '30%',
      score: breakdown.consistency_score,
      barColor: 'bg-amber-500',
      desc: 'Deducts Critical (-15), Major (-8), Minor (-2) active penalties'
    },
    {
      key: 'provenance',
      label: 'Provenance & Evidence',
      weight: '20%',
      score: breakdown.provenance_score,
      barColor: 'bg-indigo-500',
      desc: 'Canonical attributes linked to document coordinates & unconflicted'
    },
    {
      key: 'recency',
      label: 'Recency & Freshness',
      weight: '10%',
      score: breakdown.recency_score,
      barColor: 'bg-emerald-500',
      desc: 'Submission effective date & survey recency'
    }
  ];

  const overall = breakdown.overall_quality_score || 0;
  const projected = breakdown.projected_post_resolution_score || 0;
  const scoreColor =
    overall >= 85 ? 'text-emerald-400' : overall >= 65 ? 'text-amber-400' : 'text-rose-400';

  return (
    <div className="bg-slate-900/70 border border-slate-800 rounded-xl p-5 space-y-5 shadow-sm">
      <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4 border-b border-slate-800 pb-4">
        <div className="flex items-start space-x-3">
          <div className="p-2.5 rounded-xl bg-indigo-950/70 border border-indigo-800 text-indigo-400">
            <Gauge className="w-6 h-6" />
          </div>
          <div>
            <h3 className="text-base font-semibold text-white">
              4-Factor Data Quality Scoring Model
            </h3>
            <p className="text-xs text-slate-400 mt-0.5 font-mono">
              Q = 0.40·Completeness + 0.30·Consistency + 0.20·Provenance + 0.10·Recency
            </p>
          </div>
        </div>

        {/* Overall vs Projected Score */}
        <div className="flex flex-wrap items-center gap-4">
          <div className="bg-slate-950/80 border border-slate-800 rounded-lg px-4 py-2 text-right">
            <span className="text-[11px] uppercase tracking-wider text-slate-400 block">
              Current Portfolio Score
            </span>
            <span className={`text-2xl font-bold ${scoreColor}`}>{overall.toFixed(1)}%</span>
          </div>

          <div className="bg-emerald-950/30 border border-emerald-800/60 rounded-lg px-4 py-2 text-right">
            <span className="text-[11px] uppercase tracking-wider text-emerald-400 flex items-center justify-end">
              <TrendingUp className="w-3 h-3 mr-1" /> Projected Post-Resolution
            </span>
            <span className="text-2xl font-bold text-emerald-400">{projected.toFixed(1)}%</span>
          </div>
        </div>
      </div>

      {/* 4 Factor Progress Bars */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        {pillars.map((p) => (
          <div
            key={p.key}
            className="bg-slate-950/50 border border-slate-800/90 rounded-lg p-3.5 space-y-2"
          >
            <div className="flex items-center justify-between text-xs">
              <span className="font-semibold text-slate-200">{p.label}</span>
              <span className="font-mono text-slate-400">Wt: {p.weight}</span>
            </div>
            <div className="flex items-baseline justify-between">
              <span className="text-xl font-bold text-white">{(p.score || 0).toFixed(1)}%</span>
            </div>
            <div className="w-full h-2 bg-slate-800 rounded-full overflow-hidden">
              <div
                className={`h-full ${p.barColor} transition-all duration-500`}
                style={{ width: `${Math.min(100, Math.max(0, p.score || 0))}%` }}
              />
            </div>
            <p className="text-[11px] text-slate-400 leading-snug">{p.desc}</p>
          </div>
        ))}
      </div>

      {/* Severity & Property Validation Summary Strip */}
      <div className="flex flex-wrap items-center justify-between gap-3 pt-1 text-xs">
        <div className="flex flex-wrap items-center gap-2">
          <span className="text-slate-400 font-medium mr-1">Active Exceptions:</span>
          <span className="px-2.5 py-1 rounded-md bg-rose-950/80 border border-rose-800 text-rose-300 font-semibold">
            Critical: {breakdown.severity_breakdown?.critical || 0}
          </span>
          <span className="px-2.5 py-1 rounded-md bg-amber-950/80 border border-amber-800 text-amber-300 font-semibold">
            Major: {breakdown.severity_breakdown?.major || 0}
          </span>
          <span className="px-2.5 py-1 rounded-md bg-sky-950/80 border border-sky-800 text-sky-300 font-semibold">
            Minor: {breakdown.severity_breakdown?.minor || 0}
          </span>
        </div>

        <div className="flex items-center space-x-4 text-slate-300">
          <span className="inline-flex items-center text-emerald-400">
            <CheckCircle2 className="w-3.5 h-3.5 mr-1" /> Clean Properties: {breakdown.validated_properties}
          </span>
          <span className="inline-flex items-center text-amber-400">
            <AlertTriangle className="w-3.5 h-3.5 mr-1" /> Flagged Properties: {breakdown.flagged_properties}
          </span>
        </div>
      </div>
    </div>
  );
}
