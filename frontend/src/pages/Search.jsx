import { useState } from 'react';
import { Search as SearchIcon, Download, Loader2, Zap, ExternalLink, FileText, Sparkles, ShieldCheck } from 'lucide-react';
import { legalQuery, exportToDOCX } from '@/services/api';
import Card from '@/components/Card';
import Button from '@/components/Button';
import Input from '@/components/Input';
import MarkdownRenderer from '@/components/MarkdownRenderer';
import VoiceInputButton from '@/components/VoiceInputButton';
import ListenButton from '@/components/ListenButton';
import SaveToWorkspaceButton from '@/components/SaveToWorkspaceButton';
import CaseTimeline from '@/components/CaseTimeline';
import AnswerModeSelector from '@/components/AnswerModeSelector';

const SUGGESTIONS = [
  'Article 21 right to life and personal liberty',
  'Kesavananda Bharati case basic structure doctrine',
  'Section 302 IPC punishment for murder',
  'Maneka Gandhi v Union of India 1978',
];

export default function Search() {
  const [query, setQuery]               = useState('');
  const [languageCode, setLanguageCode] = useState(null);
  const [sourceUrl, setSourceUrl]       = useState(null);
  const [answerMode, setAnswerMode]     = useState('student');
  const [result, setResult]             = useState(null);
  const [loading, setLoading]           = useState(false);
  const [dynamicRagActive, setDynamicRagActive] = useState(false);
  const [exportLoading, setExportLoading] = useState(false);
  const [error, setError]               = useState('');

  const handleSearch = async (
    q = query,
    queryLanguageCode = languageCode,
    selectedSourceUrl = sourceUrl,
    selectedAnswerMode = answerMode,
  ) => {
    if (!q.trim()) return;
    setQuery(q);
    setLanguageCode(queryLanguageCode);
    setSourceUrl(selectedSourceUrl);
    setAnswerMode(selectedAnswerMode);
    setLoading(true);
    setDynamicRagActive(false);
    setError('');
    setResult(null);

    const timer = setTimeout(() => setDynamicRagActive(true), 2000);

    try {
      const data = await legalQuery(q, queryLanguageCode, selectedSourceUrl, selectedAnswerMode);
      setResult(data);
      if (data.sources?.some(s => s.fetched_live)) setDynamicRagActive(true);
    } catch (err) {
      setError('Something went wrong. Please try again.');
      console.error('Search error:', err);
    } finally {
      clearTimeout(timer);
      setLoading(false);
      setTimeout(() => setDynamicRagActive(false), 4000);
    }
  };

  const handleSubmit = (e) => { e.preventDefault(); handleSearch(); };

  const handleExport = async () => {
    setExportLoading(true);
    try {
      const blob = await exportToDOCX(
        query,
        result?.metadata?.language?.code || languageCode,
        answerMode,
      );
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `${query.replace(/\s+/g, '_')}.docx`;
      a.click();
      window.URL.revokeObjectURL(url);
    } catch (err) {
      console.error('Export error:', err);
    } finally {
      setExportLoading(false);
    }
  };

  const timelineSource = result?.sources?.find((source) => source.title_verified && source.url);

  return (
    <div className="min-h-screen bg-surface py-10 px-4">
      <div className="max-w-4xl mx-auto">

        {/* Header */}
        <div className="text-center mb-10 animate-slide-up">
          <div className="inline-flex items-center justify-center w-12 h-12 rounded-2xl bg-gradient-to-br from-blue-500 to-indigo-600 mb-4 shadow-glow-sm">
            <SearchIcon className="h-6 w-6 text-white" />
          </div>
          <h1 className="text-3xl font-bold text-white">Legal Case Search</h1>
          <p className="text-slate-400 mt-2 text-sm">Search Indian case law, constitutional articles, and IPC sections</p>
        </div>

        {/* Search box */}
        <Card className="mb-6 p-6">
          <form onSubmit={handleSubmit} className="flex gap-3">
            <Input
              value={query}
              onChange={(e) => {
                setQuery(e.target.value);
                setLanguageCode(null);
                setSourceUrl(null);
              }}
              placeholder="e.g. Article 21 right to life, Section 302 IPC murder..."
              icon={<SearchIcon className="h-4 w-4" />}
              className="flex-1"
            />
            <VoiceInputButton
              disabled={loading}
              onTranscription={(transcript, detectedCode) => {
                setQuery(transcript);
                setLanguageCode(detectedCode);
                setSourceUrl(null);
              }}
            />
            <Button type="submit" disabled={loading} size="md" className="flex-shrink-0 px-5">
              {loading
                ? <Loader2 className="h-4 w-4 animate-spin" />
                : <><SearchIcon className="h-4 w-4" /> Search</>
              }
            </Button>
          </form>

          <AnswerModeSelector
            value={answerMode}
            disabled={loading}
            className="mt-4"
            onChange={(mode) => {
              if (result) {
                handleSearch(query, languageCode, sourceUrl, mode);
              } else {
                setAnswerMode(mode);
              }
            }}
          />

          {/* Suggestions */}
          {!result && !loading && (
            <div className="mt-4">
              <p className="text-xs text-slate-500 mb-2.5 font-medium uppercase tracking-wide">Try searching</p>
              <div className="flex flex-wrap gap-2">
                {SUGGESTIONS.map((s) => (
                  <button
                    key={s}
                    onClick={() => handleSearch(s, null, null, answerMode)}
                    className="text-xs px-3 py-1.5 rounded-lg bg-surface-raised border border-surface-border text-slate-400 hover:text-primary-300 hover:border-primary-500/40 transition-all duration-200"
                  >
                    {s}
                  </button>
                ))}
              </div>
            </div>
          )}

          {/* Dynamic RAG banner */}
          {dynamicRagActive && (
            <div className="mt-4 flex items-center gap-2.5 text-sm text-yellow-300 bg-yellow-400/8 border border-yellow-400/20 px-4 py-2.5 rounded-xl animate-fade-in">
              <Zap className="h-4 w-4 animate-bounce-subtle flex-shrink-0" />
              <span>Dynamic RAG active — fetching latest documents from Indian Kanoon &amp; BareActs...</span>
            </div>
          )}
        </Card>

        {/* Error */}
        {error && (
          <Card className="mb-6 border-red-500/20 bg-red-500/5 p-5">
            <p className="text-red-400 text-sm">{error}</p>
          </Card>
        )}

        {/* Loading skeleton */}
        {loading && (
          <Card className="p-6 animate-fade-in">
            <div className="flex items-center gap-3 mb-6">
              <Sparkles className="h-5 w-5 text-primary-400 animate-pulse" />
              <p className="text-slate-400 text-sm">Analysing your query and retrieving relevant legal documents...</p>
            </div>
            <div className="space-y-3">
              {[80, 65, 90, 55, 70].map((w, i) => (
                <div key={i} className={`h-3 rounded-full skeleton`} style={{ width: `${w}%` }} />
              ))}
            </div>
          </Card>
        )}

        {/* Results */}
        {result && !loading && (
          <Card className="animate-slide-up">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 p-6 pb-0">
              <div>
                <h2 className="text-lg font-semibold text-slate-100">Results</h2>
                <p className="text-xs text-slate-500 mt-0.5">&quot;{query}&quot;</p>
                {result.metadata?.language?.name && (
                  <p className="text-xs text-emerald-400/80 mt-1">
                    Detected language: {result.metadata.language.name}
                    {result.metadata.language.answer_translated ? ' · answer translated' : ''}
                  </p>
                )}
              </div>
              <div className="flex items-center gap-2">
                <ListenButton
                  content={result.answer}
                  languageCode={result.metadata?.language?.code || languageCode || 'en'}
                />
                <SaveToWorkspaceButton
                  title={query}
                  content={result.answer}
                  itemType="case_research"
                  sources={result.sources || []}
                />
                <Button onClick={handleExport} variant="outline" size="sm" disabled={exportLoading}>
                  {exportLoading
                    ? <><Loader2 className="h-3.5 w-3.5 animate-spin" /> Exporting...</>
                    : <><Download className="h-3.5 w-3.5" /> Export DOCX</>
                  }
                </Button>
              </div>
            </div>

            <div className="p-6 pt-5">
              <MarkdownRenderer content={result.answer} />
              {timelineSource && (
                <CaseTimeline
                  caseName={timelineSource.case_name || query}
                  sourceUrl={timelineSource.url}
                />
              )}
            </div>

            {result.metadata?.case_disambiguations?.length > 0 && (
              <div className="px-6 pb-6 pt-0">
                <div className="border border-amber-500/25 bg-amber-500/5 rounded-xl p-4">
                  <p className="text-sm font-semibold text-amber-200">Select the exact judgment</p>
                  <p className="text-xs text-amber-100/70 mt-1 mb-3">
                    Multiple title-verified proceedings match this case. Select a court and date so AutoCase does not guess.
                  </p>
                  <div className="space-y-2">
                    {result.metadata.case_disambiguations.flatMap((disambiguation) => (
                      disambiguation.candidates.map((candidate) => (
                        <button
                          key={candidate.url}
                          type="button"
                          onClick={() => handleSearch(candidate.case_name, languageCode, candidate.url)}
                          className="w-full text-left p-3 rounded-lg bg-surface-raised border border-surface-border hover:border-primary-500/50 hover:bg-primary-500/5 transition-colors"
                        >
                          <div className="flex items-start gap-2">
                            <ShieldCheck className="h-4 w-4 text-emerald-400 mt-0.5 flex-shrink-0" />
                            <div>
                              <p className="text-sm text-slate-200 font-medium">{candidate.case_name}</p>
                              <p className="text-xs text-slate-500 mt-1">
                                {[candidate.court, candidate.decision_date].filter(Boolean).join(' · ') || 'Indian Kanoon verified judgment'}
                              </p>
                            </div>
                          </div>
                        </button>
                      ))
                    ))}
                  </div>
                </div>
              </div>
            )}

            {/* Sources */}
            {result.sources?.length > 0 && (
              <div className="px-6 pb-6 pt-0">
                <div className="border-t border-surface-border pt-5">
                  <h3 className="text-sm font-semibold text-slate-300 mb-3 flex items-center gap-2">
                    <FileText className="h-4 w-4 text-slate-500" />
                    Sources ({result.sources.length})
                  </h3>
                  <div className="space-y-2">
                    {result.sources.map((source, idx) => (
                      <div key={idx} className="flex items-start gap-3 p-3 rounded-xl bg-surface-raised/60 border border-surface-border">
                        <div className="flex-1 min-w-0">
                          <div className="flex items-center gap-2 flex-wrap">
                            {source.fetched_live && (
                              <span className="inline-flex items-center gap-1 px-2 py-0.5 bg-emerald-500/10 text-emerald-400 text-xs rounded-lg border border-emerald-500/20 font-medium">
                                <Zap className="h-3 w-3" /> Live
                              </span>
                            )}
                            <span className="text-sm font-medium text-slate-200 truncate">
                              {source.case_name || source.act_name || source.title || 'Legal Document'}
                            </span>
                          </div>
                          {source.source && (
                            <p className="text-xs text-slate-500 mt-0.5">{source.source}</p>
                          )}
                        </div>
                        {source.url && (
                          <a
                            href={source.url}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="text-slate-500 hover:text-primary-400 transition-colors flex-shrink-0"
                          >
                            <ExternalLink className="h-3.5 w-3.5" />
                          </a>
                        )}
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            )}
          </Card>
        )}
      </div>
    </div>
  );
}
