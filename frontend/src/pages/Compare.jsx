import { useState } from 'react';
import { GitCompare, Loader2, ArrowLeftRight, Sparkles, AlertCircle } from 'lucide-react';
import { compareCases } from '@/services/api';
import Card from '@/components/Card';
import Button from '@/components/Button';
import Input from '@/components/Input';
import MarkdownRenderer from '@/components/MarkdownRenderer';

const EXAMPLE_PAIRS = [
  ['Maneka Gandhi v Union of India', 'A.K. Gopalan v State of Madras'],
  ['Kesavananda Bharati v State of Kerala', 'Minerva Mills v Union of India'],
];

export default function Compare() {
  const [case1, setCase1] = useState('');
  const [case2, setCase2] = useState('');
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError]   = useState('');

  const handleCompare = async (e) => {
    e?.preventDefault();
    if (!case1.trim() || !case2.trim()) return;
    setLoading(true);
    setError('');
    setResult(null);
    try {
      const data = await compareCases(case1, case2);
      setResult(data);
    } catch (err) {
      setError('Comparison failed. Please try again.');
      console.error('Comparison error:', err);
    } finally {
      setLoading(false);
    }
  };

  const fillExample = (pair) => {
    setCase1(pair[0]);
    setCase2(pair[1]);
    setResult(null);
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
                  onChange={(e) => setCase1(e.target.value)}
                  placeholder="e.g. Maneka Gandhi v Union of India"
                />
                <div className="hidden md:flex absolute -right-6 top-9 items-center justify-center w-8 h-8 rounded-full bg-surface border border-surface-border z-10">
                  <ArrowLeftRight className="h-3.5 w-3.5 text-slate-500" />
                </div>
              </div>
              <Input
                label="Case 2"
                value={case2}
                onChange={(e) => setCase2(e.target.value)}
                placeholder="e.g. A.K. Gopalan v State of Madras"
              />
            </div>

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
              </div>
              <GitCompare className="h-5 w-5 text-violet-400" />
            </div>
            <div className="p-6">
              <MarkdownRenderer content={result.answer} />
            </div>
          </Card>
        )}
      </div>
    </div>
  );
}
