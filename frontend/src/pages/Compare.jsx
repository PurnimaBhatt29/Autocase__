import { useState } from 'react';
import { GitCompare, Loader2, ArrowLeftRight, Sparkles, AlertCircle, ExternalLink, FileText, ShieldCheck } from 'lucide-react';
import { compareCases } from '@/services/api';
import Card from '@/components/Card';
import Button from '@/components/Button';
import Input from '@/components/Input';
import MarkdownRenderer from '@/components/MarkdownRenderer';
import VoiceInputButton from '@/components/VoiceInputButton';
import ListenButton from '@/components/ListenButton';
import SaveToWorkspaceButton from '@/components/SaveToWorkspaceButton';
import AnswerModeSelector from '@/components/AnswerModeSelector';

const EXAMPLE_PAIRS = [
  ['Maneka Gandhi v Union of India', 'A.K. Gopalan v State of Madras'],
  ['Kesavananda Bharati v State of Kerala', 'Minerva Mills v Union of India'],
];

export default function Compare() {
  const [case1, setCase1] = useState('');
  const [case2, setCase2] = useState('');
  const [case1SourceUrl, setCase1SourceUrl] = useState(null);
  const [case2SourceUrl, setCase2SourceUrl] = useState(null);
  const [case1LanguageCode, setCase1LanguageCode] = useState(null);
  const [case2LanguageCode, setCase2LanguageCode] = useState(null);
  const [answerMode, setAnswerMode] = useState('student');
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError]   = useState('');

  const runComparison = async ({
    nextCase1 = case1,
    nextCase2 = case2,
    nextCase1SourceUrl = case1SourceUrl,
    nextCase2SourceUrl = case2SourceUrl,
    nextCase1LanguageCode = case1LanguageCode,
    nextCase2LanguageCode = case2LanguageCode,
    nextAnswerMode = answerMode,
  } = {}) => {
    if (!nextCase1.trim() || !nextCase2.trim()) return;
    setLoading(true);
    setAnswerMode(nextAnswerMode);
    setError('');
    setResult(null);
    try {
      const data = await compareCases(
        nextCase1,
        nextCase2,
        nextCase1SourceUrl,
        nextCase2SourceUrl,
        nextCase1LanguageCode,
        nextCase2LanguageCode,
        nextAnswerMode,
      );
      setResult(data);
    } catch (err) {
      setError('Comparison failed. Please try again.');
      console.error('Comparison error:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleCompare = (e) => {
    e?.preventDefault();
    runComparison();
  };

  const fillExample = (pair) => {
    setCase1(pair[0]);
    setCase2(pair[1]);
    setCase1SourceUrl(null);
    setCase2SourceUrl(null);
    setCase1LanguageCode(null);
    setCase2LanguageCode(null);
    setResult(null);
  };

  const selectVerifiedJudgment = (position, candidate) => {
    if (position === 'case1') {
      setCase1(candidate.case_name);
      setCase1SourceUrl(candidate.url);
      runComparison({
        nextCase1: candidate.case_name,
        nextCase1SourceUrl: candidate.url,
      });
      return;
    }
    setCase2(candidate.case_name);
    setCase2SourceUrl(candidate.url);
    runComparison({
      nextCase2: candidate.case_name,
      nextCase2SourceUrl: candidate.url,
    });
  };

  return (
    <div className="min-h-screen bg-surface py-10 px-4">
      <div className="max-w-5xl mx-auto">

        {/* Header */}
        <div className="text-center mb-10 animate-slide-up">
          <div className="inline-flex items-center justify-center w-12 h-12 rounded-2xl bg-gradient-to-br from-violet-500 to-purple-600 mb-4 shadow-[0_0_20px_rgba(139,92,246,0.3)]">
            <GitCompare className="h-6 w-6 text-white" />
          </div>
          <h1 className="text-3xl font-bold text-white">Compare Cases</h1>
          <p className="text-slate-400 mt-2 text-sm">Side-by-side AI analysis of two legal cases</p>
        </div>

        {/* Input card */}
        <Card className="mb-6 p-6">
          <form onSubmit={handleCompare} className="space-y-5">
            <div className="grid md:grid-cols-2 gap-4">
              <div className="relative">
                <Input
                  label="Case 1"
                  value={case1}
                  onChange={(e) => {
                    setCase1(e.target.value);
                    setCase1SourceUrl(null);
                    setCase1LanguageCode(null);
                  }}
                  placeholder="e.g. Maneka Gandhi v Union of India"
                  className="pr-14"
                />
                <div className="absolute right-2 top-8 z-10">
                  <VoiceInputButton
                    className="w-9 h-9 rounded-lg"
                    disabled={loading}
                    onTranscription={(transcript, detectedCode) => {
                      setCase1(transcript);
                      setCase1SourceUrl(null);
                      setCase1LanguageCode(detectedCode);
                    }}
                  />
                </div>
                <div className="hidden md:flex absolute -right-6 top-9 items-center justify-center w-8 h-8 rounded-full bg-surface border border-surface-border z-10">
                  <ArrowLeftRight className="h-3.5 w-3.5 text-slate-500" />
                </div>
              </div>
              <div className="relative">
                <Input
                  label="Case 2"
                  value={case2}
                  onChange={(e) => {
                    setCase2(e.target.value);
                    setCase2SourceUrl(null);
                    setCase2LanguageCode(null);
                  }}
                  placeholder="e.g. A.K. Gopalan v State of Madras"
                  className="pr-14"
                />
                <div className="absolute right-2 top-8">
                  <VoiceInputButton
                    className="w-9 h-9 rounded-lg"
                    disabled={loading}
                    onTranscription={(transcript, detectedCode) => {
                      setCase2(transcript);
                      setCase2SourceUrl(null);
                      setCase2LanguageCode(detectedCode);
                    }}
                  />
                </div>
              </div>
            </div>

            <AnswerModeSelector
              value={answerMode}
              disabled={loading}
              onChange={(mode) => {
                if (result) {
                  runComparison({ nextAnswerMode: mode });
                } else {
                  setAnswerMode(mode);
                }
              }}
            />

            {/* Example pairs */}
            <div>
              <p className="text-xs text-slate-500 mb-2 font-medium uppercase tracking-wide">Quick examples</p>
              <div className="flex flex-wrap gap-2">
                {EXAMPLE_PAIRS.map((pair, i) => (
                  <button
                    key={i}
                    type="button"
                    onClick={() => fillExample(pair)}
                    className="text-xs px-3 py-1.5 rounded-lg bg-surface-raised border border-surface-border text-slate-400 hover:text-violet-300 hover:border-violet-500/40 transition-all duration-200"
                  >
                    {pair[0].split(' ').slice(0,2).join(' ')} vs {pair[1].split(' ').slice(0,2).join(' ')}
                  </button>
                ))}
              </div>
            </div>

            <Button
              type="submit"
              disabled={loading || !case1.trim() || !case2.trim()}
              className="w-full bg-gradient-to-r from-violet-600 to-purple-600 hover:from-violet-500 hover:to-purple-500 shadow-[0_0_20px_rgba(139,92,246,0.25)]"
              size="lg"
            >
              {loading
                ? <><Loader2 className="h-4 w-4 animate-spin" /> Comparing cases...</>
                : <><GitCompare className="h-4 w-4" /> Compare Cases</>
              }
            </Button>
          </form>
        </Card>

        {/* Error */}
        {error && (
          <Card className="mb-6 border-red-500/20 bg-red-500/5 p-4">
            <div className="flex items-center gap-2 text-red-400 text-sm">
              <AlertCircle className="h-4 w-4 flex-shrink-0" />
              {error}
            </div>
          </Card>
        )}

        {/* Loading skeleton */}
        {loading && (
          <Card className="p-6 animate-fade-in">
            <div className="flex items-center gap-3 mb-6">
              <Sparkles className="h-5 w-5 text-violet-400 animate-pulse" />
              <p className="text-slate-400 text-sm">Analysing both cases and generating a detailed comparison...</p>
            </div>
            <div className="grid md:grid-cols-2 gap-6">
              {[0, 1].map((col) => (
                <div key={col} className="space-y-3">
                  <div className="h-4 w-1/2 rounded-full skeleton" />
                  {[90, 70, 80, 60, 75].map((w, i) => (
                    <div key={i} className="h-2.5 rounded-full skeleton" style={{ width: `${w}%` }} />
                  ))}
                </div>
              ))}
            </div>
          </Card>
        )}

        {/* Results */}
        {result && !loading && (
          <Card className="animate-slide-up">
            <div className="p-6 pb-0 flex items-center gap-3 border-b border-surface-border mb-0">
              <div className="flex-1">
                <h2 className="text-lg font-semibold text-slate-100">Comparison Results</h2>
                <p className="text-xs text-slate-500 mt-0.5">
                  <span className="text-slate-300">{case1}</span>
                  <span className="mx-2 text-slate-600">vs</span>
                  <span className="text-slate-300">{case2}</span>
                </p>
                {result.metadata?.language?.name && (
                  <p className="text-xs text-emerald-400/80 mt-1">
                    Detected language: {result.metadata.language.name}
                    {result.metadata.language.answer_translated ? ' · comparison translated' : ''}
                  </p>
                )}
              </div>
              <div className="flex items-center gap-3">
                <ListenButton
                  content={result.answer}
                  languageCode={result.metadata?.language?.code || case1LanguageCode || case2LanguageCode || 'en'}
                />
                <SaveToWorkspaceButton
                  title={`${case1} vs ${case2}`}
                  content={result.answer}
                  itemType="case_comparison"
                  sources={result.sources || []}
                />
                <GitCompare className="h-5 w-5 text-violet-400" />
              </div>
            </div>
            <div className="p-6">
              <MarkdownRenderer content={result.answer} />
            </div>
            {result.metadata?.case_disambiguations?.length > 0 && (
              <div className="px-6 pb-6 pt-0">
                <div className="border border-amber-500/25 bg-amber-500/5 rounded-xl p-4">
                  <p className="text-sm font-semibold text-amber-200">Select the exact judgment</p>
                  <p className="text-xs text-amber-100/70 mt-1 mb-3">
                    Multiple verified judgments have similar party names. Choose the court and decision date; AutoCase will not guess.
                  </p>
                  <div className="space-y-2">
                    {result.metadata.case_disambiguations.map((disambiguation) => (
                      <div key={disambiguation.position} className="space-y-2">
                        <p className="text-xs text-slate-400">
                          {disambiguation.position === 'case1' ? 'Case 1' : 'Case 2'}: {disambiguation.requested_case_name}
                        </p>
                        {disambiguation.candidates.map((candidate) => (
                          <button
                            key={candidate.url}
                            type="button"
                            onClick={() => selectVerifiedJudgment(disambiguation.position, candidate)}
                            className="w-full text-left p-3 rounded-lg bg-surface-raised border border-surface-border hover:border-violet-500/50 hover:bg-violet-500/5 transition-colors"
                          >
                            <p className="text-sm text-slate-200 font-medium">{candidate.case_name}</p>
                            <p className="text-xs text-slate-500 mt-1">
                              {[candidate.court, candidate.decision_date].filter(Boolean).join(' · ') || 'Indian Kanoon verified judgment'}
                            </p>
                          </button>
                        ))}
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            )}
            {result.sources?.length > 0 && (
              <div className="px-6 pb-6 pt-0">
                <div className="border-t border-surface-border pt-5">
                  <h3 className="text-sm font-semibold text-slate-300 mb-3 flex items-center gap-2">
                    <FileText className="h-4 w-4 text-slate-500" />
                    Verified judgment sources ({result.sources.length})
                  </h3>
                  <div className="space-y-2">
                    {result.sources.map((source, idx) => (
                      <div key={`${source.url || source.case_name || 'source'}-${idx}`} className="flex items-start gap-3 p-3 rounded-xl bg-surface-raised/60 border border-surface-border">
                        <ShieldCheck className="h-4 w-4 text-emerald-400 mt-0.5 flex-shrink-0" />
                        <div className="flex-1 min-w-0">
                          <p className="text-sm font-medium text-slate-200 truncate">
                            {source.case_name || 'Verified judgment'}
                          </p>
                          <p className="text-xs text-slate-500 mt-0.5">
                            {source.source || 'Legal source'}{source.title_verified ? ' · title verified' : ''}
                          </p>
                          {source.requested_year_matches_source === false && (
                            <p className="text-xs text-amber-300 mt-1">
                              The requested year differs from this verified judgment date; the source title is used.
                            </p>
                          )}
                        </div>
                        {source.url && (
                          <a href={source.url} target="_blank" rel="noopener noreferrer" aria-label={`Open source ${idx + 1}`} className="text-slate-500 hover:text-violet-400 transition-colors flex-shrink-0">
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
