import React, { useState } from 'react';
import { Upload, FileText, CheckCircle2, AlertCircle, Clock, Download, RefreshCw, FileSpreadsheet } from 'lucide-react';

export default function DocumentManager({
  portfolio,
  documents,
  onUploadFile,
  onProcessPortfolio,
  isProcessing
}) {
  const [selectedFile, setSelectedFile] = useState(null);
  const [isUploading, setIsUploading] = useState(false);

  const handleFileChange = (e) => {
    if (e.target.files && e.target.files[0]) {
      setSelectedFile(e.target.files[0]);
    }
  };

  const handleUpload = async () => {
    if (!selectedFile) return;
    setIsUploading(true);
    try {
      await onUploadFile(selectedFile);
      setSelectedFile(null);
    } finally {
      setIsUploading(false);
    }
  };

  const formatFileSize = (bytes) => {
    if (!bytes) return '0 B';
    const k = 1024;
    const sizes = ['B', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(1)) + ' ' + sizes[i];
  };

  const getStatusBadge = (status) => {
    switch (status) {
      case 'completed':
        return (
          <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-emerald-950 text-emerald-400 border border-emerald-800">
            <CheckCircle2 className="w-3 h-3 mr-1" />
            Ingested
          </span>
        );
      case 'parsing':
      case 'queued':
        return (
          <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-amber-950 text-amber-400 border border-amber-800">
            <Clock className="w-3 h-3 mr-1 animate-spin" />
            Parsing
          </span>
        );
      case 'failed':
        return (
          <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-rose-950 text-rose-400 border border-rose-800">
            <AlertCircle className="w-3 h-3 mr-1" />
            Failed
          </span>
        );
      default:
        return (
          <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-slate-800 text-slate-300">
            {status}
          </span>
        );
    }
  };

  return (
    <div className="space-y-6">
      {/* Overview Banner */}
      <div className="bg-slate-800/60 border border-slate-700/80 rounded-xl p-5 flex flex-col md:flex-row items-start md:items-center justify-between gap-4">
        <div>
          <h2 className="text-lg font-semibold text-white">Multi-Format Submission Ingestion (Module 1)</h2>
          <p className="text-sm text-slate-400 mt-1">
            Upload commercial property submissions in Excel (.xlsx), CSV, and PDF formats. Observations are automatically parsed, normalized, and mapped with cell and page coordinate provenance.
          </p>
        </div>
        <button
          onClick={onProcessPortfolio}
          disabled={isProcessing || documents.length === 0}
          className="inline-flex items-center px-4 py-2 text-sm font-medium rounded-lg bg-sky-600 hover:bg-sky-500 text-white shadow transition disabled:opacity-50"
        >
          <RefreshCw className={`w-4 h-4 mr-2 ${isProcessing ? 'animate-spin' : ''}`} />
          {isProcessing ? 'Processing Pipeline...' : 'Run Ingestion Pipeline'}
        </button>
      </div>

      {/* Upload Box */}
      <div className="bg-slate-800/40 border border-dashed border-slate-700 rounded-xl p-6 text-center hover:border-slate-500 transition">
        <Upload className="mx-auto h-10 w-10 text-slate-400" />
        <h3 className="mt-2 text-sm font-medium text-slate-200">Upload new exposure document</h3>
        <p className="text-xs text-slate-400 mt-1">Accepts Broker SOVs (.xlsx), Secondary Schedules (.csv), Engineering Reports (.pdf), or ACORD forms</p>
        
        <div className="mt-4 flex flex-col sm:flex-row items-center justify-center gap-3">
          <input
            type="file"
            accept=".xlsx,.csv,.pdf"
            onChange={handleFileChange}
            className="block text-sm text-slate-400 file:mr-4 file:py-2 file:px-4 file:rounded-md file:border-0 file:text-xs file:font-semibold file:bg-slate-700 file:text-slate-200 hover:file:bg-slate-600 cursor-pointer"
          />
          <button
            onClick={handleUpload}
            disabled={!selectedFile || isUploading}
            className="px-4 py-2 text-xs font-semibold rounded-md bg-indigo-600 hover:bg-indigo-500 text-white disabled:opacity-50 transition"
          >
            {isUploading ? 'Uploading...' : 'Upload & Register'}
          </button>
        </div>
      </div>

      {/* Document Table */}
      <div className="bg-slate-800/60 border border-slate-700/80 rounded-xl overflow-hidden shadow-sm">
        <div className="px-5 py-4 border-b border-slate-700/80 flex items-center justify-between">
          <h3 className="text-sm font-semibold text-slate-200 uppercase tracking-wider">
            Registered Documents ({documents.length})
          </h3>
        </div>

        <div className="overflow-x-auto">
          <table className="min-w-full divide-y divide-slate-700/60 text-left text-sm">
            <thead className="bg-slate-900/60 text-xs font-medium text-slate-400">
              <tr>
                <th className="px-5 py-3">Document Name</th>
                <th className="px-5 py-3">Format</th>
                <th className="px-5 py-3">File Size</th>
                <th className="px-5 py-3">Ingestion Status</th>
                <th className="px-5 py-3">Date Added</th>
                <th className="px-5 py-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800">
              {documents.length === 0 ? (
                <tr>
                  <td colSpan="6" className="px-5 py-8 text-center text-slate-400">
                    No documents found in this portfolio. Upload a file or seed the sample portfolio.
                  </td>
                </tr>
              ) : (
                documents.map((doc) => (
                  <tr key={doc.id} className="hover:bg-slate-800/40 transition">
                    <td className="px-5 py-3.5 font-medium text-slate-200 flex items-center space-x-2">
                      <FileText className="w-4 h-4 text-sky-400 flex-shrink-0" />
                      <span className="truncate max-w-xs">{doc.filename}</span>
                    </td>
                    <td className="px-5 py-3.5 text-slate-300 uppercase text-xs font-mono">
                      {doc.file_type}
                    </td>
                    <td className="px-5 py-3.5 text-slate-400 text-xs font-mono">
                      {formatFileSize(doc.file_size)}
                    </td>
                    <td className="px-5 py-3.5">
                      {getStatusBadge(doc.status)}
                    </td>
                    <td className="px-5 py-3.5 text-slate-400 text-xs">
                      {new Date(doc.created_at).toLocaleDateString()} {new Date(doc.created_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                    </td>
                    <td className="px-5 py-3.5 text-right">
                      <a
                        href={`/api/documents/${doc.id}/download`}
                        target="_blank"
                        rel="noreferrer"
                        className="inline-flex items-center text-xs text-sky-400 hover:text-sky-300 font-medium"
                      >
                        <Download className="w-3.5 h-3.5 mr-1" />
                        Download
                      </a>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
