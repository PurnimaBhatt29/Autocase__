import { useState, useEffect } from 'react';
import { getHistory, deleteHistoryRecord } from '../services/api';
import MarkdownRenderer from '../components/MarkdownRenderer';
import { History, Trash2, ChevronDown, ChevronUp, ChevronLeft, ChevronRight } from 'lucide-react';

export default function ResearchHistory() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [page, setPage] = useState(1);
  const [expanded, setExpanded] = useState(null);

  const load = async (p = 1) => {
    setLoading(true);
    setError(null);
    try {
      const result = await getHistory(p, 20);
      setData(result);
      setPage(p);
      setExpanded(null);
    } catch {
      setError('Failed to load research history.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { load(1); }, []);

  const handleDelete = async (id) => {
    try {
      await deleteHistoryRecord(id);
      load(page);
    } catch {
      alert('Could not delete record.');
    }
  };

  return (
    <div className="max-w-4xl mx-auto px-4 py-8">
      <div className="flex items-center gap-3 mb-6">
        <History className="h-6 w-6 text-primary-400" />
        <h1 className="text-2xl font-semibold text-white">Research History</h1>
        {data && (
          <span className="text-sm text-slate-400 ml-auto">{data.total} records</span>
        )}
      </div>

      {loading && <p className="text-slate-400 text-sm">Loading history...</p>}
      {error && <p className="text-red-400 text-sm">{error}</p>}

      {!loading && data?.items?.length === 0 && (
        <div className="bg-surface-2 rounded-xl p-8 text-center">
          <History className="h-10 w-10 text-slate-600 mx-auto mb-3" />
          <p className="text-slate-400">No research history yet.</p>
        </div>
      )}

      <div className="space-y-3">
        {(data?.items || []).map((record) => (
          <div
            key={record.id}
            className="bg-surface-2 border border-white/5 rounded-xl overflow-hidden"
          >
            {/* Header row */}
            <div
              className="flex items-start gap-3 p-4 cursor-pointer hover:bg-white/5 transition"
              onClick={() => setExpanded(expanded === record.id ? null : record.id)}
            >
              <div className="flex-1 min-w-0">
                <p className="text-white font-medium truncate">{record.query}</p>
                <p className="text-slate-500 text-xs mt-1">
                  {new Date(record.created_at).toLocaleString()}
                  {record.sources?.length > 0 && (
                    <span className="ml-2 text-primary-400">
                      {record.sources.length} source{record.sources.length !== 1 ? 's' : ''}
                    </span>
                  )}
                </p>
              </div>
              <div className="flex gap-2 flex-shrink-0 items-center">
                <button
                  onClick={(e) => { e.stopPropagation(); handleDelete(record.id); }}
                  className="p-1.5 rounded-lg bg-red-700/10 hover:bg-red-700/30 text-red-400 transition"
                  title="Delete"
                >
                  <Trash2 className="h-3.5 w-3.5" />
                </button>
                {expanded === record.id
                  ? <ChevronUp className="h-4 w-4 text-slate-400" />
                  : <ChevronDown className="h-4 w-4 text-slate-400" />
                }
              </div>
            </div>

            {/* Expanded response */}
            {expanded === record.id && (
              <div className="border-t border-white/5 p-4">
                <MarkdownRenderer content={record.response} />
                {record.retrieval_meta && (
                  <div className="mt-4 text-xs text-slate-500 bg-surface rounded-lg p-3">
                    <p className="font-medium text-slate-400 mb-1">Retrieval Metrics</p>
                    <p>Combined score: {record.retrieval_meta.top_combined_score?.toFixed(4) ?? 'N/A'}</p>
                    <p>BM25 results: {record.retrieval_meta.bm25_results ?? 'N/A'}</p>
                    <p>Vector results: {record.retrieval_meta.vector_results ?? 'N/A'}</p>
                  </div>
                )}
              </div>
            )}
          </div>
        ))}
      </div>

      {/* Pagination */}
      {data && data.pages > 1 && (
        <div className="flex items-center justify-center gap-4 mt-6">
          <button
            onClick={() => load(page - 1)}
            disabled={page <= 1}
            className="p-2 rounded-lg bg-surface-2 disabled:opacity-40 hover:bg-white/10 transition"
          >
            <ChevronLeft className="h-4 w-4 text-white" />
          </button>
          <span className="text-slate-400 text-sm">
            Page {page} of {data.pages}
          </span>
          <button
            onClick={() => load(page + 1)}
            disabled={page >= data.pages}
            className="p-2 rounded-lg bg-surface-2 disabled:opacity-40 hover:bg-white/10 transition"
          >
            <ChevronRight className="h-4 w-4 text-white" />
          </button>
        </div>
      )}
    </div>
  );
}
