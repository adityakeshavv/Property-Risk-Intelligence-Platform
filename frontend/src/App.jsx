import React, { useState, useEffect } from 'react';
import Navbar from './components/Navbar';
import ExposureGrid from './components/ExposureGrid';
import DocumentManager from './components/DocumentManager';
import ValidationIssuesView from './components/ValidationIssuesView';
import ProvenanceInspector from './components/ProvenanceInspector';
import { Sparkles, AlertCircle, CheckCircle2 } from 'lucide-react';

export default function App() {
  const [portfolios, setPortfolios] = useState([]);
  const [currentPortfolio, setCurrentPortfolio] = useState(null);
  const [properties, setProperties] = useState([]);
  const [documents, setDocuments] = useState([]);
  const [issues, setIssues] = useState([]);
  const [qualityBreakdown, setQualityBreakdown] = useState(null);
  const [activeTab, setActiveTab] = useState('exposure');
  const [selectedProperty, setSelectedProperty] = useState(null);
  const [isProcessing, setIsProcessing] = useState(false);
  const [notification, setNotification] = useState(null);

  const showNotification = (msg, type = 'success') => {
    setNotification({ msg, type });
    setTimeout(() => setNotification(null), 5000);
  };

  const fetchPortfolios = async () => {
    try {
      const res = await fetch('/api/portfolios');
      if (!res.ok) throw new Error('Failed to fetch portfolios');
      const data = await res.json();
      setPortfolios(data);
      if (data.length > 0) {
        if (!currentPortfolio || !data.some(p => p.id === currentPortfolio.id)) {
          setCurrentPortfolio(data[0]);
        } else {
          const updated = data.find(p => p.id === currentPortfolio.id);
          setCurrentPortfolio(updated);
        }
      }
    } catch (err) {
      console.error(err);
      showNotification('Could not connect to backend API server.', 'error');
    }
  };

  const fetchPortfolioData = async (portfolioId) => {
    if (!portfolioId) return;
    try {
      const [propsRes, docsRes, issuesRes, scoreRes] = await Promise.all([
        fetch(`/api/portfolios/${portfolioId}/properties`),
        fetch(`/api/portfolios/${portfolioId}/documents`),
        fetch(`/api/portfolios/${portfolioId}/issues`),
        fetch(`/api/portfolios/${portfolioId}/quality-score`)
      ]);

      if (propsRes.ok) {
        setProperties(await propsRes.json());
      }
      if (docsRes.ok) {
        setDocuments(await docsRes.json());
      }
      if (issuesRes.ok) {
        setIssues(await issuesRes.json());
      }
      if (scoreRes.ok) {
        setQualityBreakdown(await scoreRes.json());
      }
    } catch (err) {
      console.error(err);
      showNotification('Failed to fetch portfolio data', 'error');
    }
  };

  useEffect(() => {
    fetchPortfolios();
  }, []);

  useEffect(() => {
    if (currentPortfolio) {
      fetchPortfolioData(currentPortfolio.id);
    }
  }, [currentPortfolio?.id]);

  const handleSelectPortfolio = (id) => {
    const found = portfolios.find(p => p.id === id);
    if (found) {
      setCurrentPortfolio(found);
      setSelectedProperty(null);
    }
  };

  const handleSeedSample = async () => {
    setIsProcessing(true);
    showNotification('Seeding sample portfolio (Apex 2026) and running validation & scoring...', 'info');
    try {
      const res = await fetch('/api/portfolios/seed-sample', { method: 'POST' });
      if (!res.ok) throw new Error('Seeding failed');
      const seeded = await res.json();
      await fetchPortfolios();
      setCurrentPortfolio(seeded);
      await fetchPortfolioData(seeded.id);
      showNotification(`Seeded ${seeded.name}: ${seeded.property_count} properties, ${seeded.open_issues_count} exceptions flagged.`);
    } catch (err) {
      console.error(err);
      showNotification('Failed to seed sample portfolio', 'error');
    } finally {
      setIsProcessing(false);
    }
  };

  const handleUploadFile = async (file) => {
    if (!currentPortfolio) return;
    const formData = new FormData();
    formData.append('file', file);

    try {
      const res = await fetch(`/api/portfolios/${currentPortfolio.id}/documents/upload`, {
        method: 'POST',
        body: formData
      });
      if (!res.ok) throw new Error('Upload failed');
      showNotification(`Uploaded ${file.name}. Click 'Run Ingestion Pipeline' to parse & validate.`);
      await fetchPortfolioData(currentPortfolio.id);
    } catch (err) {
      console.error(err);
      showNotification(`Upload failed for ${file.name}`, 'error');
    }
  };

  const handleProcessPortfolio = async () => {
    if (!currentPortfolio) return;
    setIsProcessing(true);
    try {
      const res = await fetch(`/api/portfolios/${currentPortfolio.id}/process`, { method: 'POST' });
      if (!res.ok) throw new Error('Processing failed');
      const result = await res.json();
      showNotification(result.message);
      await fetchPortfolios();
      await fetchPortfolioData(currentPortfolio.id);
    } catch (err) {
      console.error(err);
      showNotification('Ingestion pipeline failed', 'error');
    } finally {
      setIsProcessing(false);
    }
  };

  const handleRevalidatePortfolio = async () => {
    if (!currentPortfolio) return;
    setIsProcessing(true);
    try {
      const res = await fetch(`/api/portfolios/${currentPortfolio.id}/validate`, { method: 'POST' });
      if (!res.ok) throw new Error('Validation failed');
      const result = await res.json();
      showNotification(
        `Validation complete: ${result.total_issues_detected} exceptions flagged. Quality Score: ${result.quality_breakdown.overall_quality_score}%`
      );
      await fetchPortfolios();
      await fetchPortfolioData(currentPortfolio.id);
    } catch (err) {
      console.error(err);
      showNotification('Validation pass failed', 'error');
    } finally {
      setIsProcessing(false);
    }
  };

  const handleSelectProperty = async (propertyId) => {
    try {
      const res = await fetch(`/api/properties/${propertyId}`);
      if (!res.ok) throw new Error('Failed to fetch property details');
      const data = await res.json();
      setSelectedProperty(data);
    } catch (err) {
      console.error(err);
      showNotification('Failed to load property details', 'error');
    }
  };

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 flex flex-col font-sans">
      <Navbar
        portfolios={portfolios}
        currentPortfolio={currentPortfolio}
        onSelectPortfolio={handleSelectPortfolio}
        onSeedSample={handleSeedSample}
        activeTab={activeTab}
        onTabChange={setActiveTab}
        isProcessing={isProcessing}
      />

      {/* Notification Toast */}
      {notification && (
        <div className="fixed bottom-4 right-4 z-50">
          <div
            className={`flex items-center space-x-2 px-4 py-2.5 rounded-lg shadow-xl border text-sm ${
              notification.type === 'error'
                ? 'bg-rose-950 border-rose-800 text-rose-200'
                : notification.type === 'info'
                ? 'bg-sky-950 border-sky-800 text-sky-200'
                : 'bg-emerald-950 border-emerald-800 text-emerald-200'
            }`}
          >
            {notification.type === 'error' ? (
              <AlertCircle className="w-4 h-4 flex-shrink-0" />
            ) : (
              <CheckCircle2 className="w-4 h-4 flex-shrink-0" />
            )}
            <span>{notification.msg}</span>
          </div>
        </div>
      )}

      {/* Main Content Area */}
      <main className="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 lg:px-8 py-6">
        {portfolios.length === 0 ? (
          <div className="text-center py-20 bg-slate-900/60 rounded-2xl border border-slate-800 p-8 max-w-xl mx-auto shadow-xl">
            <div className="p-3 bg-sky-500/10 rounded-full w-14 h-14 mx-auto flex items-center justify-center text-sky-400 mb-4 border border-sky-500/20">
              <Sparkles className="w-7 h-7" />
            </div>
            <h2 className="text-xl font-bold text-white">Welcome to Nebula9.ai Platform</h2>
            <p className="text-sm text-slate-400 mt-2">
              No commercial property portfolios loaded yet. Seed the synthetic benchmark portfolio to explore multi-format ingestion, validation diagnostics, and 4-factor data quality scoring.
            </p>
            <button
              onClick={handleSeedSample}
              disabled={isProcessing}
              className="mt-6 inline-flex items-center px-5 py-2.5 rounded-xl font-semibold bg-gradient-to-r from-sky-600 to-indigo-600 hover:from-sky-500 hover:to-indigo-500 text-white shadow-lg shadow-sky-600/20 transition"
            >
              <Sparkles className="w-4 h-4 mr-2" />
              {isProcessing ? 'Seeding Apex Portfolio...' : 'Seed Sample Portfolio (Apex 2026)'}
            </button>
          </div>
        ) : activeTab === 'exposure' ? (
          <ExposureGrid
            properties={properties}
            qualityBreakdown={qualityBreakdown}
            onSelectProperty={handleSelectProperty}
            selectedPropertyId={selectedProperty?.id}
          />
        ) : activeTab === 'validation' ? (
          <ValidationIssuesView
            issues={issues}
            qualityBreakdown={qualityBreakdown}
            onInspectProperty={handleSelectProperty}
            onRevalidate={handleRevalidatePortfolio}
            isValidating={isProcessing}
          />
        ) : (
          <DocumentManager
            portfolio={currentPortfolio}
            documents={documents}
            onUploadFile={handleUploadFile}
            onProcessPortfolio={handleProcessPortfolio}
            isProcessing={isProcessing}
          />
        )}
      </main>

      {/* Slide-in Evidence & Traceability Drawer */}
      {selectedProperty && (
        <ProvenanceInspector
          property={selectedProperty}
          onClose={() => setSelectedProperty(null)}
        />
      )}

      {/* Footer */}
      <footer className="border-t border-slate-900 bg-slate-950 py-4 px-6 text-center text-xs text-slate-500">
        Nebula9.ai Commercial Property Risk Data Intelligence Platform • Phase 2 Validation, Duplicate Detection & Quality Scoring
      </footer>
    </div>
  );
}
