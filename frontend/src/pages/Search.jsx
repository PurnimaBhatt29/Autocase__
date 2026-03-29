import { useState } from 'react';
import { Search as SearchIcon, Download, Loader2, Zap } from 'lucide-react';
import { legalQuery, exportToDOCX } from '@/services/api';
import Card from '@/components/Card';
import Button from '@/components/Button';
import Input from '@/components/Input';

export default function Search() {
  const [query, setQuery] = useState('');
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [dynamicRagActive, setDynamicRagActive] = useState(false);

  const handleSearch = async (e) => {
    e.preventDefault();
    if (!query.trim()) return;

    setLoading(true);
    setDynamicRagActive(false);
    
    // Show Dynamic RAG indicator after 2 seconds (if still loading)
    const timer = setTimeout(() => {
      if (loading) {
        setDynamicRagActive(true);
      }
    }, 2000);

    try {
      const data = await legalQuery(query);
      setResult(data);
      
      // Check if any sources were fetched live
      const hasLiveFetch = data.sources?.some(s => s.fetched_live);
      if (hasLiveFetch) {
        setDynamicRagActive(true);
      }
    } catch (error) {
      console.error('Search error:', error);
    } finally {
      clearTimeout(timer);
      setLoading(false);
      setTimeout(() => setDynamicRagActive(false), 3000);
    }
  };

  const handleExport = async () => {
    try {
      const blob = await exportToDOCX(query);
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `${query.replace(/\s+/g, '_')}.docx`;
      a.click();
    } catch (error) {
      console.error('Export error:', error);
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 to-gray-50 py-12">
      <div className="max-w-4xl mx-auto px-4">
        <h1 className="text-4xl font-bold text-gray-900 mb-8 text-center">
          Legal Case Search
        </h1>

        <Card className="mb-8">
          <form onSubmit={handleSearch} className="flex gap-4">
            <Input
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search for legal cases, articles, or topics..."
              className="flex-1"
            />
            <Button type="submit" disabled={loading}>
              {loading ? (
                <Loader2 className="h-5 w-5 animate-spin" />
              ) : (
                <SearchIcon className="h-5 w-5" />
              )}
            </Button>
          </form>
          
          {dynamicRagActive && (
            <div className="mt-4 flex items-center gap-2 text-sm text-blue-600 bg-blue-50 p-3 rounded-lg">
              <Zap className="h-4 w-4 animate-pulse" />
              <span>Dynamic RAG: Fetching latest legal documents...</span>
            </div>
          )}
        </Card>

        {result && (
          <Card>
            <div className="flex justify-between items-start mb-6">
              <h2 className="text-2xl font-bold text-gray-800">Results</h2>
              <Button onClick={handleExport} variant="outline" className="flex items-center gap-2">
                <Download className="h-4 w-4" />
                Export
              </Button>
            </div>

            <div className="prose max-w-none">
              <div className="whitespace-pre-wrap text-gray-700 leading-relaxed">
                {result.answer}
              </div>
            </div>

            {result.sources && result.sources.length > 0 && (
              <div className="mt-8 pt-6 border-t">
                <h3 className="text-lg font-semibold text-gray-800 mb-4">Sources</h3>
                <div className="space-y-2">
                  {result.sources.map((source, idx) => (
                    <div key={idx} className="text-sm text-gray-600 bg-gray-50 p-3 rounded">
                      <div className="flex items-center gap-2">
                        {source.fetched_live && (
                          <span className="inline-flex items-center gap-1 px-2 py-1 bg-green-100 text-green-700 text-xs rounded">
                            <Zap className="h-3 w-3" />
                            Live
                          </span>
                        )}
                        <span className="font-medium">{source.case_name || source.article_name || 'Legal Document'}</span>
                      </div>
                      {source.source && <span className="ml-2 text-gray-500">• {source.source}</span>}
                    </div>
                  ))}
                </div>
              </div>
            )}
          </Card>
        )}
      </div>
    </div>
  );
}
