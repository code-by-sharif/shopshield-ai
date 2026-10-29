import { useState, useRef } from 'react';
import { Navbar } from './components/Navbar';
import { HeroInput } from './components/HeroInput';
import { AnalysisLoading } from './components/AnalysisLoading';
import { ResultsDashboard } from './components/ResultsDashboard';
import { ErrorStateCard } from './components/ErrorStateCard';
import { Footer } from './components/Footer';
import type { AnalyzeResponse, UIState } from './types';
import { analyzeProductUrl } from './services/api';

export function App() {
  const [uiState, setUiState] = useState<UIState>('INITIAL');
  const [activeUrl, setActiveUrl] = useState<string>('');
  const [analysisResult, setAnalysisResult] = useState<AnalyzeResponse | null>(null);
  const [clientErrorMessage, setClientErrorMessage] = useState<string | null>(null);

  const abortControllerRef = useRef<AbortController | null>(null);

  const handleStartAnalysis = async (url: string) => {
    setActiveUrl(url);
    setClientErrorMessage(null);
    setUiState('ANALYZING');

    const controller = new AbortController();
    abortControllerRef.current = controller;

    try {
      const result = await analyzeProductUrl(url, controller.signal);
      setAnalysisResult(result);

      if (result.analysis_status === 'BLOCKED' || result.error_code === 'ACCESS_RESTRICTED') {
        setUiState('BLOCKED');
      } else if (result.analysis_status === 'ERROR' || result.error_code) {
        setUiState('ERROR');
      } else {
        setUiState('SUCCESS');
      }
    } catch (err: any) {
      if (err.name === 'AbortError') {
        setUiState('INITIAL');
        return;
      }
      setClientErrorMessage(err.message || 'Network request failed. Is the backend server running?');
      setUiState('ERROR');
    } finally {
      abortControllerRef.current = null;
    }
  };

  const handleCancelAnalysis = () => {
    if (abortControllerRef.current) {
      abortControllerRef.current.abort();
    }
    setUiState('INITIAL');
  };

  const handleReset = () => {
    if (abortControllerRef.current) {
      abortControllerRef.current.abort();
    }
    setUiState('INITIAL');
    setActiveUrl('');
    setAnalysisResult(null);
    setClientErrorMessage(null);
  };

  return (
    <div className="min-h-screen flex flex-col bg-navy-950 text-slate-100 selection:bg-brand-500/30 selection:text-brand-accent">
      <Navbar onReset={handleReset} />

      <main className="flex-1">
        {uiState === 'INITIAL' && (
          <HeroInput
            onSubmit={handleStartAnalysis}
            isLoading={false}
          />
        )}

        {uiState === 'ANALYZING' && (
          <AnalysisLoading
            url={activeUrl}
            onCancel={handleCancelAnalysis}
          />
        )}

        {uiState === 'SUCCESS' && analysisResult && (
          <ResultsDashboard
            data={analysisResult}
            onReset={handleReset}
          />
        )}

        {(uiState === 'ERROR' || uiState === 'BLOCKED') && (
          <ErrorStateCard
            status={uiState}
            errorCode={analysisResult?.error_code || (uiState === 'BLOCKED' ? 'ACCESS_RESTRICTED' : 'FETCH_ERROR')}
            errorMessage={analysisResult?.error_message || clientErrorMessage}
            submittedUrl={activeUrl}
            onReset={handleReset}
          />
        )}
      </main>

      <Footer />
    </div>
  );
}

export default App;
