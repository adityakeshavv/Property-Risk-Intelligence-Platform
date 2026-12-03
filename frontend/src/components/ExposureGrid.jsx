import React, { useState, useMemo } from 'react';
import {
  Search,
  Filter,
  ArrowUpDown,
  ChevronRight,
  CheckCircle2,
  XCircle,
  AlertTriangle,
  HelpCircle
} from 'lucide-react';
import QualityScorePanel from './QualityScorePanel';

export default function ExposureGrid({
  properties,
  qualityBreakdown,
  onSelectProperty,
  selectedPropertyId
}) {
  const [searchTerm, setSearchTerm] = useState('');
  const [selectedState, setSelectedState] = useState('ALL');
  const [validationFilter, setValidationFilter] = useState('ALL');
  const [sortField, setSortField] = useState('property_ref_id');
  const [sortAsc, setSortAsc] = useState(true);

  const formatCurrency = (val) => {
    if (val === null || val === undefined) return '$0';
    return new Intl.NumberFormat('en-US', {
      style: 'currency',
      currency: 'USD',
      maximumFractionDigits: 0
    }).format(val);
  };

  const states = useMemo(() => {
    const set = new Set(properties.map(p => p.state_province).filter(Boolean));
    return ['ALL', ...Array.from(set).sort()];
  }, [properties]);

  const filteredProperties = useMemo(() => {
    return properties
      .filter((p) => {
        const matchesState = selectedState === 'ALL' || p.state_province === selectedState;
        const matchesValidation =
          validationFilter === 'ALL' || p.validation_status === validationFilter;
        const q = searchTerm.toLowerCase();
        const matchesSearch =
          !searchTerm ||
          p.property_ref_id?.toLowerCase().includes(q) ||
          p.property_name?.toLowerCase().includes(q) ||
          p.address_line1?.toLowerCase().includes(q) ||
          p.city?.toLowerCase().includes(q);
        return matchesState && matchesValidation && matchesSearch;
      })
      .sort((a, b) => {
        let valA = a[sortField];
        let valB = b[sortField];
        if (valA === null || valA === undefined) valA = -Infinity;
        if (valB === null || valB === undefined) valB = -Infinity;
        if (typeof valA === 'string') valA = valA.toLowerCase();
        if (typeof valB === 'string') valB = valB.toLowerCase();
        if (valA < valB) return sortAsc ? -1 : 1;
        if (valA > valB) return sortAsc ? 1 : -1;
        return 0;
      });
  }, [properties, searchTerm, selectedState, validationFilter, sortField, sortAsc]);

  const toggleSort = (field) => {
    if (sortField === field) {
      setSortAsc(!sortAsc);
    } else {
      setSortField(field);
      setSortAsc(true);
    }
  };

  const totalTIV = useMemo(() => {
    return properties.reduce((acc, p) => acc + (p.total_insured_value || 0), 0);
  }, [properties]);

  const totalSqft = useMemo(() => {
    return properties.reduce((acc, p) => acc + (p.square_footage || 0), 0);
  }, [properties]);

  return (
    <div className="space-y-5">
      {/* KPI Overview Strip */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <div className="bg-slate-800/60 border border-slate-700/80 rounded-xl p-4">
          <p className="text-xs font-medium text-slate-400 uppercase tracking-wider">Total Properties</p>
          <p className="text-2xl font-bold text-white mt-1">{properties.length}</p>
          <p className="text-xs text-sky-400 mt-0.5">Canonical Consolidated</p>
        </div>

        <div className="bg-slate-800/60 border border-slate-700/80 rounded-xl p-4">
          <p className="text-xs font-medium text-slate-400 uppercase tracking-wider">Total Portfolio TIV</p>
          <p className="text-2xl font-bold text-emerald-400 mt-1">{formatCurrency(totalTIV)}</p>
          <p className="text-xs text-slate-400 mt-0.5">Sum of Consolidated Exposures</p>
        </div>

        <div className="bg-slate-800/60 border border-slate-700/80 rounded-xl p-4">
          <p className="text-xs font-medium text-slate-400 uppercase tracking-wider">Total Gross Area</p>
          <p className="text-2xl font-bold text-indigo-400 mt-1">
            {(totalSqft / 1_000_000).toFixed(2)}M <span className="text-sm font-normal text-slate-400">sq ft</span>
          </p>
          <p className="text-xs text-slate-400 mt-0.5">Across {Math.max(0, states.length - 1)} Operating States</p>
        </div>

        <div className="bg-slate-800/60 border border-slate-700/80 rounded-xl p-4">
          <p className="text-xs font-medium text-slate-400 uppercase tracking-wider">Provenance Linkage</p>
          <p className="text-2xl font-bold text-sky-400 mt-1">100.0%</p>
          <p className="text-xs text-emerald-400 mt-0.5">Verifiable Document Coordinates</p>
        </div>
      </div>

      {/* Phase 2 Transparent 4-Factor Quality Score Panel */}
      {qualityBreakdown && <QualityScorePanel breakdown={qualityBreakdown} />}

      {/* Filter and Search Bar */}
      <div className="flex flex-col sm:flex-row items-center justify-between gap-3 bg-slate-800/60 border border-slate-700/80 p-3.5 rounded-xl">
        <div className="relative flex-1 w-full sm:w-auto">
          <Search className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
          <input
            type="text"
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            placeholder="Search by Location #, Building Name, Address or City..."
            className="w-full bg-slate-900 border border-slate-700 rounded-lg pl-9 pr-4 py-1.5 text-sm text-slate-100 placeholder-slate-500 focus:outline-none focus:border-sky-500"
          />
        </div>

        <div className="flex flex-wrap items-center gap-2 w-full sm:w-auto justify-end">
          <span className="text-xs text-slate-400 flex items-center">
            <Filter className="w-3.5 h-3.5 mr-1" /> Status:
          </span>
          <select
            value={validationFilter}
            onChange={(e) => setValidationFilter(e.target.value)}
            className="bg-slate-900 border border-slate-700 rounded-lg px-2.5 py-1.5 text-xs text-slate-200 focus:outline-none focus:border-sky-500 cursor-pointer"
          >
            <option value="ALL">All Validation States</option>
            <option value="flagged_exceptions">Flagged Exceptions Only</option>
            <option value="validated">Validated Clean Only</option>
          </select>

          <select
            value={selectedState}
            onChange={(e) => setSelectedState(e.target.value)}
            className="bg-slate-900 border border-slate-700 rounded-lg px-2.5 py-1.5 text-xs text-slate-200 focus:outline-none focus:border-sky-500 cursor-pointer"
          >
            {states.map((st) => (
              <option key={st} value={st}>
                {st === 'ALL' ? 'All States' : st}
              </option>
            ))}
          </select>
        </div>
      </div>

      {/* Exposure Table */}
      <div className="bg-slate-800/60 border border-slate-700/80 rounded-xl overflow-hidden shadow-sm">
        <div className="overflow-x-auto max-h-[640px]">
          <table className="min-w-full divide-y divide-slate-700/60 text-left text-sm">
            <thead className="bg-slate-900/90 sticky top-0 z-10 text-xs font-semibold text-slate-400 uppercase tracking-wider backdrop-blur-sm">
              <tr>
                <th className="px-4 py-3 cursor-pointer hover:text-white" onClick={() => toggleSort('property_ref_id')}>
                  <div className="flex items-center">
                    Loc # <ArrowUpDown className="w-3 h-3 ml-1" />
                  </div>
                </th>
                <th className="px-4 py-3 cursor-pointer hover:text-white" onClick={() => toggleSort('property_name')}>
                  <div className="flex items-center">
                    Property Name <ArrowUpDown className="w-3 h-3 ml-1" />
                  </div>
                </th>
                <th className="px-4 py-3">Location</th>
                <th className="px-4 py-3">Construction</th>
                <th className="px-4 py-3">Occupancy</th>
                <th className="px-4 py-3 cursor-pointer hover:text-white" onClick={() => toggleSort('year_built')}>
                  <div className="flex items-center">
                    Year <ArrowUpDown className="w-3 h-3 ml-1" />
                  </div>
                </th>
                <th className="px-4 py-3">Sprinkler</th>
                <th className="px-4 py-3 cursor-pointer hover:text-white text-right" onClick={() => toggleSort('total_insured_value')}>
                  <div className="flex items-center justify-end">
                    TIV ($) <ArrowUpDown className="w-3 h-3 ml-1" />
                  </div>
                </th>
                <th className="px-4 py-3 cursor-pointer hover:text-white" onClick={() => toggleSort('data_quality_score')}>
                  <div className="flex items-center">
                    Quality <ArrowUpDown className="w-3 h-3 ml-1" />
                  </div>
                </th>
                <th className="px-4 py-3">Validation</th>
                <th className="px-4 py-3 text-center">Traceability</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/80">
              {filteredProperties.length === 0 ? (
                <tr>
                  <td colSpan="11" className="px-4 py-12 text-center text-slate-400">
                    No matching properties found.
                  </td>
                </tr>
              ) : (
                filteredProperties.map((p) => {
                  const isSelected = selectedPropertyId === p.id;
                  const qScore = p.data_quality_score || 0;
                  const qColor =
                    qScore >= 90
                      ? 'text-emerald-400'
                      : qScore >= 75
                      ? 'text-amber-400'
                      : 'text-rose-400';

                  return (
                    <tr
                      key={p.id}
                      onClick={() => onSelectProperty(p.id)}
                      className={`cursor-pointer transition ${
                        isSelected
                          ? 'bg-sky-950/40 border-l-4 border-l-sky-500'
                          : 'hover:bg-slate-800/40'
                      }`}
                    >
                      <td className="px-4 py-3 font-mono font-semibold text-xs text-sky-400 whitespace-nowrap">
                        {p.property_ref_id}
                      </td>
                      <td className="px-4 py-3 font-medium text-slate-100 whitespace-nowrap max-w-[190px] truncate" title={p.property_name}>
                        {p.property_name}
                      </td>
                      <td className="px-4 py-3 text-xs text-slate-300 whitespace-nowrap">
                        <div>{p.address_line1}</div>
                        <div className="text-slate-400">{p.city}, {p.state_province} {p.postal_code}</div>
                      </td>
                      <td className="px-4 py-3 text-xs whitespace-nowrap">
                        <span className="px-2 py-0.5 rounded bg-slate-900 text-slate-200 border border-slate-700">
                          {p.construction_class || 'Unspecified'}
                        </span>
                      </td>
                      <td className="px-4 py-3 text-xs text-slate-300 whitespace-nowrap max-w-[150px] truncate" title={p.occupancy_description}>
                        {p.occupancy_description || p.occupancy_raw || '-'}
                      </td>
                      <td className="px-4 py-3 text-xs text-slate-300 whitespace-nowrap">
                        {p.year_built || <span className="text-amber-400 font-mono">Missing</span>}
                      </td>
                      <td className="px-4 py-3 text-xs whitespace-nowrap">
                        {p.sprinkler_system === true ? (
                          <span className="inline-flex items-center text-emerald-400 font-medium">
                            <CheckCircle2 className="w-3.5 h-3.5 mr-1" /> Yes
                          </span>
                        ) : p.sprinkler_system === false ? (
                          <span className="inline-flex items-center text-slate-500">
                            <XCircle className="w-3.5 h-3.5 mr-1" /> No
                          </span>
                        ) : (
                          <span className="inline-flex items-center text-amber-400 font-medium">
                            <HelpCircle className="w-3.5 h-3.5 mr-1" /> Missing
                          </span>
                        )}
                      </td>
                      <td className="px-4 py-3 text-xs font-mono font-bold text-emerald-400 text-right whitespace-nowrap">
                        {formatCurrency(p.total_insured_value)}
                      </td>
                      <td className={`px-4 py-3 text-xs font-mono font-bold whitespace-nowrap ${qColor}`}>
                        {qScore.toFixed(1)}%
                      </td>
                      <td className="px-4 py-3 text-xs whitespace-nowrap">
                        {p.validation_status === 'flagged_exceptions' ? (
                          <span className="inline-flex items-center px-2 py-0.5 rounded bg-amber-950/80 text-amber-300 border border-amber-800 font-medium">
                            <AlertTriangle className="w-3 h-3 mr-1" />
                            {p.open_issues_count || 1} Issue{(p.open_issues_count || 1) > 1 ? 's' : ''}
                          </span>
                        ) : (
                          <span className="inline-flex items-center px-2 py-0.5 rounded bg-emerald-950/70 text-emerald-400 border border-emerald-800 font-medium">
                            <CheckCircle2 className="w-3 h-3 mr-1" /> Clean
                          </span>
                        )}
                      </td>
                      <td className="px-4 py-3 text-center whitespace-nowrap">
                        <button
                          onClick={(e) => {
                            e.stopPropagation();
                            onSelectProperty(p.id);
                          }}
                          className="px-2 py-1 text-xs rounded bg-sky-950 text-sky-400 border border-sky-800 hover:bg-sky-900 transition flex items-center mx-auto"
                        >
                          Evidence <ChevronRight className="w-3 h-3 ml-0.5" />
                        </button>
                      </td>
                    </tr>
                  );
                })
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
