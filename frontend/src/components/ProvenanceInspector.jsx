import React, { useState } from 'react';
import { X, FileText, CheckCircle2, ShieldCheck, Layers, AlertTriangle, AlertOctagon, Info } from 'lucide-react';

export default function ProvenanceInspector({
  property,
  onClose
}) {
  const [selectedAttribute, setSelectedAttribute] = useState('ALL');

  if (!property) return null;

  const observations = property.extracted_attributes || [];
  const issues = property.issues || [];

  const attributeNames = ['ALL', ...Array.from(new Set(observations.map(o => o.attribute_name)))];

  const filteredObservations = selectedAttribute === 'ALL'
    ? observations
    : observations.filter(o => o.attribute_name === selectedAttribute);

  const formatCurrency = (val) => {
    if (val === null || val === undefined) return '$0';
    return new Intl.NumberFormat('en-US', {
      style: 'currency',
      currency: 'USD',
      maximumFractionDigits: 0
    }).format(val);
  };

  return (
    <div className="fixed inset-y-0 right-0 w-full max-w-2xl bg-slate-900 border-l border-slate-800 shadow-2xl z-50 flex flex-col overflow-hidden">
      {/* Drawer Header */}
      <div className="px-6 py-4 bg-slate-950 border-b border-slate-800 flex items-center justify-between">
        <div className="flex items-center space-x-3">
          <div className="p-2 rounded-lg bg-sky-950 text-sky-400 border border-sky-800">
            <Layers className="w-5 h-5" />
          </div>
          <div>
            <div className="flex items-center space-x-2">
              <span className="font-mono text-xs font-bold text-sky-400 uppercase tracking-wider">
                {property.property_ref_id}
              </span>
              <span className="text-slate-500">•</span>
              <span className="text-xs text-emerald-400 font-medium">
                Quality Score: {(property.data_quality_score || 0).toFixed(1)}%
              </span>
            </div>
            <h2 className="text-base font-semibold text-white truncate max-w-md">
              {property.property_name}
            </h2>
          </div>
        </div>

        <button
          onClick={onClose}
          className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800 transition"
        >
          <X className="w-5 h-5" />
        </button>
      </div>

      {/* Property Canonical Summary Header */}
      <div className="p-5 bg-slate-900/80 border-b border-slate-800 grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs">
        <div className="bg-slate-950/60 p-2.5 rounded-lg border border-slate-800">
          <span className="text-slate-400 block text-[11px]">Canonical Address</span>
          <span className="font-medium text-slate-200 truncate block mt-0.5">
            {property.address_line1}
          </span>
          <span className="text-slate-400 text-[11px] block">
            {property.city}, {property.state_province} {property.postal_code}
          </span>
        </div>

        <div className="bg-slate-950/60 p-2.5 rounded-lg border border-slate-800">
          <span className="text-slate-400 block text-[11px]">Construction</span>
          <span className="font-medium text-slate-200 truncate block mt-0.5">
            {property.construction_class || 'Unspecified'}
          </span>
          <span className="text-slate-400 text-[11px] block">
            ISO Class {property.construction_code_iso || '-'}
          </span>
        </div>

        <div className="bg-slate-950/60 p-2.5 rounded-lg border border-slate-800">
          <span className="text-slate-400 block text-[11px]">Occupancy</span>
          <span className="font-medium text-slate-200 truncate block mt-0.5">
            {property.occupancy_description || property.occupancy_raw || '-'}
          </span>
          <span className="text-slate-400 text-[11px] block">
            RMS Class
          </span>
        </div>

        <div className="bg-slate-950/60 p-2.5 rounded-lg border border-slate-800">
          <span className="text-slate-400 block text-[11px]">Total Insured Value</span>
          <span className="font-bold text-emerald-400 truncate block mt-0.5">
            {formatCurrency(property.total_insured_value)}
          </span>
          <span className="text-slate-400 text-[11px] block">
            Bldg: {formatCurrency(property.building_value)}
          </span>
        </div>
      </div>

      {/* Phase 2 Active Validation Issues Strip */}
      {issues.length > 0 && (
        <div className="px-6 py-3 bg-amber-950/25 border-b border-amber-800/50 space-y-2">
          <div className="flex items-center justify-between">
            <span className="text-xs font-bold text-amber-300 uppercase tracking-wider flex items-center">
              <AlertTriangle className="w-3.5 h-3.5 mr-1.5" />
              Detected Validation Exceptions ({issues.length})
            </span>
          </div>
          <div className="space-y-1.5 max-h-36 overflow-y-auto pr-1">
            {issues.map((iss) => (
              <div
                key={iss.id}
                className="bg-slate-950/80 border border-slate-800 rounded-lg p-2.5 text-xs flex items-start justify-between gap-2"
              >
                <div className="space-y-0.5">
                  <div className="flex items-center space-x-2">
                    <span
                      className={`uppercase font-bold text-[10px] px-1.5 py-0.5 rounded ${
                        iss.severity === 'critical'
                          ? 'bg-rose-950 text-rose-400 border border-rose-800'
                          : iss.severity === 'major'
                          ? 'bg-amber-950 text-amber-400 border border-amber-800'
                          : 'bg-sky-950 text-sky-400 border border-sky-800'
                      }`}
                    >
                      {iss.severity}
                    </span>
                    <span className="font-semibold text-slate-200">{iss.issue_title}</span>
                  </div>
                  <p className="text-slate-400 text-[11px]">{iss.suggested_action}</p>
                </div>
                <button
                  onClick={() => setSelectedAttribute(iss.affected_attribute)}
                  className="text-[11px] text-sky-400 hover:text-sky-300 font-mono flex-shrink-0"
                >
                  Filter
                </button>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Filter by Attribute */}
      <div className="px-6 py-2.5 bg-slate-950/40 border-b border-slate-800/80 flex items-center justify-between">
        <div className="flex items-center space-x-2">
          <span className="text-xs text-slate-400 font-medium">Filter Attribute:</span>
          <select
            value={selectedAttribute}
            onChange={(e) => setSelectedAttribute(e.target.value)}
            className="bg-slate-900 border border-slate-700 text-xs text-slate-200 rounded px-2 py-1 focus:outline-none focus:border-sky-500"
          >
            {attributeNames.map((name) => (
              <option key={name} value={name}>
                {name === 'ALL' ? 'All Attributes' : name}
              </option>
            ))}
          </select>
        </div>
        <span className="text-xs text-slate-400">
          Showing {filteredObservations.length} of {observations.length} observations
        </span>
      </div>

      {/* Observation Cards Stream */}
      <div className="flex-1 overflow-y-auto p-6 space-y-4">
        {filteredObservations.length === 0 ? (
          <div className="text-center py-12 text-slate-400 text-sm">
            No observations recorded for this attribute.
          </div>
        ) : (
          filteredObservations.map((obs) => {
            const isCanonical = obs.is_canonical;
            return (
              <div
                key={obs.id}
                className={`rounded-xl border p-4 transition ${
                  isCanonical
                    ? 'bg-slate-950/80 border-sky-600/60 shadow-lg shadow-sky-950/20'
                    : 'bg-slate-900/60 border-slate-800 hover:border-slate-700'
                }`}
              >
                <div className="flex items-center justify-between mb-2.5">
                  <div className="flex items-center space-x-2">
                    <span className="px-2 py-0.5 rounded text-xs font-mono font-semibold bg-slate-800 text-sky-300 border border-slate-700">
                      {obs.attribute_name}
                    </span>
                    {isCanonical ? (
                      <span className="inline-flex items-center px-2 py-0.5 rounded text-[11px] font-semibold bg-sky-950 text-sky-400 border border-sky-800">
                        <CheckCircle2 className="w-3 h-3 mr-1" /> Canonical Truth
                      </span>
                    ) : (
                      <span className="inline-flex items-center px-2 py-0.5 rounded text-[11px] font-medium bg-slate-800 text-slate-400">
                        Alternative Observation
                      </span>
                    )}
                  </div>

                  <span className="text-[11px] font-mono px-2 py-0.5 rounded bg-slate-800 text-emerald-400 border border-slate-700">
                    Confidence: {(obs.confidence_score * 100).toFixed(0)}%
                  </span>
                </div>

                <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 mb-3 bg-slate-900/90 p-2.5 rounded-lg border border-slate-800">
                  <div>
                    <span className="text-[10px] uppercase font-bold text-slate-500 tracking-wider">Normalized Value</span>
                    <p className="text-xs font-semibold text-slate-100 break-words mt-0.5">
                      {typeof obs.normalized_value === 'object'
                        ? JSON.stringify(obs.normalized_value)
                        : String(obs.normalized_value ?? '-')}
                    </p>
                  </div>
                  <div>
                    <span className="text-[10px] uppercase font-bold text-slate-500 tracking-wider">Exact Raw Excerpt</span>
                    <p className="text-xs font-mono text-slate-300 break-words mt-0.5">
                      "{obs.raw_value}"
                    </p>
                  </div>
                </div>

                <div className="space-y-2 text-xs">
                  <div className="flex items-center space-x-2 text-slate-300">
                    <FileText className="w-4 h-4 text-sky-400 flex-shrink-0" />
                    <span className="font-semibold text-slate-200 truncate">{obs.document_filename}</span>
                    <span className="text-slate-500">•</span>
                    <span className="text-slate-400">
                      {obs.page_number
                        ? `Page ${obs.page_number}`
                        : `Sheet '${obs.sheet_name}' (Row ${obs.row_index}, Col '${obs.column_name}')`}
                    </span>
                  </div>

                  {obs.snippet_text && (
                    <div className="bg-slate-950 p-2.5 rounded border border-slate-800/80 text-slate-300 font-mono text-[11px] leading-relaxed">
                      <span className="text-slate-500 block text-[10px] uppercase tracking-wider mb-1 font-sans">
                        Surrounding Document Snippet:
                      </span>
                      {obs.snippet_text}
                    </div>
                  )}

                  {obs.bounding_box && (
                    <div className="bg-slate-950 p-3 rounded border border-slate-800">
                      <div className="flex items-center justify-between mb-2">
                        <span className="text-[10px] font-bold text-slate-400 uppercase tracking-wider">
                          Visual Bounding Coordinate (Page {obs.page_number})
                        </span>
                        <span className="text-[10px] font-mono text-slate-500">
                          x0: {obs.bounding_box.x0}, y0: {obs.bounding_box.y0}, x1: {obs.bounding_box.x1}, y1: {obs.bounding_box.y1}
                        </span>
                      </div>
                      
                      <div className="relative w-full h-32 bg-slate-900 border border-slate-700/80 rounded overflow-hidden shadow-inner flex items-center justify-center">
                        <div className="text-[10px] text-slate-600 select-none pointer-events-none">
                          Page {obs.page_number} Viewport
                        </div>
                        <div
                          className="absolute border-2 border-sky-400 bg-sky-500/20 rounded-sm shadow-lg shadow-sky-500/30 flex items-center justify-center"
                          style={{
                            left: `${obs.bounding_box.x0 * 100}%`,
                            top: `${obs.bounding_box.y0 * 100}%`,
                            width: `${Math.max(8, (obs.bounding_box.x1 - obs.bounding_box.x0) * 100)}%`,
                            height: `${Math.max(10, (obs.bounding_box.y1 - obs.bounding_box.y0) * 100)}%`,
                          }}
                        >
                          <span className="text-[9px] font-mono text-sky-200 px-1 bg-sky-950/80 rounded border border-sky-700">
                            Extracted
                          </span>
                        </div>
                      </div>
                    </div>
                  )}

                  {obs.selection_reason && (
                    <div className="flex items-start space-x-1.5 text-slate-400 text-[11px] pt-1">
                      <ShieldCheck className="w-3.5 h-3.5 text-sky-400 mt-0.5 flex-shrink-0" />
                      <span>
                        <strong className="text-slate-300">Resolution Logic:</strong> {obs.selection_reason}
                      </span>
                    </div>
                  )}
                </div>
              </div>
            );
          })
        )}
      </div>
    </div>
  );
}
